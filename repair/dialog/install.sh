#!/sbin/sh
# TWRP 3.7 with /system writable. Pass the verified v4 digest as $2.
set -eu
[ "$(getprop ro.twrp.version)" = 3.7.0_9-0 ] || exit 2
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
cd /system || exit 2
check() { echo "$1  $2" | sha256sum -c - || exit 1; }
check a4db9dc677764325a9e1c2fdc5111103acc349dbeff9cbc68fdb2665d9ea7040 framework/framework-smartisanos-res/framework-smartisanos-res.apk
check a2d933f49c1ec611579af7803171c63683b2ee01c9bc295cb8be12f73a8f584c framework/framework-res.apk
p=vendor/overlay/Zl1Idle.apk
v3=18597872d5a1b1999353f4d0f28b5d29eee3a62ca4ad0863bb0eb46902b018dc
bak=vendor/.zl1-before-dialog
tmp=vendor/.zl1-dialog-new
[ ! -e "$tmp" ] || exit 2
case "$1" in
    apply)
        check "$v3" "$p"
        src=/tmp/Zl1Idle-v4.apk
        target=$2
        check "$target" "$src"
        if [ ! -e "$bak" ]; then cp -p "$p" "$bak" || exit 1; fi
        check "$v3" "$bak" ;;
    restore)
        check "$2" "$p"
        src=$bak
        target=$v3
        check "$v3" "$src" ;;
    *) exit 2 ;;
esac
cp "$src" "$tmp" || exit 1
check "$target" "$tmp"
chown 0:0 "$tmp" || exit 1
chmod 0644 "$tmp" || exit 1
chcon u:object_r:system_file:s0 "$tmp" || exit 1
mv "$tmp" "$p" || exit 1
sync
check "$target" "$p"
