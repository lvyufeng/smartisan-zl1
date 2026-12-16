#!/sbin/sh
# Use the two SHA-256 values returned by precompile.sh on this exact firmware.
set -eu
[ "$(getprop ro.twrp.version)" = 3.7.0_9-0 ] || exit 2
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
[ "$#" -eq 2 ] || exit 2
b=/data/.zl1-ir-before
[ -d "$b" ] || exit 2
check() { echo "$1  $2" | sha256sum -c -; }
check 0075391de048794cf7e35753062d21ac8a72cf7978fc7a519bd58f876da318e0 /system/framework/arm/boot.art
check 5c0dd8465ba9c06866e2d3186a6e45e530da622e9f1e78323dc38fb0869a92b7 /system/framework/arm64/boot.art
check 78d917d2de673c44e08a754beafd3a5310a08fb1e6f983c33f98b18c12497925 /system/app/Zl1Remote/Zl1Remote.apk
check 6d63508ba33ff038ff641de9a26c88c7923f4c835d21bcbcedaf4ecc081b26d7 /system/app/Zl1QuickSet/Zl1QuickSet.apk
src=/data/local/tmp/zl1-ir-oat
check "$1" "$src/Zl1QuickSet.odex"
check "$2" "$src/Zl1Remote.odex"
for name in Zl1QuickSet Zl1Remote; do
    [ ! -e "/system/app/$name/oat" ] || exit 2
done
install_one() {
    name=$1
    arch=$2
    root=/system/app/$name/oat
    dst=$root/$arch/$name.odex
    mkdir -p "$root/$arch"
    cp "$src/$name.odex" "$dst"
    check "$3" "$dst"
    chmod 0755 "$root" "$root/$arch"
    chmod 0644 "$dst"
    for item in "$root" "$root/$arch" "$dst"; do
        chown 0:0 "$item"
        chcon u:object_r:system_file:s0 "$item"
    done
    cache=/data/dalvik-cache/$arch/system@app@$name@$name.apk@classes.dex
    if [ -f "$cache" ] && [ ! -e "$b/$name.cache" ]; then
        mv "$cache" "$b/$name.cache"
    fi
}
install_one Zl1QuickSet arm64 "$1"
install_one Zl1Remote arm "$2"
sync
