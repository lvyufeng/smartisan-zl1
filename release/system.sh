#!/bin/bash
# Run in a new private mount namespace on the build host.
set -euo pipefail
if [[ $(readlink /proc/self/ns/mnt) == $(readlink /proc/1/ns/mnt) ]]; then exit 2; fi
umask 022
tick=media/audio/ui/Effect_Tick.ogg
if (( $# )) && [[ $# != 1 || $1 != --tick ]]; then exit 2; fi
test ! -e system.img
mkdir -p orig dest
tmp=$(mktemp -d)
mkdir "$tmp"/{upper,work,merged}
mount -o loop,ro,noload,nosuid,nodev,noexec rollback/system.img orig
mount -t overlay overlay -o "lowerdir=$PWD/orig,upperdir=$tmp/upper,workdir=$tmp/work,nosuid,nodev,noexec" "$tmp/merged"
(
cd "$tmp/merged"
mountpoint -q .
rm -r -- etc/zl1-original etc/.audio_policy.conf.before-zl1-media etc/.izat.conf.before-nlp \
 etc/.media_profiles.xml.before-zl1-media etc/.zl1-gps-before etc/init.qcom.post_boot.sh.before-migrate \
 etc/.gps.before-xtra-pair priv-app/SettingsSmartisan/oat/arm64/SettingsSmartisan.odex.before-usb \
 priv-app/KeyguardSmartisan/oat/arm64/.KeyguardSmartisan.odex.before-{slide,charge} \
 framework/oat/arm64/{services.odex.before-usb,.zl1-lux-backup} \
 vendor/{.zl1-old-overlays,.zl1-before-dialog,.zl1-idle-before-flp}
)
truncate -s 4G system.img
mkfs.ext4 -q -F -L system -b 4096 -I 256 -N 65536 -m 0 -O '^64bit,^metadata_csum,^orphan_file' -E lazy_itable_init=0,lazy_journal_init=0 -d "$tmp/merged" system.img
python3 -c 'import os,sys;sys.stdout.buffer.write(os.getxattr("orig","security.selinux"))' > "$tmp/label"
debugfs -w -R "ea_set -f $tmp/label / security.selinux" system.img
mount -o loop,nosuid,nodev,noexec system.img dest
apk=priv-app/ZL1LocalSetup/LocalSetup.apk
test -f "dest/$apk" && test ! -L "dest/$apk" || exit 3
cat LocalSetup.apk >"dest/$apk"
if [[ ${1:-} == --tick ]]; then
    test -f "dest/$tick" && test ! -L "dest/$tick" || exit 3
    echo "337381e93a830b17eb9435403bdaec2c3102f261fb29f6612a819fdfadba07f1  dest/$tick" | sha256sum -c -
    test -s Effect_Tick.ogg && test ! -L Effect_Tick.ogg || exit 3
    cat Effect_Tick.ogg >"dest/$tick"
else
    tick=
fi
umount dest
e2fsck -fn system.img
mount -o loop,ro,noload,nosuid,nodev,noexec system.img dest
sed 's@  /system/@  dest/@' maintenance.sha256 | sha256sum -c --quiet -
python3 -B - "$tmp/merged" "$apk" "$tick" <<'PY'
import sys,os,hashlib
from pathlib import Path
def index(root):
    return {p.relative_to(root) for p in Path(root).rglob('*')}
def meta(p):
    s=p.lstat()
    return (s.st_mode,s.st_uid,s.st_gid,{k:os.getxattr(p,k,follow_symlinks=False) for k in os.listxattr(p,follow_symlinks=False)})
def content(p):
    if p.is_symlink(): return os.readlink(p)
    if p.is_file():
        with p.open('rb') as f: return hashlib.file_digest(f,'sha256').digest()
paths=index(sys.argv[1])
if paths!=index('dest'): raise SystemExit('tree mismatch')
for p in sorted(paths|{Path('.')}):
    a,b='orig'/p,'dest'/p
    if meta(a)!=meta(b): raise SystemExit(f'{p}: {meta(a)} != {meta(b)}')
    source = {sys.argv[2]: Path('LocalSetup.apk'), sys.argv[3]: Path('Effect_Tick.ogg')}.get(str(p), a)
    if content(source)!=content(b):
        raise SystemExit(f'content mismatch {p}')
print(len(paths),'entries verified')
PY
umount dest "$tmp/merged" orig
rm -r -- "$tmp"
