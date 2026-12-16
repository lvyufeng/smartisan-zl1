"""Compare Android uptime, elapsed time and MSM kernel system suspend time."""
import math
import re
import sys
from pathlib import Path


def parse(s):
    def number(pattern, convert=int):
        match = re.search(pattern, s)
        if not match:
            raise ValueError("missing field: " + pattern)
        return convert(match[1])

    return (
        number(r'Uptime:\s*(\d+)'),
        number(r'Realtime:\s*(\d+)'),
        number(r'success count:\s*(\d+)'),
        number(r'total success time:\s*(\d+(?:\.\d+)?)(?=\s|$)', float),
    )


def compare(a, b):
    up, elapsed, cycles, seconds = [y - x for x, y in zip(a, b)]
    if min(up, cycles, seconds) < 0 or elapsed <= 0 or up > elapsed + 5:
        raise ValueError("invalid order, counter reset or reboot")
    if not math.isfinite(seconds) or seconds > elapsed / 1000 + 1:
        raise ValueError("kernel suspend delta outside sample interval")
    deep = max(0, elapsed - up)
    return (f'elapsed={elapsed/1000:.3f}s suspended={deep/1000:.3f}s '
            f'share={100*deep/elapsed:.1f}% kernel={seconds:.3f}s cycles={cycles}'
            + (' WARNING: timers disagree' if abs(deep / 1000 - seconds) > 1 else ''))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: idle_delta.py before.txt after.txt')
    print(compare(*(parse(Path(p).read_text()) for p in sys.argv[1:])))
