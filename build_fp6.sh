#!/bin/bash
set -euo pipefail
A=/srv/qin2pro/twrp350/android
N=$A/prebuilts/ndk/r16/platforms/android-23/arch-arm64/usr/lib
B=$A/bionic/libc
L=$PWD/work/m1/system/lib64
cd aosp6
mkdir -p compat/linux
ln -sf "$B/kernel/uapi/linux/android/binder.h" compat/linux/binder.h
clang++ --target=aarch64-linux-android23 -std=gnu++14 -DANDROID -D__ANDROID__ -DHAVE_ANDROID_OS -D__STDC_LIMIT_MACROS -D__STDC_FORMAT_MACROS -include memory -nostdinc++ -nostdlib -fno-exceptions -fno-rtti -fPIE -fstack-protector-strong -O2 \
 -isystem $A/external/libcxx/include -isystem $A/external/libcxxabi/include -isystem $B/include -isystem $B/kernel/uapi/asm-arm64 -isystem $B/kernel/uapi -isystem $B/kernel/android/uapi \
 -Icompat -Iframeworks_native/include -Isystem_core/include -Ihardware_libhardware/include -Isystem_security/keystore/include \
 --ld-path=/usr/bin/aarch64-linux-gnu-ld -Wl,--allow-shlib-undefined -pie -Wl,-z,relro,-z,now,--hash-style=both,--dynamic-linker=/system/bin/linker64 \
 "$N/crtbegin_dynamic.o" system_core/fingerprintd/*.cpp -L"$L" -lbinder -llog -lhardware -lutils -lkeystore_binder -lcutils -lc++ -lc -lm -ldl "$N/crtend_android.o" -o fingerprintd
