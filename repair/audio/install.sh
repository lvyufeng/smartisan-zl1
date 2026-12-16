#!/sbin/sh
# TWRP only. Caller checks device identity and uploaded file hashes first.
set -eu
[ "$(readlink -f /dev/block/bootdevice/by-name/system)" = /dev/block/sde19 ]
cd /tmp
mkdir audio-stage
cd audio-stage
tar -xzf /tmp/after.tgz
sha256sum -c /tmp/after.sha256 > /tmp/staged.check
[ "$(grep -c ': OK' /tmp/staged.check)" = 22 ]
mount -t ext4 -o rw /dev/block/bootdevice/by-name/system /system
trap 'cd /;sync;umount /system' EXIT
cd /system
sha256sum -c /tmp/before.sha256 >/tmp/base.check
[ "$(grep -c ': OK' /tmp/base.check)" = 9 ]
while read -r digest f;do
 case "$f" in etc/acdbdata/MTP/MTP_*.acdb|etc/acdbdata/MTP/letv/MTP_*.acdb|vendor/etc/audio_effects.conf|vendor/etc/audio_output_policy_letv.conf|vendor/etc/dolby/dax-default.xml|vendor/lib/lib*.so|vendor/lib/soundfx/libswdap.so|vendor/lib64/lib*.so) ;; *) exit 2;;esac
 [ ! -L "$f" ]
 if [ -e "$f" ];then grep -Fq "  $f" /tmp/before.sha256 || exit 3;fi
done </tmp/after.sha256
for d in etc/acdbdata/MTP/letv vendor/etc/dolby;do
 if [ ! -d "$d" ];then
  mkdir "$d"
  chmod 0755 "$d"
  chown 0:0 "$d"
  chcon u:object_r:system_file:s0 "$d"
 fi
done
while read -r digest f;do
 if [ -f "$f" ];then
  cat "/tmp/audio-stage/$f" > "$f"
 else
  cp "/tmp/audio-stage/$f" "$f"
  chmod 0644 "$f"
  chown 0:0 "$f"
  chcon u:object_r:system_file:s0 "$f"
 fi
done </tmp/after.sha256
sync
sha256sum -c /tmp/after.sha256 >/tmp/current.check
grep -c ': OK' /tmp/current.check
