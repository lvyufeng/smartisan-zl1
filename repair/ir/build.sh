#!/bin/bash
set -eu
cd /srv/zl1/repair/ir
P=/srv/qin2pro/twrp350/android/prebuilts
export PATH="$P/jdk/jdk8/linux-x86/bin:$P/sdk/tools/linux/bin:$PATH"
sdk="$P/sdk/23/android.jar"
mkdir -p classes
javac -encoding UTF-8 -source 1.7 -target 1.7 -bootclasspath "$sdk" -d classes Remote.java
java -jar "$P/sdk/tools/linux/lib/dx.jar" --dex --output=classes.dex classes/
aapt package -f -M AndroidManifest.xml -I "$sdk" -F unsigned.apk
zip -q unsigned.apk classes.dex
umask 077
if [ ! -e remote.jks ];then
 openssl rand -hex 24 >remote.pass
 keytool -genkeypair -alias remote -keyalg RSA -keysize 2048 -validity 7300 -dname CN=Zl1Remote -keystore remote.jks -storepass:file remote.pass -keypass:file remote.pass
fi
keytool -exportcert -alias remote -keystore remote.jks -storepass:file remote.pass -file remote.der
java -jar "$P/sdk/tools/linux/lib/apksigner.jar" sign --ks remote.jks --ks-pass file:remote.pass --out Remote.apk unsigned.apk
for f in Remote.apk sdk.apk;do java -jar "$P/sdk/tools/linux/lib/apksigner.jar" verify --print-certs "$f"|grep 'SHA-256';done
sha256sum Remote.apk sdk.apk
