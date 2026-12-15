from pathlib import Path
import struct,subprocess,collections
a=Path('audit')
def convert(d,start,step):
    count=struct.unpack_from('<I',d,start)[0]
    assert 9000<count<12000
    p=start+4
    result=bytearray(d[:p])
    entries=collections.Counter()
    for i in range(count):
        kind=struct.unpack_from('<H',d,p+6)[0]
        assert kind in (1,2,4,16,32,64,256)
        size=12 if kind!=256 else step
        record=d[p:p+size]
        if kind==256:
            if step==41:record=record[:8]+b'\x01'+record[8:]
            else:
                assert record[8]==1
                record=record[:8]+record[9:]
        entries[bytes(record)]+=1
        result+=record
        p+=size
    result+=d[p:]
    return result,entries
for tag,start in [('m1',78563),('x720',82979)]:
    d=(a/(tag+'.sepolicy')).read_bytes()
    normalized,base=convert(d,start,41)
    assert convert(normalized,start,42)[0]==d
    (a/(tag+'.normal')).write_bytes(normalized)
subprocess.run(['./framework_policy'],check=True)
mod=(a/'merged.normal').read_bytes()
print(len(mod),len(normalized))
newstart=mod.index(struct.pack('<I',11676)) if struct.pack('<I',11676) in mod else start
print('start',newstart)
result,after=convert(mod,newstart,42)
original=convert(normalized,start,42)[1]
print('added',after-original,'removed',original-after)
assert not original-after and sum((after-original).values())==2
# Retain original encoding and all other sections byte-for-byte.
extra=b''.join((after-original).elements())
final=d[:start]+struct.pack('<I',sum(after.values()))+extra+d[start+4:]
assert convert(convert(final,start,41)[0],start,42)[1]==after
(a/'zl1-framework.sepolicy').write_bytes(final)
