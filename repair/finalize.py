"""Run from /srv/zl1 on sheng-flash after both system updates."""
from pathlib import Path
from hashlib import sha256
import tarfile
r = Path("repair")
files = {}
for line in (r/"after.sha256").read_text().splitlines():
    digest, name = line.split()
    f = r/"files"/name
    assert sha256(f.read_bytes()).hexdigest() == digest, name
    files[name] = f
files.update({
    "lib/libcameraservice.so": r/"s3/libcameraservice.so",
    "etc/sensors/sensor_def_qcomdev.conf": r/"s2/zl1.conf",
    "bin/sensors.qcom": r/"s2/bin_sensors.qcom",
    "vendor/lib/libSonyIMX298PdafLibrary.so": r/"libSonyIMX298PdafLibrary.so",
})
assert len(files) == 305
with tarfile.open(r/"camera3.tgz","w:gz") as archive, (r/"camera3.sha256").open("w") as manifest:
    for name, f in sorted(files.items()):
        info = archive.gettarinfo(str(f),name)
        info.mode = 0o755 if name.startswith('bin/') else 0o644
        info.uid = info.gid = 0
        info.uname = info.gname = 'root'
        with f.open('rb') as stream:
            archive.addfile(info,stream)
        print(sha256(f.read_bytes()).hexdigest(), name, sep='  ',file=manifest)
