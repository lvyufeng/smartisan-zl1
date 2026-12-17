#!/usr/bin/env python3
"""Read-only verification of Android 6 (OAT 064) ODEX files.

The checker compares an original ODEX file with a candidate ODEX file and
uses ``boot.art`` to validate the candidate's image-location fields.  It only
reads local files.  All validation failures are reported as ``ValueError``.
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Sequence

OAT_FILE_OFFSET = 4096
OAT_MAGIC = b"oat\n064\x00"
OAT_HEADER_SIZE = 72
OAT_INSTRUCTION_SET_OFFSET = 12
OAT_DEX_FILE_COUNT_OFFSET = 20
OAT_IMAGE_LOCATION_OFFSET = 60
OAT_IMAGE_LOCATION_SIZE = 8
OAT_KEY_VALUE_STORE_SIZE_OFFSET = 68
OAT_RECORD_MIN_SIZE = 12

ART_FIELD_1_OFFSET = 16
ART_FIELD_2_OFFSET = 24
ART_FIELD_SIZE = 4
ART_READ_SIZE = ART_FIELD_2_OFFSET + ART_FIELD_SIZE

DEX_HEADER_SIZE = 0x70
DEX_MAGIC_PREFIX = b"dex\n"
DEX_FILE_SIZE_OFFSET = 0x20
DEX_STRING_IDS_SIZE_OFFSET = 0x38
DEX_STRING_IDS_OFF_OFFSET = 0x3C
DEX_TYPE_IDS_SIZE_OFFSET = 0x40
DEX_TYPE_IDS_OFF_OFFSET = 0x44
DEX_CLASS_DEFS_SIZE_OFFSET = 0x60
DEX_CLASS_DEFS_OFF_OFFSET = 0x64
DEX_CLASS_DEF_SIZE = 32
MAX_ULEB128_BYTES = 5

SERVICES_JAR_NAME = "services.jar"
ALLOWED_SERVICES_CLASS = b"Lcom/android/server/policy/Zl1KeyClick;"


@dataclass(frozen=True)
class _DexLayout:
    dex_abs: int
    limit: int
    string_ids_size: int
    string_ids_off: int
    type_ids_size: int
    type_ids_off: int
    class_defs_size: int
    class_defs_off: int

    @property
    def size(self) -> int:
        return self.limit - self.dex_abs


@dataclass(frozen=True)
class _DexRecord:
    index: int
    location: bytes
    checksum: int
    dex_offset: int
    descriptors: frozenset[bytes]


@dataclass(frozen=True)
class _OatImage:
    label: str
    instruction_set: int
    dex_count: int
    image_location: bytes
    records: tuple[_DexRecord, ...]


def dex_name(index: int) -> str:
    """Return the conventional Android multi-DEX name for a 0-based index."""
    if isinstance(index, bool) or not isinstance(index, int) or index < 0:
        raise ValueError(f"invalid DEX index: {index!r}")
    if index == 0:
        return "classes.dex"
    return f"classes{index + 1}.dex"


def _file_size(stream: BinaryIO, label: str) -> int:
    try:
        return os.fstat(stream.fileno()).st_size
    except OSError as exc:
        raise ValueError(f"{label}: cannot determine file size: {exc}") from exc


def _read_exact(
    stream: BinaryIO,
    limit: int,
    offset: int,
    length: int,
    label: str,
    what: str,
) -> bytes:
    if offset < 0 or length < 0 or offset > limit or length > limit - offset:
        raise ValueError(
            f"{label}: {what}: range offset={offset} length={length} is "
            f"outside bounds [0, {limit})"
        )
    try:
        stream.seek(offset)
        data = stream.read(length)
    except OSError as exc:
        raise ValueError(f"{label}: {what}: read failed: {exc}") from exc
    if len(data) != length:
        raise ValueError(
            f"{label}: {what}: truncated read at offset {offset} "
            f"(wanted {length}, got {len(data)})"
        )
    return data


def _read_u32(
    stream: BinaryIO,
    limit: int,
    offset: int,
    label: str,
    what: str,
) -> int:
    return int.from_bytes(
        _read_exact(stream, limit, offset, 4, label, what), "little"
    )


def _u32(data: bytes, offset: int, what: str) -> int:
    if offset < 0 or offset > len(data) - 4:
        raise ValueError(f"{what}: truncated uint32 at offset {offset}")
    return int.from_bytes(data[offset : offset + 4], "little")


def _read_art_image_fields(path: Path) -> tuple[bytes, bytes]:
    label = str(path)
    try:
        with open(path, "rb") as stream:
            size = _file_size(stream, label)
            if size < ART_READ_SIZE:
                raise ValueError(
                    f"{label}: boot image is too small ({size} bytes); "
                    f"need at least {ART_READ_SIZE} bytes"
                )
            data = _read_exact(
                stream, size, 0, ART_READ_SIZE, label, "boot image header"
            )
    except ValueError:
        raise
    except OSError as exc:
        raise ValueError(f"{label}: cannot read boot image: {exc}") from exc
    return (
        data[ART_FIELD_1_OFFSET : ART_FIELD_1_OFFSET + ART_FIELD_SIZE],
        data[ART_FIELD_2_OFFSET : ART_FIELD_2_OFFSET + ART_FIELD_SIZE],
    )


def _check_dex_range(
    dex: _DexLayout,
    rel_offset: int,
    length: int,
    label: str,
    name: str,
    what: str,
) -> None:
    if (
        rel_offset < 0
        or length < 0
        or rel_offset > dex.size
        or length > dex.size - rel_offset
    ):
        raise ValueError(
            f"{label} {name}: {what} range offset={rel_offset} "
            f"length={length} exceeds DEX bounds (size={dex.size})"
        )


def _parse_dex_layout(
    dex_header: bytes,
    dex_abs: int,
    file_size: int,
    label: str,
    name: str,
) -> _DexLayout:
    magic = dex_header[:8]
    if magic[:4] != DEX_MAGIC_PREFIX or magic[7] != 0:
        raise ValueError(f"{label} {name}: invalid DEX magic {magic!r}")

    header_what = f"{label} {name}: DEX header"
    declared_size = _u32(dex_header, DEX_FILE_SIZE_OFFSET, header_what)
    available = file_size - dex_abs
    if declared_size < DEX_HEADER_SIZE or declared_size > available:
        raise ValueError(
            f"{label} {name}: invalid DEX file_size {declared_size} "
            f"(available {available} bytes, header size {DEX_HEADER_SIZE})"
        )
    limit = dex_abs + declared_size

    return _DexLayout(
        dex_abs=dex_abs,
        limit=limit,
        string_ids_size=_u32(
            dex_header, DEX_STRING_IDS_SIZE_OFFSET, header_what
        ),
        string_ids_off=_u32(dex_header, DEX_STRING_IDS_OFF_OFFSET, header_what),
        type_ids_size=_u32(dex_header, DEX_TYPE_IDS_SIZE_OFFSET, header_what),
        type_ids_off=_u32(dex_header, DEX_TYPE_IDS_OFF_OFFSET, header_what),
        class_defs_size=_u32(
            dex_header, DEX_CLASS_DEFS_SIZE_OFFSET, header_what
        ),
        class_defs_off=_u32(
            dex_header, DEX_CLASS_DEFS_OFF_OFFSET, header_what
        ),
    )


def _decode_uleb128(data: bytes, label: str, what: str) -> tuple[int, int]:
    value = 0
    shift = 0
    for index in range(MAX_ULEB128_BYTES):
        if index >= len(data):
            raise ValueError(f"{label} {what}: truncated uleb128 prefix")
        byte = data[index]
        if index == 4 and byte > 0x0F:
            raise ValueError(f"{label} {what}: uleb128 value overflows uint32")
        value |= (byte & 0x7F) << shift
        if not (byte & 0x80):
            return value, index + 1
        shift += 7
    raise ValueError(f"{label} {what}: uleb128 prefix is too long")


def _read_dex_string(
    stream: BinaryIO,
    dex: _DexLayout,
    rel_offset: int,
    label: str,
    name: str,
    string_index: int,
) -> bytes:
    what = f"{name}: string #{string_index}"
    if rel_offset < 0 or rel_offset >= dex.size:
        raise ValueError(
            f"{label} {what}: string data offset {rel_offset} is outside "
            f"DEX bounds (size={dex.size})"
        )

    start = dex.dex_abs + rel_offset
    prefix_length = min(MAX_ULEB128_BYTES, dex.limit - start)
    prefix = _read_exact(
        stream, dex.limit, start, prefix_length, label, f"{what} length"
    )
    _, uleb_length = _decode_uleb128(prefix, label, f"{what} length")
    position = start + uleb_length

    collected = bytearray()
    chunk_size = 64
    while position < dex.limit:
        want = min(chunk_size, dex.limit - position)
        chunk = _read_exact(
            stream, dex.limit, position, want, label, f"{what} data"
        )
        nul = chunk.find(b"\x00")
        if nul != -1:
            collected.extend(chunk[:nul])
            return bytes(collected)
        collected.extend(chunk)
        position += want
        chunk_size = min(chunk_size * 2, 4096)

    raise ValueError(
        f"{label} {what}: string data at offset {rel_offset} is not "
        "NUL-terminated within the DEX"
    )


def _read_dex_class_descriptors(
    stream: BinaryIO,
    dex: _DexLayout,
    label: str,
    name: str,
) -> frozenset[bytes]:
    if dex.class_defs_size == 0:
        return frozenset()

    _check_dex_range(
        dex,
        dex.class_defs_off,
        dex.class_defs_size * DEX_CLASS_DEF_SIZE,
        label,
        name,
        "class_defs",
    )
    if dex.type_ids_size:
        _check_dex_range(
            dex,
            dex.type_ids_off,
            dex.type_ids_size * 4,
            label,
            name,
            "type_ids",
        )
    if dex.string_ids_size:
        _check_dex_range(
            dex,
            dex.string_ids_off,
            dex.string_ids_size * 4,
            label,
            name,
            "string_ids",
        )

    class_defs_data = _read_exact(
        stream,
        dex.limit,
        dex.dex_abs + dex.class_defs_off,
        dex.class_defs_size * DEX_CLASS_DEF_SIZE,
        label,
        f"{name}: class_defs table",
    )
    type_ids_data = b""
    if dex.type_ids_size:
        type_ids_data = _read_exact(
            stream,
            dex.limit,
            dex.dex_abs + dex.type_ids_off,
            dex.type_ids_size * 4,
            label,
            f"{name}: type_ids table",
        )
    string_ids_data = b""
    if dex.string_ids_size:
        string_ids_data = _read_exact(
            stream,
            dex.limit,
            dex.dex_abs + dex.string_ids_off,
            dex.string_ids_size * 4,
            label,
            f"{name}: string_ids table",
        )

    descriptors: set[bytes] = set()
    string_cache: dict[int, bytes] = {}
    for class_index in range(dex.class_defs_size):
        base = class_index * DEX_CLASS_DEF_SIZE
        class_idx = int.from_bytes(class_defs_data[base : base + 4], "little")
        if class_idx >= dex.type_ids_size:
            raise ValueError(
                f"{label} {name}: class_def {class_index} class_idx "
                f"{class_idx} is out of range (type_ids_size="
                f"{dex.type_ids_size})"
            )

        type_base = class_idx * 4
        descriptor_idx = int.from_bytes(
            type_ids_data[type_base : type_base + 4], "little"
        )
        if descriptor_idx >= dex.string_ids_size:
            raise ValueError(
                f"{label} {name}: class_def {class_index} descriptor_idx "
                f"{descriptor_idx} is out of range (string_ids_size="
                f"{dex.string_ids_size})"
            )

        string_base = descriptor_idx * 4
        string_data_off = int.from_bytes(
            string_ids_data[string_base : string_base + 4], "little"
        )
        descriptor = string_cache.get(string_data_off)
        if descriptor is None:
            descriptor = _read_dex_string(
                stream, dex, string_data_off, label, name, descriptor_idx
            )
            string_cache[string_data_off] = descriptor
        descriptors.add(descriptor)

    return frozenset(descriptors)


def _parse_oat(
    stream: BinaryIO,
    file_size: int,
    header: bytes,
    label: str,
) -> _OatImage:
    header_what = f"{label}: OAT header"
    instruction_set = _u32(header, OAT_INSTRUCTION_SET_OFFSET, header_what)
    dex_count = _u32(header, OAT_DEX_FILE_COUNT_OFFSET, header_what)
    image_location = header[
        OAT_IMAGE_LOCATION_OFFSET : OAT_IMAGE_LOCATION_OFFSET
        + OAT_IMAGE_LOCATION_SIZE
    ]
    key_value_store_size = _u32(
        header, OAT_KEY_VALUE_STORE_SIZE_OFFSET, header_what
    )

    record_start = OAT_FILE_OFFSET + OAT_HEADER_SIZE + key_value_store_size
    if record_start > file_size:
        raise ValueError(
            f"{label}: key-value store size {key_value_store_size} extends "
            "past the end of the ODEX file"
        )
    remaining = file_size - record_start
    if dex_count > remaining // OAT_RECORD_MIN_SIZE:
        raise ValueError(
            f"{label}: OAT dex_file_count {dex_count} cannot fit in the "
            f"remaining {remaining} bytes"
        )

    records: list[_DexRecord] = []
    position = record_start
    for index in range(dex_count):
        name = dex_name(index)

        location_size = _read_u32(
            stream, file_size, position, label, f"{name}: location size"
        )
        position += 4
        location = _read_exact(
            stream,
            file_size,
            position,
            location_size,
            label,
            f"{name}: location",
        )
        position += location_size

        checksum = _read_u32(
            stream, file_size, position, label, f"{name}: checksum"
        )
        position += 4
        dex_offset = _read_u32(
            stream, file_size, position, label, f"{name}: dex offset"
        )
        position += 4

        dex_abs = OAT_FILE_OFFSET + dex_offset
        if dex_abs > file_size or DEX_HEADER_SIZE > file_size - dex_abs:
            raise ValueError(
                f"{label} {name}: dex offset {dex_offset} points outside "
                "the ODEX file"
            )
        dex_header = _read_exact(
            stream,
            file_size,
            dex_abs,
            DEX_HEADER_SIZE,
            label,
            f"{name}: DEX header",
        )
        dex = _parse_dex_layout(dex_header, dex_abs, file_size, label, name)

        class_offsets_size = dex.class_defs_size * 4
        if (
            position > file_size
            or class_offsets_size > file_size - position
        ):
            raise ValueError(
                f"{label} {name}: OAT class offsets table for "
                f"{dex.class_defs_size} classes exceeds ODEX file bounds"
            )
        position += class_offsets_size

        descriptors = _read_dex_class_descriptors(stream, dex, label, name)
        records.append(
            _DexRecord(
                index=index,
                location=location,
                checksum=checksum,
                dex_offset=dex_offset,
                descriptors=descriptors,
            )
        )

    return _OatImage(
        label=label,
        instruction_set=instruction_set,
        dex_count=dex_count,
        image_location=image_location,
        records=tuple(records),
    )


def _inspect_odex(path: Path) -> _OatImage:
    label = str(path)
    try:
        with open(path, "rb") as stream:
            size = _file_size(stream, label)
            if size < OAT_FILE_OFFSET + len(OAT_MAGIC):
                raise ValueError(
                    f"{label}: file is too small ({size} bytes) to contain "
                    f"the OAT 064 magic at offset {OAT_FILE_OFFSET}"
                )
            magic = _read_exact(
                stream,
                size,
                OAT_FILE_OFFSET,
                len(OAT_MAGIC),
                label,
                "OAT magic",
            )
            if magic != OAT_MAGIC:
                raise ValueError(
                    f"{label}: expected {OAT_MAGIC!r} at file offset "
                    f"{OAT_FILE_OFFSET}, got {magic!r}"
                )
            if size < OAT_FILE_OFFSET + OAT_HEADER_SIZE:
                raise ValueError(
                    f"{label}: truncated OAT header (file size {size}, "
                    f"need at least {OAT_FILE_OFFSET + OAT_HEADER_SIZE})"
                )
            header = _read_exact(
                stream,
                size,
                OAT_FILE_OFFSET,
                OAT_HEADER_SIZE,
                label,
                "OAT header",
            )
            return _parse_oat(stream, size, header, label)
    except ValueError:
        raise
    except OSError as exc:
        raise ValueError(f"{label}: cannot read ODEX file: {exc}") from exc


def _is_services_primary_dex(location: bytes) -> bool:
    try:
        text = location.decode("utf-8")
    except UnicodeDecodeError:
        return False
    path, separator, suffix = text.partition(":")
    basename = path.replace("\\", "/").rsplit("/", 1)[-1]
    if basename != SERVICES_JAR_NAME:
        return False
    if separator and suffix not in ("", "classes.dex"):
        return False
    return True


def _display_descriptor(descriptor: bytes) -> str:
    return descriptor.decode("utf-8", "backslashreplace")


def _format_descriptor_set(descriptors: frozenset[bytes] | set[bytes]) -> str:
    rendered = sorted(_display_descriptor(item) for item in descriptors)
    if len(rendered) > 20:
        shown = ", ".join(rendered[:20])
        return f"{{{shown}, ... ({len(rendered)} total)}}"
    return "{" + ", ".join(rendered) + "}"


def _display_location(location: bytes) -> str:
    return location.decode("utf-8", "backslashreplace")


def verify_odex(
    old_odex: str | os.PathLike[str],
    new_odex: str | os.PathLike[str],
    boot_art: str | os.PathLike[str],
) -> int:
    """Verify ``new_odex`` against ``old_odex`` and ``boot_art``.

    Returns the number of DEX records that were checked.  Raises ``ValueError``
    when any check fails.
    """
    old_path = Path(old_odex)
    new_path = Path(new_odex)
    art_path = Path(boot_art)

    old_oat = _inspect_odex(old_path)
    new_oat = _inspect_odex(new_path)

    if old_oat.instruction_set != new_oat.instruction_set:
        raise ValueError(
            "ISA changed between ODEX files: "
            f"old instruction_set={old_oat.instruction_set}, "
            f"new instruction_set={new_oat.instruction_set}"
        )

    art_field_1, art_field_2 = _read_art_image_fields(art_path)
    expected_image_location = art_field_1 + art_field_2
    if new_oat.image_location != expected_image_location:
        raise ValueError(
            "new OAT image location fields do not match boot.art: "
            f"new oat[60:68]={new_oat.image_location.hex()}, "
            f"expected art[16:20]+art[24:28]="
            f"{expected_image_location.hex()} "
            f"(art[16:20]={art_field_1.hex()}, "
            f"art[24:28]={art_field_2.hex()})"
        )

    if old_oat.dex_count != new_oat.dex_count:
        first_extra = dex_name(min(old_oat.dex_count, new_oat.dex_count))
        raise ValueError(
            "OAT DEX record count changed: "
            f"old={old_oat.dex_count}, new={new_oat.dex_count} "
            f"(first differing record: {first_extra})"
        )

    services_primary_seen = False
    for old_record, new_record in zip(old_oat.records, new_oat.records):
        name = dex_name(old_record.index)
        if old_record.location != new_record.location:
            raise ValueError(
                f"{name}: DEX location changed: "
                f"old={old_record.location!r}, new={new_record.location!r}"
            )

        is_services_primary = _is_services_primary_dex(old_record.location)
        if old_record.descriptors == new_record.descriptors:
            if is_services_primary:
                services_primary_seen = True
            continue

        missing = old_record.descriptors - new_record.descriptors
        added = new_record.descriptors - old_record.descriptors
        if (
            is_services_primary
            and not services_primary_seen
            and not missing
            and added == {ALLOWED_SERVICES_CLASS}
        ):
            services_primary_seen = True
            continue

        raise ValueError(
            f"{name} ({_display_location(old_record.location)}): DEX class "
            f"descriptor set changed; missing={_format_descriptor_set(missing)}, "
            f"added={_format_descriptor_set(added)}; only the first DEX of "
            f"{SERVICES_JAR_NAME} may add "
            f"{_display_descriptor(ALLOWED_SERVICES_CLASS)} and all other "
            "DEX class descriptor sets must remain unchanged"
        )

    return len(new_oat.records)


verify = verify_odex


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Read-only check of Android 6 (OAT 064) ODEX files against "
            "old.odex and boot.art."
        )
    )
    parser.add_argument("old_odex", type=Path, help="original ODEX file")
    parser.add_argument("new_odex", type=Path, help="candidate ODEX file")
    parser.add_argument("boot_art", type=Path, help="boot.art image file")
    args = parser.parse_args(argv)

    try:
        count = verify_odex(args.old_odex, args.new_odex, args.boot_art)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"OK: verified {count} DEX record(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())