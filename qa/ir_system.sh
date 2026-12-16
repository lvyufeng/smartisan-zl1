#!/system/bin/sh
# Read-only package and native library checks, no device commands.
set -eu
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
check() {
    path=$(pm path "$1")
    echo "$path"
    [ "$path" = "package:/system/app/$2/$2.apk" ] || exit 3
    flags=$(dumpsys package "$1" | grep 'pkgFlags=')
    echo "$flags"
    case "$flags" in *UPDATED_SYSTEM_APP*|*PRIVILEGED*) exit 4;; esac
    case "$flags" in *" SYSTEM "*) ;; *) exit 5;; esac
}
check com.uei.quicksetsdk.letv Zl1QuickSet
check com.letv.android.remotecontrol Zl1Remote
for lib in bvfixed code irdevice luajava truss truss2 yzs_usc; do
    [ -r "/system/app/Zl1Remote/lib/arm/lib$lib.so" ] || exit 6
done
echo "system paths and 7 ARM libraries OK"
