#!/bin/bash
set -eu
cd "$(dirname "$0")"
P=/srv/qin2pro/twrp350/android/prebuilts
export PATH="$P/jdk/jdk8/linux-x86/bin:$P/sdk/tools/linux/bin:$PATH"
mkdir -p res/{values,values-sw411dp}
cp area.xml res/values/
cp area.xml res/values-sw411dp/
aapt package -f -M AndroidManifest.xml -S res -I "$P/sdk/23/android.jar" -F area-unsigned.apk
java -jar "$P/sdk/tools/linux/lib/apksigner.jar" sign --ks ../offline/local.jks --ks-pass file:../offline/local.pass --out Zl1TouchArea.apk area-unsigned.apk
java -jar "$P/sdk/tools/linux/lib/apksigner.jar" verify Zl1TouchArea.apk
aapt dump --values resources Zl1TouchArea.apk |head -16
