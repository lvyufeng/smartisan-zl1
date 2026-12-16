"""Map Smartisan's optional background IPC request to normal binder on zl1."""
from pathlib import Path
import struct, hashlib
for arch,expected,offset,original,standard,normal in [
 ('lib','5d75da12637915348960199fef278c6ba4060bb2c8193f1c0c58523bb99bc54f',0x1cda0,0xc0306214,0xc0306201,0x1cdb0),
 ('lib64','28183bc2efdb25737fa61c8bab256282e3af5170d3ffd7ebf9bd5b999956dbc6',0x23c60,0x528c4281,0x528c4021,0x23c6c)]:
    data=bytearray((Path('work/m1/system')/arch/'libbinder.so').read_bytes())
    assert hashlib.sha256(data).hexdigest()==expected
    assert struct.unpack_from('<I',data,offset)[0]==original
    assert struct.unpack_from('<I',data,normal)[0]==standard
    struct.pack_into('<I',data,offset,standard)
    dest=Path('work/compat')/arch/'libbinder.so'
    dest.parent.mkdir(exist_ok=True,parents=True)
    dest.write_bytes(data)
    print(hashlib.sha256(data).hexdigest(),dest)
