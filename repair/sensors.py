"""Use EUI's zl1 board section on this MSM8996 handset reporting platform MTP."""
from pathlib import Path
import hashlib,re
s=Path('qa/eui-sensors.conf').read_bytes()
assert hashlib.sha256(s).hexdigest()=='d28f54d04ec375a85dda30591c7990dffcb896efd6f5014a14d4b3b97e2c832e'
head,body=s.split(b':platform zl1\n')
part,tail=body.split(b':platform MTP\n',1)
assert b'LTR579' in part and b'MMC3530' in part
# Keep the current accelerometer/gyroscope detection and calibration. Only
# reapply board-specific magnetic, optical and axis configuration entries.
def adjust(m):
    num=int(m[1])
    return m[0].replace(b'0x00010004',b'0x00010005') if 2201<=num<=2369 or num in (700,701,702,800,801,802,900,901,902) else m[0]
part=re.sub(rb'^(\d+)\s+[^\n]+',adjust,part,flags=re.M)
head=head.replace(b':version 0x00010003',b':version 0x00010005')
out=head+b':platform MTP zl1\n'+part+b':platform MTP\n'+tail
Path('repair/s2/zl1.conf').write_bytes(out)
print('board settings updated',out.count(b'0x00010005')-1)
