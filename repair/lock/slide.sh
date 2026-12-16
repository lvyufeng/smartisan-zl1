#!/sbin/sh
# ZL1 Smartisan M1 6.1.3 ARM64 only. Run in TWRP, system mounted writable.
set -eu
[ "$(getprop ro.twrp.version)" = 3.7.0_9-0 ] || exit 2
cd /system/priv-app/KeyguardSmartisan/oat/arm64
p=KeyguardSmartisan.odex
orig=3ecc9908df4c7ef5aa2c460d98f0704bfeb75a77f744622fe3d3112e058ada1e
once=709425f079ac2822af41704578c0889a1c205f76f4cf46734e7f973df07fc691
bak=.$p.before-slide
tmp=.$p.new
check() { echo "$1  $2" | sha256sum -c - || exit 1; }
check 62e90172d04d85cdb3fad61cd314e8d311cbb67d6ef702bed053325ff7e044b6 ../../KeyguardSmartisan.apk
[ ! -e "$tmp" ] || exit 2
trap 'rm -f "$tmp"' EXIT
case "$1" in
    apply)
        check "$orig" "$p"
        if [ ! -e "$bak" ]; then cp -p "$p" "$bak"; fi
        check "$orig" "$bak"
        # SlideBar$6.onAnimationEnd, oatdata + 0x4c0670.
        # Skip only the call to zoomOut() after zoomIn() has returned to neutral.
        head -c 4986480 "$bak" > "$tmp" || exit 1
        printf '\037\040\003\325' >> "$tmp"
        tail -c 511116 "$bak" >> "$tmp" || exit 1
        chmod 0644 "$tmp"
        expected=$once ;;
    restore)
        check "$once" "$p"
        check "$orig" "$bak"
        cp -p "$bak" "$tmp"
        expected=$orig ;;
    *) exit 2 ;;
esac
check "$expected" "$tmp"
chcon u:object_r:system_file:s0 "$tmp"
mv "$tmp" "$p"
sync
check "$expected" "$p"
