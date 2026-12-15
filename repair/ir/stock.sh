#!/bin/bash
set -euo pipefail
cd /srv/zl1/repair/ir
A=/srv/qin2pro/twrp350/android
export S=$A/vendor/omni/build/tools/smali
export PATH=$A/prebuilts/jdk/jdk8/linux-x86/bin:$A/prebuilts/sdk/tools/linux/bin:$PATH
export src=LetvRemoteControl_preinstall
mkdir -p dex
function convert_dex() {
 set -eu
 n=$1
 entry=classes$n.dex
 if [ "$n" = 1 ];then entry=$src.apk;fi
 out=dex/classes${n#1}.dex
 if [ "$n" != 1 ];then out=dex/classes$n.dex;fi
 java -Xmx800m -jar "$S/baksmali.jar" deodex -a 23 -b boot.oat -d . -j 1 -o smali$n "$src.odex/$entry" >"$n.log" 2>&1
 java -Xmx800m -jar "$S/smali.jar" assemble -a 23 -j 1 -o "$out" smali$n >>"$n.log" 2>&1
 test -s "$out"
 echo "$n done"
}
export -f convert_dex
seq 44|xargs -n1 -P3 bash -c 'convert_dex "$1"' _
