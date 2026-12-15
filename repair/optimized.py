"""Build incremental checksums relative to the camera3 archive on sheng-flash."""
from pathlib import Path
from hashlib import sha256
r=Path("repair")
m={n:h for h,n in (line.split() for line in (r/'camera3.sha256').read_text().splitlines())}
for name,src in [('etc/sensors/sensor_def_qcomdev.conf','reprobe.conf'),('etc/init.qcom.post_boot.sh','balanced.sh'),('vendor/overlay/Zl1Brightness.apk','brightness/Zl1Brightness.apk')]:
    m[name]=sha256((r/src).read_bytes()).hexdigest()
for line in Path('v4-fp.files').read_text().splitlines():
    if any(line.endswith('/android.hardware.sensor.'+sensor+'.xml') for sensor in ('ambient_temperature','relative_humidity','barometer')):
        h,n=line.split()
        m[n.removeprefix('/system/')+'.disabled']=h
assert len(m)==310
(r/'optimized.sha256').write_text(''.join(h+'  '+n+'\n' for n,h in sorted(m.items())))
