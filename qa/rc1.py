"""Read-only verification of the private RC1 archive and companion ext4 image."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile
import contextlib

from release import pack

ARCHIVE = Path("ZL1-Smartisan-6.1.3-RC1.zip")
ZIP_SHA = "cff07f9939570636785ba1be98d7d1f907b5dddd30478a6d34a7d28f92307c59"
SETUP = "da3eaa57c4958b81fa9afb252da9a9fa409c5cf0f9863be0836332b094827cfd"


def verify():
    with ARCHIVE.open("rb") as src:
        if hashlib.file_digest(src, "sha256").hexdigest() != ZIP_SHA:
            raise ValueError("RC1 archive mismatch")
    with contextlib.redirect_stdout(sys.stderr):
        pack.verify(ARCHIVE)
    subprocess.run(["e2fsck", "-fn", "system.img"], check=True, capture_output=True)
    manifest = Path(__file__).with_name("maintenance.sha256")
    entries = [line.split() for line in manifest.read_text().splitlines()]
    if len({path for _, path in entries}) != 23 or len(entries) != 23:
        raise ValueError("incomplete maintenance manifest")
    entries.append((SETUP, "/system/priv-app/ZL1LocalSetup/LocalSetup.apk"))
    results = {"archive": "PASS", "ext4": "PASS"}
    for digest, path in entries:
        if not path.startswith("/system/") or ".." in path:
            raise ValueError("unexpected path")
        data = subprocess.check_output(
            ["debugfs", "-R", "cat " + path[len("/system"):], "system.img"],
            stderr=subprocess.DEVNULL, timeout=60)
        results[path] = "PASS" if hashlib.sha256(data).hexdigest() == digest else "FAIL"
    return results


if __name__ == "__main__":
    try:
        report = verify()
    except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(json.dumps({"archive_check": "ERROR", "type": type(exc).__name__}))
        sys.exit(2)
    print(json.dumps(report, indent=2))
    sys.exit(int("FAIL" in report.values()))
