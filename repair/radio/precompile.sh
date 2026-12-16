#!/system/bin/sh
set -e
d=/data/local/tmp/zl1-flp-qa
mkdir "$d"
cd "$d"
jar=/system/priv-app/FusedLocation_Baidu/FusedLocation_Baidu.apk
echo "96bdeae39596f7097cffefcc9bdd67ef28545f0a03a17e0bc0cbe3f64ec1a8d8  $jar" | sha256sum -c -
dex2oat --runtime-arg -classpath --runtime-arg /system/framework/com.android.location.provider.jar --instruction-set=arm64 --instruction-set-variant=kryo --instruction-set-features=default --runtime-arg -Xrelocate --boot-image=/system/framework/boot.art --runtime-arg -Xms64m --runtime-arg -Xmx512m --compile-pic --dex-file="$jar" --oat-file="$d/FusedLocation_Baidu.odex"
sha256sum "$d/FusedLocation_Baidu.odex"
