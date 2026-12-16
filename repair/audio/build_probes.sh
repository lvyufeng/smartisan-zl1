#!/bin/bash
set -eu
cd /srv/zl1/repair/audio
P=/srv/qin2pro/twrp350/android/prebuilts
export PATH="$P/jdk/jdk8/linux-x86/bin:$PATH"
javac -source 1.7 -target 1.7 -bootclasspath "$P/sdk/23/android.jar" Effects.java SilentRoute.java
java -jar "$P/sdk/tools/linux/lib/dx.jar" --dex --output=probe.jar Effects.class
java -jar "$P/sdk/tools/linux/lib/dx.jar" --dex --output=silent.jar SilentRoute.class
sha256sum probe.jar silent.jar
