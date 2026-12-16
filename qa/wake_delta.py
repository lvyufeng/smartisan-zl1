"""Compare cumulative wake-source counters across two same-boot snapshots."""
import re
import sys

SRC = re.compile(r'source=(\S+) events=([0-9]+) wakeups=([0-9]+) active_ms=([0-9]+) total_ms=([0-9]+)')


def _parse(text):
    m = re.search(r'Realtime:[ \t]*([0-9]+)[ \t]*\r?$', text, re.M)
    if not m:
        raise ValueError('malformed realtime')
    rt = int(m.group(1))
    src = {}
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith('source='):
            continue
        m = SRC.fullmatch(line)
        if not m:
            raise ValueError('malformed source row')
        name = m.group(1)
        if name in src:
            raise ValueError('duplicate source: ' + name)
        src[name] = tuple(map(int, m.groups()[1:]))
    return rt, src


def compare(before, after):
    rb, sb = _parse(before)
    ra, sa = _parse(after)
    if ra <= rb:
        raise ValueError('realtime nonincreasing')
    common = sorted(set(sb) & set(sa))
    if not common:
        raise ValueError('no common sources')
    out = {}
    for k in common:
        b, a = sb[k], sa[k]
        if any(a[i] < b[i] for i in (0, 1, 3)):
            raise ValueError('counter decrease: ' + k)
        out[k] = (a[0] - b[0], a[1] - b[1], a[3] - b[3])
    return out


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit('usage: wake_delta.py BEFORE AFTER')
    with open(sys.argv[1]) as f:
        before = f.read()
    with open(sys.argv[2]) as f:
        after = f.read()
    for k, (e, w, t) in compare(before, after).items():
        print('%s: event=%d wakeup=%d held_ms=%d' % (k, e, w, t))
