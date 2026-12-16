#!/bin/bash
set -eu
cd /srv/zl1
N=/srv/qin2pro/twrp350/android/prebuilts/ndk/r16/platforms/android-23/arch-arm64/usr/lib
clang --target=aarch64-linux-android23 -std=c11 -Wall -Werror -O2 -fPIE -pie -nostdlib \
 --ld-path=/usr/bin/aarch64-linux-gnu-ld -Wl,--allow-shlib-undefined,-z,relro,-z,now,--hash-style=both,--dynamic-linker=/system/bin/linker64 \
 "$N/crtbegin_dynamic.o" qa/sensors.c -Lwork/m1/system/lib64 -landroid -lc "$N/crtend_android.o" -o qa/sensors-check
sha256sum qa/sensors-check
