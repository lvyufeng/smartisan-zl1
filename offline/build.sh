#!/bin/bash
set -eu
cd "$(dirname "$0")"
P=/srv/qin2pro/twrp350/android/prebuilts
export PATH="$P/jdk/jdk8/linux-x86/bin:$P/sdk/tools/linux/bin:$PATH"
sdk="$P/sdk/23/android.jar"
mkdir -p classes
epoch=${SOURCE_DATE_EPOCH:-$(date +%s)}
[[ "$epoch" =~ ^[1-9][0-9]{9}$ && "$epoch" -ge 1577836800 && "$epoch" -lt 2147483647 ]] || exit 2
printf 'package org.zl1.localsetup; final class BuildClock { static final long MILLIS = %s000L; }\n' "$epoch" > classes/BuildClock.java
javac -encoding UTF-8 -source 1.7 -target 1.7 -bootclasspath "$sdk" -d classes LocalSetup.java classes/BuildClock.java
rm classes/BuildClock.java
java -jar "$P/sdk/tools/linux/lib/dx.jar" --dex --output=classes.dex classes/
aapt package -f -M AndroidManifest.xml -I "$sdk" -F local-unsigned.apk
zip -q local-unsigned.apk classes.dex
umask 077
if [ ! -e local.jks ]; then
    openssl rand -hex 24 >local.pass
    keytool -genkeypair -alias local -keyalg RSA -keysize 2048 -validity 7300 -dname CN=ZL1Local -keystore local.jks -storepass:file local.pass -keypass:file local.pass
fi
java -jar "$P/sdk/tools/linux/lib/apksigner.jar" sign --ks local.jks --ks-pass file:local.pass --out LocalSetup.apk local-unsigned.apk
java -jar "$P/sdk/tools/linux/lib/apksigner.jar" verify --verbose LocalSetup.apk
