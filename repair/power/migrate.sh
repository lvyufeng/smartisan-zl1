#!/sbin/sh
# Run only in ZL1 TWRP with /system mounted rw. Keep original for rollback.
set -eu
p=/system/etc/init.qcom.post_boot.sh
orig=ee5f77b4b3817a91efe5f19f0638571597d6928240ad6d2400f44992a613fd4a
backup=$p.before-migrate
check() { echo "$orig  $1" | sha256sum -c -; }
[ "$(getprop ro.serialno)" = "$1" ] && [ -n "$1" ] || exit 2
[ -f "$p" ] && [ ! -L "$p" ] || exit 2
if [ ! -e "$backup" ]; then
    check "$p"
    cp -p "$p" "$backup"
fi
check "$backup"
tmp=$p.zl1-new
[ ! -e "$tmp" ] || exit 2
trap 'rm -f "$tmp"' EXIT
sed '1582s/echo 50 > \/proc\/sys\/kernel\/sched_upmigrate/echo 60 > \/proc\/sys\/kernel\/sched_upmigrate/' "$backup" > "$tmp"
echo "b3267041080877fa6fed97a11a8644667a5df9cf79216d9675ba8e334e11e16d  $tmp" | sha256sum -c -
case "$2" in
    apply) check "$p";;
    restore) cmp "$p" "$tmp"; cat "$backup" > "$tmp"; check "$tmp";;
    *) exit 2;;
esac
chmod 0644 "$tmp"
chown 0:0 "$tmp"
chcon u:object_r:system_file:s0 "$tmp"
mv "$tmp" "$p"
sync
sha256sum "$p"
