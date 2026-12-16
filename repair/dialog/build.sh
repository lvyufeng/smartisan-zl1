#!/bin/bash
set -euo pipefail
cd /srv/zl1
P=/srv/qin2pro/twrp350/android/prebuilts
export PATH="$P/jdk/jdk8/linux-x86/bin:$P/sdk/tools/linux/bin:$PATH"
cd repair/dialog
sed 's/versionCode="3"/versionCode="4"/' ../radio/AndroidManifest.xml >AndroidManifest.xml
aapt package -f -M AndroidManifest.xml -S ../radio/res -I "$P/sdk/23/android.jar" -F base.apk
(cd ../.. && python3 -B repair/dialog/pool.py)
zipalign -f 4 fixed.apk aligned.apk
signer="$P/sdk/tools/linux/lib/apksigner.jar"
java -jar "$signer" sign --ks ../../offline/local.jks --ks-pass file:../../offline/local.pass --out Zl1Idle-v4.apk aligned.apk
java -jar "$signer" verify Zl1Idle-v4.apk
zipalign -c 4 Zl1Idle-v4.apk
sha256sum Zl1Idle-v4.apk
python3 -B - <<'PY'
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
with ZipFile('Zl1Idle-v4.apk') as z:
    assert z.getinfo('AndroidManifest.xml').compress_type == ZIP_DEFLATED
    assert z.getinfo('resources.arsc').compress_type == ZIP_STORED
PY
