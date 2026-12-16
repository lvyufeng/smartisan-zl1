"""Build the APK and native-library layer without reading a phone's /data."""
import hashlib
from pathlib import Path
from zipfile import ZipFile

ir = Path("repair/ir")
dest = ir / "stage-system"
manifest = dict()
for line in Path("qa/maintenance.sha256").read_text().splitlines():
    digest, path = line.split()
    if path.startswith("/system/app/Zl1") and path.endswith((".apk", ".so")):
        manifest[path] = digest
if len(manifest) != 9:
    raise ValueError("expected two APKs and seven ARM libraries")
files = {
    "/system/app/Zl1Remote/Zl1Remote.apk": (ir / "LetvZl1.apk").read_bytes(),
    "/system/app/Zl1QuickSet/Zl1QuickSet.apk": (ir / "sdk.apk").read_bytes(),
}
with ZipFile(ir / "LetvZl1.apk") as apk:
    for name in apk.namelist():
        if name.startswith("lib/armeabi/") and name.endswith(".so"):
            files["/system/app/Zl1Remote/lib/arm/" + Path(name).name] = apk.read(name)
if {k: hashlib.sha256(v).hexdigest() for k, v in files.items()} != manifest:
    raise ValueError("IR layer does not match the verified firmware")
dest.mkdir(exist_ok=False)
for path, data in files.items():
    target = dest / path.lstrip("/")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    target.chmod(0o644)
print("verified", len(files), "files, excluding build-specific ODEX")
