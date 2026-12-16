#!/system/bin/sh
set -e
d=/data/local/tmp/zl1-dpm-qa
echo "5c0dd8465ba9c06866e2d3186a6e45e530da622e9f1e78323dc38fb0869a92b7  /system/framework/arm64/boot.art" | sha256sum -c -
mkdir "$d"
cd "$d"
jar=/system/framework/com.qti.dpmframework.jar
echo "262c4a747eea0576496a1b1ff1146ffa5dc1bb0c48570caeda1351b2707e09b6  $jar" | sha256sum -c -
dex2oat --runtime-arg -classpath --runtime-arg "" --instruction-set=arm64 --instruction-set-variant=kryo --instruction-set-features=default --runtime-arg -Xrelocate --boot-image=/system/framework/boot.art --runtime-arg -Xms64m --runtime-arg -Xmx512m --compile-pic --dex-file="$jar" --oat-file="$d/com.qti.dpmframework.odex"
sha256sum "$d/com.qti.dpmframework.odex"
oatdump --oat-file="$d/com.qti.dpmframework.odex" --class-filter=NO_MATCH | grep -E 'pic = true|^location:|^checksum:'
