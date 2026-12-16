#!/bin/bash
set -eu
cd /srv/zl1/repair/radio
P=/srv/qin2pro/twrp350/android/prebuilts
export PATH="$P/jdk/jdk8/linux-x86/bin:$PATH"
javac -source 1.7 -target 1.7 -bootclasspath "$P/sdk/23/android.jar" XtraCheck.java BtCheck.java
java -jar "$P/sdk/tools/linux/lib/dx.jar" --dex --output=xtra.jar XtraCheck.class
java -jar "$P/sdk/tools/linux/lib/dx.jar" --dex --output=bt.jar BtCheck.class
sha256sum xtra.jar bt.jar
javac -source 1.7 -target 1.7 -bootclasspath "$P/sdk/23/android.jar" AssistCheck.java
java -jar "$P/sdk/tools/linux/lib/dx.jar" --dex --output=assist.jar AssistCheck.class
sha256sum assist.jar
