#!/bin/bash
# Opt the Android 6 framework into its native, motion-aware idle policy.
set -euo pipefail
cd /srv/zl1
echo 'a2d933f49c1ec611579af7803171c63683b2ee01c9bc295cb8be12f73a8f584c  work/m1/system/framework/framework-res.apk' | sha256sum -c -
cd repair/radio
mkdir -p res/values
cat >AndroidManifest.xml <<'XML'
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="org.zl1.idle" android:versionCode="3">
    <uses-sdk android:minSdkVersion="23" android:targetSdkVersion="23"/>
    <overlay android:targetPackage="android" android:priority="14"/>
    <application android:hasCode="false"/>
</manifest>
XML
cat >res/values/idle.xml <<'XML'
<resources>
    <bool name="config_enableAutoPowerModes">true</bool>
    <integer-array name="config_autoBrightnessLcdBacklightValues">
        <item>18</item><item>42</item><item>108</item><item>180</item><item>255</item>
    </integer-array>
    <string-array name="text_boom_trigger_area" translatable="false">
        <item>0.052</item><item>0.060</item><item>0.066</item><item>0.078</item><item>0.094</item>
    </string-array>
    <bool name="config_enableHardwareFlpOverlay">false</bool>
    <bool name="config_enableGeofenceOverlay">false</bool>
    <bool name="config_enableActivityRecognitionHardwareOverlay">false</bool>
    <string name="config_hardwareFlpPackageName" translatable="false">com.baidu.location.fused</string>
    <string name="config_geofenceProviderPackageName" translatable="false">com.baidu.location.fused</string>
    <string name="config_activityRecognitionHardwarePackageName" translatable="false">com.baidu.location.fused</string>
</resources>
XML
P=/srv/qin2pro/twrp350/android/prebuilts
export PATH="$P/jdk/jdk8/linux-x86/bin:$P/sdk/tools/linux/bin:$PATH"
aapt package -f -M AndroidManifest.xml -S res -I "$P/sdk/23/android.jar" -F idle-unsigned.apk
java -jar "$P/sdk/tools/linux/lib/apksigner.jar" sign --ks ../../offline/local.jks --ks-pass file:../../offline/local.pass --out Zl1Idle-v3.apk idle-unsigned.apk
java -jar "$P/sdk/tools/linux/lib/apksigner.jar" verify Zl1Idle-v3.apk
aapt dump --values resources Zl1Idle-v3.apk |grep 'config_enableAutoPowerModes'
sha256sum Zl1Idle-v3.apk
