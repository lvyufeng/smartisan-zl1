#!/bin/bash
set -euo pipefail
cd /srv/zl1/qa/codec
P=/srv/qin2pro/twrp350/android/prebuilts
export PATH="$P/jdk/jdk8/linux-x86/bin:$PATH"
javac -source 1.7 -target 1.7 -bootclasspath "$P/sdk/23/android.jar" CodecCheck.java
java -jar "$P/sdk/tools/linux/lib/dx.jar" --dex --output=codec.jar CodecCheck.class
sha256sum codec.jar
