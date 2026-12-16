#!/bin/bash
set -euo pipefail
cd /srv/zl1
A=/srv/qin2pro/twrp350/android
S=$A/vendor/omni/build/tools/smali
P=$A/prebuilts
export PATH="$P/jdk/jdk8/linux-x86/bin:$P/sdk/tools/linux/bin:$PATH"
m=$PWD/work/m1/system
f=$m/framework/oat/arm64/services.odex
echo "64c38e79fb2e8df19391404476406ec8f5541f8e54a19041329a2296311be19d  $f"|sha256sum -c -
cd repair/auto
mkdir -p jvm dexsrc
javac -source 1.7 -target 1.7 -d jvm LuxWindow.java TestLux.java
java -ea -cp jvm com.android.server.power.TestLux
javac -source 1.7 -target 1.7 -bootclasspath "$P/sdk/23/android.jar" -d dexsrc LuxWindow.java
java -jar "$P/sdk/tools/linux/lib/dx.jar" --dex --output=window.dex dexsrc
java -jar "$S/baksmali.jar" disassemble -a 23 -o classes window.dex
list=$(java -jar "$S/baksmali.jar" list classes "$f"|grep 'power/AutoBrightnessController'|paste -sd,)
java -Xmx1g -jar "$S/baksmali.jar" deodex -a 23 -b "$m/framework/arm64/boot.oat" -d "$m/framework" -j 2 -o src --classes "$list" "$f"
python3 make.py
java -jar "$S/smali.jar" assemble -a 23 -j 2 -o classes.dex classes
test "$(java -jar "$S/baksmali.jar" list classes classes.dex|wc -l)" = 13
zip -q -X zl1-lux.jar classes.dex
sha256sum zl1-lux.jar
