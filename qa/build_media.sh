#!/bin/bash
set -euo pipefail
cd /srv/zl1/qa
P=/srv/qin2pro/twrp350/android/prebuilts
export PATH="$P/jdk/jdk8/linux-x86/bin:$PATH"
javac -source 1.7 -target 1.7 -bootclasspath "$P/sdk/23/android.jar" -d . PlayCheck.java AvMux.java VideoMux.java AacCheck.java Profiles.java CodecCheck.java ../repair/audio/SilentRoute.java
java -jar "$P/sdk/tools/linux/lib/dx.jar" --dex --output=mediaqa.jar PlayCheck.class AvMux.class VideoMux.class AacCheck.class Profiles.class CodecCheck.class SilentRoute.class
sha256sum mediaqa.jar
