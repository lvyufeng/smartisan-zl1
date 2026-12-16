#!/usr/bin/env python3
"""Validate ARM64 branch instructions in a local ODEX file.

This is a standalone regression check for the battery animation GUI fix.
It only reads the supplied ODEX file and never modifies it.
"""

import argparse
import os
import struct
import sys


OAT_FILE_OFFSET_BASE = 0x1000

B_MASK = 0xFC000000
B_OPCODE = 0x14000000

CBNZ_W_MASK = 0xFF000000
CBNZ_W_OPCODE = 0x35000000


class ValidationError(Exception):
    """Raised when the ODEX file or an expected branch is invalid."""


def sign_extend(value, bits):
    """Sign-extend a value of the given bit width."""
    sign_bit = 1 << (bits - 1)
    return (value ^ sign_bit) - sign_bit


def read_u32_le(file_obj, file_size, oat_pc, path):
    """Read a little-endian uint32 at file offset 0x1000 + oat_pc."""
    file_offset = OAT_FILE_OFFSET_BASE + oat_pc
    required_size = file_offset + 4
    if file_size < required_size:
        raise ValidationError(
            f"{path}: truncated ODEX while reading oat_pc 0x{oat_pc:x}: "
            f"need bytes through offset 0x{required_size - 1:x} "
            f"(file size 0x{file_size:x})"
        )

    try:
        file_obj.seek(file_offset)
        data = file_obj.read(4)
    except OSError as exc:
        raise ValidationError(
            f"{path}: failed to read oat_pc 0x{oat_pc:x} at file offset "
            f"0x{file_offset:x}: {exc}"
        ) from exc

    if len(data) != 4:
        raise ValidationError(
            f"{path}: truncated ODEX while reading oat_pc 0x{oat_pc:x}: "
            f"expected 4 bytes at file offset 0x{file_offset:x}, "
            f"got {len(data)}"
        )

    return struct.unpack("<I", data)[0], file_offset


def validate_b(file_obj, file_size, path, oat_pc, expected_target):
    """Decode an unconditional B and verify its signed imm26 target."""
    insn, file_offset = read_u32_le(file_obj, file_size, oat_pc, path)

    if (insn & B_MASK) != B_OPCODE:
        raise ValidationError(
            f"{path}: oat_pc 0x{oat_pc:x} (file offset 0x{file_offset:x}): "
            f"expected unconditional B, got instruction 0x{insn:08x}"
        )

    imm26 = insn & ((1 << 26) - 1)
    branch_offset = sign_extend(imm26, 26) << 2
    target = oat_pc + branch_offset

    if target != expected_target:
        raise ValidationError(
            f"{path}: oat_pc 0x{oat_pc:x} (file offset 0x{file_offset:x}): "
            f"B target mismatch: instruction 0x{insn:08x}, "
            f"signed imm26={sign_extend(imm26, 26)}, "
            f"decoded target 0x{target:x}, expected 0x{expected_target:x}"
        )


def validate_cbnz_w(file_obj, file_size, path, oat_pc, expected_reg,
                    expected_target):
    """Decode a 32-bit CBNZ and verify its register and signed imm19 target."""
    insn, file_offset = read_u32_le(file_obj, file_size, oat_pc, path)

    if (insn & CBNZ_W_MASK) != CBNZ_W_OPCODE:
        raise ValidationError(
            f"{path}: oat_pc 0x{oat_pc:x} (file offset 0x{file_offset:x}): "
            f"expected CBNZ W{expected_reg}, got instruction 0x{insn:08x}"
        )

    rt = insn & 0x1F
    imm19 = (insn >> 5) & ((1 << 19) - 1)
    branch_offset = sign_extend(imm19, 19) << 2
    target = oat_pc + branch_offset

    if rt != expected_reg:
        raise ValidationError(
            f"{path}: oat_pc 0x{oat_pc:x} (file offset 0x{file_offset:x}): "
            f"CBNZ W register mismatch: instruction 0x{insn:08x}, "
            f"decoded W{rt}, expected W{expected_reg}"
        )

    if target != expected_target:
        raise ValidationError(
            f"{path}: oat_pc 0x{oat_pc:x} (file offset 0x{file_offset:x}): "
            f"CBNZ W{rt} target mismatch: instruction 0x{insn:08x}, "
            f"signed imm19={sign_extend(imm19, 19)}, "
            f"decoded target 0x{target:x}, expected 0x{expected_target:x}"
        )


def validate_odex(path):
    """Validate the three required ARM64 branch targets in the ODEX file."""
    try:
        file_obj = open(path, "rb")
    except FileNotFoundError as exc:
        raise ValidationError(f"ODEX file not found: {path}") from exc
    except IsADirectoryError as exc:
        raise ValidationError(f"ODEX path is a directory, not a file: {path}") from exc
    except PermissionError as exc:
        raise ValidationError(f"permission denied opening ODEX file: {path}") from exc
    except OSError as exc:
        raise ValidationError(f"cannot open ODEX file {path}: {exc}") from exc

    try:
        with file_obj:
            file_size = os.fstat(file_obj.fileno()).st_size

            validate_b(
                file_obj, file_size, path,
                oat_pc=0x4666A4,
                expected_target=0x466710,
            )
            validate_cbnz_w(
                file_obj, file_size, path,
                oat_pc=0x46667C,
                expected_reg=19,
                expected_target=0x4666EC,
            )
            validate_cbnz_w(
                file_obj, file_size, path,
                oat_pc=0x4666A0,
                expected_reg=0,
                expected_target=0x4666A8,
            )
    except OSError as exc:
        raise ValidationError(f"error reading ODEX file {path}: {exc}") from exc


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "Validate expected ARM64 branch instructions in a local ODEX file "
            "for the battery animation GUI fix."
        )
    )
    parser.add_argument("odex", help="path to the local ODEX file to validate")
    args = parser.parse_args(argv)

    try:
        validate_odex(args.odex)
    except ValidationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(
        "OK: ARM64 branch validation passed for "
        "0x4666a4 B->0x466710, 0x46667c CBNZ W19->0x4666ec, "
        "and 0x4666a0 CBNZ W0->0x4666a8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())