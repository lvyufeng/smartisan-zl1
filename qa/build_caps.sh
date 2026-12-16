#!/bin/bash
set -eu
cd /srv/zl1/qa
P=/srv/qin2pro/twrp350/android/prebuilts
export PATH="$P/jdk/jdk8/linux-x86/bin:$PATH"
javac -source 1.7 -target 1.7 -bootclasspath "$P/sdk/23/android.jar" CameraCaps.java FeatureProbe.java
java -jar "$P/sdk/tools/linux/lib/dx.jar" --dex --output=caps.jar CameraCaps.class FeatureProbe.class
sha256sum caps.jar
