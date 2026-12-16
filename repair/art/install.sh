#!/sbin/sh
# TWRP, /system mounted writable. Supply the digest recorded at build time.
set -eu
[ "$(getprop ro.twrp.version)" = 3.7.0_9-0 ] || exit 2
cd /system/framework || exit 2
check() { echo "$1  $2" | sha256sum -c - || exit 1; }
check 5c0dd8465ba9c06866e2d3186a6e45e530da622e9f1e78323dc38fb0869a92b7 arm64/boot.art
check 262c4a747eea0576496a1b1ff1146ffa5dc1bb0c48570caeda1351b2707e09b6 com.qti.dpmframework.jar
p=oat/arm64/com.qti.dpmframework.odex
src=/data/local/tmp/zl1-dpm-qa/com.qti.dpmframework.odex
case "$1" in
    apply)
        [ ! -e "$p" ] && [ ! -e "$p.new" ] || exit 2
        check "$2" "$src"
        cp "$src" "$p.new" || exit 1
        check "$2" "$p.new"
        chown 0:0 "$p.new" || exit 1
        chmod 0644 "$p.new" || exit 1
        chcon u:object_r:system_file:s0 "$p.new" || exit 1
        mv "$p.new" "$p" || exit 1
        check "$2" "$p" ;;
    restore)
        check "$2" "$p"
        rm "$p" || exit 1 ;;
    *) exit 2 ;;
esac
sync
