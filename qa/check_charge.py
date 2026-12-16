#!/usr/bin/env python3
"""Validate a charge.tsv sample file and print a small summary."""

import math
import re
import sys

HEADER = ["elapsed_s", "state", "level", "current_raw", "errors"]
INT_RE = re.compile(r"[+-]?[0-9]+\Z")


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def parse_int(token, field, line_no):
    if not INT_RE.fullmatch(token):
        fail(f"line {line_no}: {field} must be an integer")
    return int(token)


def main(argv):
    if len(argv) != 2:
        fail("usage: check_charge.py CHARGE_TSV")
    path = argv[1]

    try:
        with open(path, "r", encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except (OSError, UnicodeError) as exc:
        fail(f"cannot read {path}: {exc}")

    if not lines:
        fail("empty file: missing header")
    if lines[0].split() != HEADER:
        fail("invalid header; expected: " + " ".join(HEADER))

    samples = 0
    first_time = None
    last_time = None
    previous_time = None
    first_errors = None
    previous_errors = None
    full_count = 0
    level_100_count = 0

    for line_no, line in enumerate(lines[1:], start=2):
        fields = line.split()
        if len(fields) != len(HEADER):
            fail(f"line {line_no}: expected {len(HEADER)} columns, got {len(fields)}")

        elapsed_token, state, level_token, current_token, errors_token = fields

        try:
            elapsed = float(elapsed_token)
        except ValueError:
            fail(f"line {line_no}: elapsed_s must be a number")
        if not math.isfinite(elapsed) or elapsed < 0:
            fail(f"line {line_no}: elapsed_s must be finite and nonnegative")
        if previous_time is not None and elapsed <= previous_time:
            fail(f"line {line_no}: elapsed_s must be strictly increasing")

        level = parse_int(level_token, "level", line_no)
        if not 0 <= level <= 100:
            fail(f"line {line_no}: level must be between 0 and 100")

        try:
            current = float(current_token)
        except ValueError:
            fail(f"line {line_no}: current_raw must be a number")
        if not math.isfinite(current):
            fail(f"line {line_no}: current_raw must be finite")

        errors = parse_int(errors_token, "errors", line_no)
        if errors < 0:
            fail(f"line {line_no}: errors must be nonnegative")
        if previous_errors is not None and errors < previous_errors:
            fail(f"line {line_no}: errors must be nondecreasing")

        if samples == 0:
            first_time = elapsed
            first_errors = errors
        last_time = elapsed
        previous_time = elapsed
        previous_errors = errors
        samples += 1

        if state == "Full":
            full_count += 1
        if level == 100:
            level_100_count += 1

    if samples == 0:
        fail("no data rows")

    duration = last_time - first_time
    error_delta = previous_errors - first_errors

    print(f"duration_s={duration:.12g}")
    print(f"samples={samples}")
    print(f"full_count={full_count}")
    print(f"level_100_count={level_100_count}")
    print(f"error_delta={error_delta}")


if __name__ == "__main__":
    main(sys.argv)
