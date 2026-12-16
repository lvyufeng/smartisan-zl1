#!/system/bin/sh
# Run on the target Android build after the path migration. No source APK changes.
set -eu
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
d=/data/local/tmp/zl1-ir-oat
mkdir "$d"
for spec in Zl1QuickSet:arm64 Zl1Remote:arm; do
    name=${spec%:*}
    isa=${spec#*:}
    dex2oat --runtime-arg -classpath --runtime-arg "" --instruction-set="$isa" \
        --instruction-set-variant=kryo --instruction-set-features=default \
        --runtime-arg -Xrelocate --boot-image=/system/framework/boot.art \
        --runtime-arg -Xms64m --runtime-arg -Xmx512m --compile-pic \
        --dex-file="/system/app/$name/$name.apk" --oat-file="$d/$name.odex"
    sha256sum "$d/$name.odex"
done
