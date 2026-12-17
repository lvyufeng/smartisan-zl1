#!/usr/bin/env python3
"""Patch the RC2 USB notification branch without changing its settings target."""

import hashlib
from pathlib import Path
import sys

EXPECTED_INPUT_SHA256 = (
    "3660786d6afff37a270e7484c0e9705252d40f4a5e61e792640294b46dcf9172"
)
METHOD_DECLARATION = ".method private updateUsbNotification()V"
ORIGINAL_INSTRUCTION = b"    if-nez v0, :cond_169"
PATCHED_INSTRUCTION = b"    goto/16 :cond_169"
TARGET_CLASS = "com.android.settings.UsbSettings"


def transform_smali(data):
    if hashlib.sha256(data).hexdigest() != EXPECTED_INPUT_SHA256:
        raise ValueError("RC2 USB handler mismatch")
    start = data.index(METHOD_DECLARATION.encode())
    end = data.index(b".end method", start)
    method = data[start:end]
    if method.count(ORIGINAL_INSTRUCTION) != 1 or TARGET_CLASS.encode() not in method:
        raise ValueError("unexpected USB chooser branch")
    return data[:start] + method.replace(ORIGINAL_INSTRUCTION, PATCHED_INSTRUCTION) + data[end:]


if __name__ == "__main__":
    result = transform_smali(Path(sys.argv[1]).read_bytes())
    with Path(sys.argv[2]).open("xb") as output:
        output.write(result)
