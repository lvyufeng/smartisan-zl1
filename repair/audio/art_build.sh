#!/system/bin/sh
# Isolated compiler trial only. Outputs are never installed by this script.
set -eu
arch=${1:?arm or arm64}
case "$arch" in
    arm64) variant=kryo ;;
    arm) variant=cortex-a53 ;;
    *) exit 2 ;;
esac
case "$PWD" in
    /data/local/tmp/zl1-art-rc2)
        [ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
        [ "$(cat /sys/class/power_supply/battery/temp)" -lt 400 ] || exit 2
        ;;
    /work) [ "${ZL1_OFFLINE:-}" = 1 ] || exit 2 ;;
    *) exit 2 ;;
esac
set --
count=0
oldifs=$IFS
IFS=:
for location in $BOOTCLASSPATH; do
    case "$location" in /system/framework/*.jar) ;; *) exit 3 ;; esac
    file="$PWD/art-in/${location##*/}"
    [ -s "$file" ] || exit 3
    set -- "$@" "--dex-file=$file" "--dex-location=$location"
    count=$((count+1))
done
IFS=$oldifs
[ "$count" -eq 22 ] || exit 3
mkdir "$arch"
out="$PWD/$arch/boot"
dex2oat -j2 --runtime-arg -Xms64m --runtime-arg -Xmx256m \
    --image-classes=/system/etc/preloaded-classes "$@" \
    --oat-file="$out.oat" --oat-location="/system/framework/$arch/boot.oat" \
    --image="$out.art" --base=0x70000000 --instruction-set="$arch" \
    --instruction-set-variant="$variant" --instruction-set-features=default \
    --android-root=/system --include-patch-information --runtime-arg -Xnorelocate \
    --no-generate-debug-info --compile-pic
test -s "$out.oat" && test -s "$out.art" || exit 4
sha256sum "$out.art" "$out.oat"
