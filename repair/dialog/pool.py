"""Align the private ZL1 RRO's global strings with the M1 resource cookie."""
from hashlib import sha256
from pathlib import Path
from struct import pack, pack_into, unpack_from
from zipfile import ZipFile, ZipInfo, ZIP_STORED, ZIP_DEFLATED


def read(path, digest):
    if sha256(Path(path).read_bytes()).hexdigest() != digest:
        raise ValueError(path)
    with ZipFile(path) as z:
        return z.read('resources.arsc')


def pool(table):
    assert unpack_from('<HHII', table) == (2, 12, len(table), 1)
    typ, header, size, n, styles, flags, start, ss = unpack_from('<HH6I', table, 12)
    assert (typ, header, styles, flags, start, ss) == (1, 28, 0, 256, 28+4*n, 0)
    offsets = unpack_from('<%dI' % n, table, 40)
    data = table[12+start:12+size]
    assert max(offsets) < len(data) and size % 4 == 0
    return offsets, data, 12+size


def string_refs(pkg):
    # Dense Android 6 ResTable_type entries, including ResTable_map arrays.
    kind, pos, size = unpack_from('<HHI', pkg)
    assert kind == 512 and len(pkg) == size
    while pos < size:
        kind, h, length = unpack_from('<HHI', pkg, pos)
        assert 8 <= h <= length <= size-pos
        if kind == 513:
            _, flags, _, count, start = unpack_from('<BBHII', pkg, pos+8)
            assert not flags and start == h+4*count
            for entry in unpack_from('<%dI' % count, pkg, pos+h):
                if entry == 0xffffffff:
                    continue
                e = pos+start+entry
                width, fmt = unpack_from('<HH', pkg, e)
                if fmt & 1:
                    assert width == 16
                    n, step = unpack_from('<I', pkg, e+12)[0], 12
                else:
                    assert width == 8
                    n, step = 1, 8
                for j in range(n):
                    value = e+width+(j+1)*step-8
                    assert value+8 <= pos+length
                    vsize, _, typ, idx = unpack_from('<HBBI', pkg, value)
                    assert vsize == 8
                    if typ == 3:
                        yield value+4, idx
        pos += length


def merge(smart, overlay):
    first, data, _ = pool(smart)
    last, tail, pos = pool(overlay)
    assert (len(first), len(last)) == (1931, 6)
    offsets = first + tuple(len(data)+x for x in last)
    start = 28+4*len(offsets)
    strings = (pack('<HH6I', 1, 28, start+len(data)+len(tail), len(offsets), 0, 256, start, 0)
               + pack('<%dI' % len(offsets), *offsets) + data + tail)
    pkg = bytearray(overlay[pos:])
    refs = list(string_refs(pkg))
    assert len(refs) == 8 and {i for _, i in refs} == set(range(6))
    for at, idx in refs:
        pack_into('<I', pkg, at, len(first)+idx)
    result = bytearray(overlay[:12]+strings+pkg)
    pack_into('<I', result, 4, len(result))
    check, payload, end = pool(result)
    assert check == offsets and payload == data+tail
    assert list(string_refs(result[end:])) == [(a, len(first)+v) for a,v in refs]
    return result


if __name__ == '__main__':
    smart = read('work/m1/system/framework/framework-smartisanos-res/framework-smartisanos-res.apk',
                 'a4db9dc677764325a9e1c2fdc5111103acc349dbeff9cbc68fdb2665d9ea7040')
    overlay = read('repair/radio/Zl1Idle-v3.apk',
                   '18597872d5a1b1999353f4d0f28b5d29eee3a62ca4ad0863bb0eb46902b018dc')
    with ZipFile('repair/dialog/base.apk') as z:
        assert z.read('resources.arsc') == overlay
        manifest = z.read('AndroidManifest.xml')
    with ZipFile('repair/dialog/fixed.apk', 'w', ZIP_STORED) as z:
        z.writestr(ZipInfo("AndroidManifest.xml"), manifest, compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo("resources.arsc"), merge(smart, overlay))
