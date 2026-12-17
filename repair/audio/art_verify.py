#!/usr/bin/env python3
"""Offline validation of a reconstructed ART boot classpath directory.

The validator only reads local files.  It checks the ``boot.list`` manifest,
the JAR files it references, and every DEX payload they contain.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Sequence

BOOT_LIST_NAME = "boot.list"
BOOT_PREFIX = "/system/framework/"
FRAMEWORK_JAR = "framework.jar"
FRAMEWORK_LINE = BOOT_PREFIX + FRAMEWORK_JAR
FRAMEWORK_CLASSES2_LINE = FRAMEWORK_LINE + ":classes2.dex"
EXPECTED_BOOT_LINES = 23
EXPECTED_JAR_COUNT = 22

DEX_HEADER_SIZE = 0x70
DEX_MAGIC_PREFIX = b"dex\n"
DEX_SUPPORTED_VERSIONS = (b"035", b"036")
DEX_CHECKSUM_OFFSET = 8
DEX_SIGNATURE_OFFSET = 12
DEX_FILE_SIZE_OFFSET = 32
DEX_CLASS_DEFS_SIZE_OFFSET = 0x60
ADLER32_OFFSET = 12
SHA1_OFFSET = 32
READ_CHUNK_SIZE = 1 << 20

ALLOWED_JAR_ENTRIES = ("classes.dex", "classes2.dex")


class ValidationError(Exception):
    """Raised when the ART input directory fails validation."""


@dataclass(frozen=True)
class DexReport:
    label: str
    version: str
    classes: int
    sha1: str
    adler32: int


@dataclass(frozen=True)
class ValidationReport:
    jars: int
    dexes: tuple[DexReport, ...]

    @property
    def total_classes(self) -> int:
        return sum(dex.classes for dex in self.dexes)


def _read_exact(stream: BinaryIO, size: int) -> bytes:
    data = bytearray()
    while len(data) < size:
        chunk = stream.read(size - len(data))
        if not chunk:
            break
        data.extend(chunk)
    return bytes(data)


def _is_valid_jar_name(name: str) -> bool:
    if not name.endswith(".jar") or name == ".jar":
        return False
    if ":" in name or "/" in name or "\\" in name:
        return False
    stem = name[:-4]
    if stem in {"", ".", ".."}:
        return False
    return all(ch.isprintable() and not ch.isspace() for ch in name)


def _is_unsafe_zip_entry(name: str) -> bool:
    if not name or "\x00" in name or "\\" in name:
        return True
    if name.startswith("/") or (
        len(name) >= 2 and name[0].isalpha() and name[1] == ":"
    ):
        return True
    return any(part in {"", ".", ".."} for part in name.split("/"))


def _parse_boot_list(text: str) -> tuple[str, ...]:
    lines = text.splitlines()
    if len(lines) != EXPECTED_BOOT_LINES:
        raise ValidationError(
            f"boot.list must contain exactly {EXPECTED_BOOT_LINES} lines, "
            f"got {len(lines)}"
        )

    seen: set[str] = set()
    duplicates: list[str] = []
    for line in lines:
        if line in seen and line not in duplicates:
            duplicates.append(line)
        seen.add(line)
    if duplicates:
        rendered = ", ".join(repr(line) for line in duplicates)
        raise ValidationError(f"boot.list contains duplicate entries: {rendered}")

    if lines.count(FRAMEWORK_CLASSES2_LINE) != 1:
        raise ValidationError(
            f"boot.list must contain {FRAMEWORK_CLASSES2_LINE!r} exactly once"
        )
    special_index = lines.index(FRAMEWORK_CLASSES2_LINE)
    if special_index == 0 or lines[special_index - 1] != FRAMEWORK_LINE:
        raise ValidationError(
            f"invalid boot.list order: {FRAMEWORK_CLASSES2_LINE!r} must "
            f"immediately follow {FRAMEWORK_LINE!r}"
        )

    jar_names: list[str] = []
    for index, line in enumerate(lines, start=1):
        if line == FRAMEWORK_CLASSES2_LINE:
            continue
        if not line.startswith(BOOT_PREFIX):
            raise ValidationError(
                f"boot.list line {index}: expected an absolute path under "
                f"{BOOT_PREFIX!r}, got {line!r}"
            )
        jar_name = line[len(BOOT_PREFIX) :]
        if not _is_valid_jar_name(jar_name):
            raise ValidationError(
                f"boot.list line {index}: invalid JAR path {line!r}"
            )
        jar_names.append(jar_name)

    if FRAMEWORK_JAR not in jar_names:
        raise ValidationError(f"boot.list is missing {FRAMEWORK_LINE!r}")
    if len(jar_names) != EXPECTED_JAR_COUNT:
        raise ValidationError(
            f"boot.list must reference exactly {EXPECTED_JAR_COUNT} JARs, "
            f"got {len(jar_names)}"
        )
    return tuple(jar_names)


def _resolve_regular_file(root: Path, name: str, label: str) -> Path:
    candidate = root / name
    try:
        resolved = candidate.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ValidationError(
            f"{label}: file is missing or inaccessible: {exc}"
        ) from exc
    if not resolved.is_relative_to(root):
        raise ValidationError(f"{label}: path escapes the input directory")
    if not resolved.is_file():
        raise ValidationError(f"{label}: not a regular file")
    return resolved


def _validate_dex_stream(stream: BinaryIO, label: str) -> DexReport:
    header = _read_exact(stream, DEX_HEADER_SIZE)
    if len(header) != DEX_HEADER_SIZE:
        raise ValidationError(
            f"{label}: truncated DEX header "
            f"(expected {DEX_HEADER_SIZE} bytes, got {len(header)})"
        )
    if header[:4] != DEX_MAGIC_PREFIX or header[7] != 0:
        raise ValidationError(f"{label}: invalid DEX magic {header[:8]!r}")

    version_bytes = header[4:7]
    if version_bytes not in DEX_SUPPORTED_VERSIONS:
        raise ValidationError(
            f"{label}: unsupported DEX version {version_bytes!r}; "
            "only 035 and 036 are supported"
        )

    stored_checksum = int.from_bytes(
        header[DEX_CHECKSUM_OFFSET : DEX_CHECKSUM_OFFSET + 4], "little"
    )
    stored_signature = header[
        DEX_SIGNATURE_OFFSET : DEX_SIGNATURE_OFFSET + 20
    ]
    stored_file_size = int.from_bytes(
        header[DEX_FILE_SIZE_OFFSET : DEX_FILE_SIZE_OFFSET + 4], "little"
    )
    class_count = int.from_bytes(
        header[
            DEX_CLASS_DEFS_SIZE_OFFSET : DEX_CLASS_DEFS_SIZE_OFFSET + 4
        ],
        "little",
    )

    sha1 = hashlib.sha1()
    sha1.update(header[SHA1_OFFSET:])
    adler32 = zlib.adler32(header[ADLER32_OFFSET:]) & 0xFFFFFFFF
    actual_size = len(header)
    while True:
        chunk = stream.read(READ_CHUNK_SIZE)
        if not chunk:
            break
        actual_size += len(chunk)
        sha1.update(chunk)
        adler32 = zlib.adler32(chunk, adler32) & 0xFFFFFFFF
    computed_signature = sha1.digest()

    problems: list[str] = []
    if stored_file_size != actual_size:
        problems.append(
            f"header file_size={stored_file_size} does not match "
            f"actual size={actual_size}"
        )
    if stored_checksum != adler32:
        problems.append(
            f"adler32 mismatch (header=0x{stored_checksum:08x}, "
            f"computed=0x{adler32:08x})"
        )
    if stored_signature != computed_signature:
        problems.append(
            f"SHA1 mismatch (header={stored_signature.hex()}, "
            f"computed={computed_signature.hex()})"
        )
    if problems:
        raise ValidationError(f"{label}: " + "; ".join(problems))

    return DexReport(
        label=label,
        version=version_bytes.decode("ascii"),
        classes=class_count,
        sha1=computed_signature.hex(),
        adler32=adler32,
    )


def _validate_jar(jar_path: Path, jar_name: str) -> tuple[DexReport, ...]:
    is_framework = jar_name == FRAMEWORK_JAR
    allowed = ALLOWED_JAR_ENTRIES if is_framework else ALLOWED_JAR_ENTRIES[:1]
    jar_label = BOOT_PREFIX + jar_name

    try:
        with zipfile.ZipFile(jar_path) as archive:
            entries: dict[str, zipfile.ZipInfo] = {}
            for info in archive.infolist():
                name = info.filename
                if name in entries:
                    raise ValidationError(
                        f"{jar_label}: duplicate archive entry {name!r}"
                    )
                entries[name] = info
                if _is_unsafe_zip_entry(name) or info.is_dir():
                    raise ValidationError(
                        f"{jar_label}: unsafe archive entry {name!r}"
                    )
                if name not in allowed:
                    raise ValidationError(
                        f"{jar_label}: archive entry {name!r} is not allowed; "
                        f"permitted entries: {', '.join(allowed)}"
                    )
                if info.flag_bits & 0x1:
                    raise ValidationError(
                        f"{jar_label}: encrypted archive entry {name!r} "
                        "is not allowed"
                    )

            missing = [name for name in allowed if name not in entries]
            if missing:
                rendered = ", ".join(repr(name) for name in missing)
                raise ValidationError(
                    f"{jar_label}: missing required DEX entry/entries: "
                    f"{rendered}"
                )

            reports: list[DexReport] = []
            for name in allowed:
                label = f"{jar_label}:{name}"
                try:
                    with archive.open(name) as stream:
                        reports.append(_validate_dex_stream(stream, label))
                except ValidationError:
                    raise
                except Exception as exc:
                    raise ValidationError(
                        f"{label}: cannot read DEX entry: "
                        f"{type(exc).__name__}: {exc}"
                    ) from exc
            return tuple(reports)
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError(
            f"{jar_label}: invalid ZIP/JAR archive: "
            f"{type(exc).__name__}: {exc}"
        ) from exc


def validate_directory(directory: Path) -> ValidationReport:
    """Validate ``directory`` and return its report, or raise ValidationError."""
    try:
        root = directory.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ValidationError(
            f"input directory {str(directory)!r}: cannot resolve: {exc}"
        ) from exc
    if not root.is_dir():
        raise ValidationError(
            f"input directory {str(directory)!r}: not a directory"
        )

    boot_list_path = _resolve_regular_file(root, BOOT_LIST_NAME, BOOT_LIST_NAME)
    try:
        raw = boot_list_path.read_bytes()
    except OSError as exc:
        raise ValidationError(f"boot.list: cannot read: {exc}") from exc
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValidationError(f"boot.list: not valid UTF-8: {exc}") from exc

    jar_names = _parse_boot_list(text)
    resolved_jar_paths: set[Path] = set()
    dex_reports: list[DexReport] = []
    for jar_name in jar_names:
        jar_label = f"JAR {jar_name!r}"
        jar_path = _resolve_regular_file(root, jar_name, jar_label)
        if jar_path in resolved_jar_paths:
            raise ValidationError(
                f"{jar_label}: resolves to the same file as another "
                "boot.list JAR"
            )
        resolved_jar_paths.add(jar_path)
        dex_reports.extend(_validate_jar(jar_path, jar_name))

    return ValidationReport(jars=len(jar_names), dexes=tuple(dex_reports))


def _print_report(report: ValidationReport) -> None:
    for dex in report.dexes:
        print(
            f"{dex.label} version={dex.version} classes={dex.classes} "
            f"sha1={dex.sha1} adler32={dex.adler32:08x} "
            f"adler32_dec={dex.adler32}"
        )
    print(
        f"TOTAL jars={report.jars} dex={len(report.dexes)} "
        f"classes={report.total_classes}"
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate a reconstructed ART boot classpath directory offline."
    )
    parser.add_argument(
        "directory",
        type=Path,
        help="directory containing boot.list and its JAR files",
    )
    args = parser.parse_args(argv)
    try:
        report = validate_directory(args.directory)
    except ValidationError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    _print_report(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
