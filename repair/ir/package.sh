#!/bin/bash
set -euo pipefail
cd /srv/zl1/repair/ir
P=/srv/qin2pro/twrp350/android/prebuilts
export PATH="$P/jdk/jdk8/linux-x86/bin:$P/sdk/tools/linux/bin:$PATH"
test "$(ls dex/classes*.dex|wc -l)" -eq 44
cp LetvRemoteControl_preinstall.apk stock-temp.apk
zip -q -d stock-temp.apk 'META-INF/MANIFEST.MF' 'META-INF/CERT.SF' 'META-INF/CERT.RSA'
zip -q -j stock-temp.apk dex/classes*.dex
zipalign -f 4 stock-temp.apk stock-aligned.apk
java -jar "$P/sdk/tools/linux/lib/apksigner.jar" sign --ks remote.jks --ks-pass file:remote.pass --out LetvZl1.apk stock-aligned.apk
java -jar "$P/sdk/tools/linux/lib/apksigner.jar" verify --print-certs LetvZl1.apk|grep SHA-256
sha256sum LetvZl1.apk
