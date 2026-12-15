#!/bin/bash
set -eu
cd /srv/zl1
mkdir -p repair/brightness/res/values
cd repair/brightness
sed -e 's/org.zl1.toucharea/org.zl1.brightness/' -e 's/priority="12"/priority="13"/' ../../boom/AndroidManifest.xml > AndroidManifest.xml
cat >res/values/levels.xml <<'XML'
<resources>
  <integer-array name="config_autoBrightnessLcdBacklightValues">
    <item>18</item><item>42</item><item>108</item><item>180</item><item>255</item>
  </integer-array>
</resources>
XML
P=/srv/qin2pro/twrp350/android/prebuilts
export PATH="$P/jdk/jdk8/linux-x86/bin:$P/sdk/tools/linux/bin:$PATH"
aapt package -f -M AndroidManifest.xml -S res -I "$P/sdk/23/android.jar" -F unsigned.apk
java -jar "$P/sdk/tools/linux/lib/apksigner.jar" sign --ks ../../offline/local.jks --ks-pass file:../../offline/local.pass --out Zl1Brightness.apk unsigned.apk
java -jar "$P/sdk/tools/linux/lib/apksigner.jar" verify Zl1Brightness.apk
sha256sum Zl1Brightness.apk
