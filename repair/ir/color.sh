#!/bin/bash
set -eu
cd /srv/zl1
A=/srv/qin2pro/twrp350/android
B=$A/bionic/libc
N=$A/prebuilts/ndk/r16/platforms/android-23/arch-arm64/usr/lib
L=$PWD/work/m1/system/lib64
cd aosp6
clang++ --target=aarch64-linux-android23 -std=gnu++14 -DANDROID -D__ANDROID__ -DHAVE_ANDROID_OS -D__STDC_LIMIT_MACROS -D__STDC_FORMAT_MACROS -include memory -nostdinc++ -nostdlib -fno-exceptions -fno-rtti -fPIC -fstack-protector-strong -O2 \
 -isystem $A/external/libcxx/include -isystem $A/external/libcxxabi/include -isystem $B/include -isystem $B/kernel/uapi/asm-arm64 -isystem $B/kernel/uapi -isystem $B/kernel/android/uapi \
 -Icompat -Iframeworks_native/include -Isystem_core/include -I$A/libnativehelper/include_jni -I$A/prebuilts/ndk/r16/sysroot/usr/include \
 --ld-path=/usr/bin/aarch64-linux-gnu-ld -Wl,--allow-shlib-undefined -shared -Wl,-z,relro,-z,now,--hash-style=both,-soname,libcalibration_jni.so \
 "$N/crtbegin_so.o" ../repair/ir/color.cpp -L"$L" -lbinder -llog -lutils -lc++ -lc -lm -ldl "$N/crtend_so.o" -o ../repair/ir/color.so
sha256sum ../repair/ir/color.so
