#!/sbin/sh
# TWRP only. Push VM-generated charge.bin to /tmp before apply.
set -eu
[ "$(getprop ro.twrp.version)" = 3.7.0_9-0 ] || exit 2
cd /system/priv-app/KeyguardSmartisan/oat/arm64 || exit 2
p=KeyguardSmartisan.odex
orig=709425f079ac2822af41704578c0889a1c205f76f4cf46734e7f973df07fc691
new=664d395e119ce474aed36ee72569ab500b7865efbbec3c68a40e34af33ac36c8
bak=.$p.before-charge
tmp=.$p.charge-new
check() { echo "$1  $2" | sha256sum -c - || exit 1; }
check 62e90172d04d85cdb3fad61cd314e8d311cbb67d6ef702bed053325ff7e044b6 ../../KeyguardSmartisan.apk
[ ! -e "$tmp" ] || exit 2
trap 'rm -f "$tmp"' EXIT
case "$1" in
    apply)
        check "$orig" "$p"
        check c1084efc7d279c156eadb1c0acd6741f1698455a18fe1b14d82d3426c98905f3 /tmp/charge.bin
        if [ ! -e "$bak" ]; then cp -p "$p" "$bak"; fi
        check "$orig" "$bak"
        head -c 4619236 "$bak" > "$tmp"
        cat /tmp/charge.bin >> "$tmp"
        tail -c 878224 "$bak" >> "$tmp"
        expected=$new ;;
    restore)
        check "$new" "$p"
        check "$orig" "$bak"
        cp -p "$bak" "$tmp"
        expected=$orig ;;
    *) exit 2 ;;
esac
check "$expected" "$tmp"
chmod 0644 "$tmp" || exit 1
chcon u:object_r:system_file:s0 "$tmp" || exit 1
mv "$tmp" "$p" || exit 1
sync
check "$expected" "$p"
