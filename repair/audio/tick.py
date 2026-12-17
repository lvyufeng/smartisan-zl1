"""Prepare the RC2 UI click from the validated 026S effect on the build host."""
import ctypes as c
import hashlib
import math
from pathlib import Path
import sys

SOURCE = "b9f9d788d1d07e1f70a5f03cffbeb2b5421f0835991817798e6be74c2b76f410"


class Info(c.Structure):
    _fields_ = [("frames", c.c_int64)] + [(k, c.c_int) for k in
                                          ("rate", "channels", "format", "sections", "seekable")]


lib = c.CDLL("libsndfile.so.1")
lib.sf_open_fd.restype = c.c_void_p
lib.sf_open_fd.argtypes = [c.c_int, c.c_int, c.POINTER(Info), c.c_int]
lib.sf_close.argtypes = [c.c_void_p]
for func in (lib.sf_readf_float, lib.sf_writef_float):
    func.argtypes = [c.c_void_p, c.POINTER(c.c_float), c.c_int64]
    func.restype = c.c_int64


def transfer(file, samples=None):
    writing = samples is not None
    info = Info(0, 44100, 2, 0x200060) if writing else Info()
    handle = lib.sf_open_fd(file.fileno(), 32 if writing else 16, c.byref(info), 0)
    if not handle:
        raise ValueError("cannot open Vorbis stream")
    try:
        if not writing:
            if (info.rate, info.channels, info.format) != (44100, 2, 0x200060) or not 0 < info.frames < 44100:
                raise ValueError("unexpected UI effect")
            samples = (c.c_float * (2 * info.frames))()
        count = len(samples) // 2
        op = lib.sf_writef_float if writing else lib.sf_readf_float
        if op(handle, samples, count) != count:
            raise IOError("incomplete transfer")
    finally:
        if lib.sf_close(handle):
            raise IOError("close failed")
    return samples


def build(src, dst):
    if hashlib.sha256(src.read_bytes()).hexdigest() != SOURCE:
        raise ValueError("wrong source")
    with src.open("rb") as f:
        original = transfer(f)
    gain = 2.4 / max(map(abs, original))
    offset = 2205 * 2
    output = (c.c_float * (offset + len(original) + 4410 * 2))()
    output[offset:offset + len(original)] = [0.82 * math.tanh(v * gain) for v in original]
    with dst.open("xb") as f:
        transfer(f, output)
    with dst.open("rb") as f:
        result = transfer(f)
    peak = max(map(abs, result))
    if len(result) != len(output) or not 0.60 <= peak < 1:
        raise ValueError("invalid output length or peak")
    print("frames", len(result)//2, "peak dBFS", round(20 * math.log10(peak), 2))


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
