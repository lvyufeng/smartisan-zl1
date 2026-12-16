#!/sbin/sh
# TWRP only. Use 'stage' to test optimization, 'restore' to put ODEX back.
set -eu
[ "$(getprop ro.twrp.version)" = 3.7.0_9-0 ] || exit 2
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
check() { echo "$1  $2" | sha256sum -c - || exit 1; }
cd /system || exit 2
grep -q " /data ext4 rw," /proc/mounts || exit 2
r=app/Zl1Remote/oat/arm/Zl1Remote.odex
q=app/Zl1QuickSet/oat/arm64/Zl1QuickSet.odex
rh=84c2bf2355fa864dd088e9e721f72daa62a097869755f9cc59df425c839cf1f3
qh=2c1fe95c82fb03f1e1c80a025a14700a2e15ad06b3f7df38aa3f45a6c0dd07d3
b=.zl1-dialog-test
case "$1" in
    stage)
        check 7010277054499ca44f99d5f916c053456f6dcf51fe5b09267476301389422daa vendor/overlay/Zl1Idle.apk
        check "$rh" "$r"
        check "$qh" "$q"
        [ ! -e "$b" ] || exit 2
        for i in /data/dalvik-cache/*/system@app@Zl1Remote@* /data/dalvik-cache/*/system@app@Zl1QuickSet@*; do
            [ ! -e "$i" ] || exit 2
        done
        mkdir "$b" || exit 1
        mv "$r" "$b/r" || exit 1
        mv "$q" "$b/q" || exit 1 ;;
    restore)
        check "$rh" "$b/r"
        check "$qh" "$b/q"
        [ ! -e "$r" ] && [ ! -e "$q" ] || exit 2
        mv "$b/r" "$r" || exit 1
        mv "$b/q" "$q" || exit 1
        rmdir "$b" || exit 1
        check "$rh" "$r"
        check "$qh" "$q" ;;
    *) exit 2 ;;
esac
sync
