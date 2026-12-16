#!/system/bin/sh
# Start with the phone asleep and locked. No simulated touch or unlock.
set -eu
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
dumpsys power | grep -q 'mWakefulness=Asleep' || exit 2
pid=$(ps | while read -r user id rest; do
    case "$rest" in *" com.smartisanos.keyguard") echo "$id";; esac
done)
[ -r "/proc/$pid/stat" ] || exit 2
trap 'input keyevent 223' EXIT
input keyevent 224
for delay in 1 1 1 1 1 2 2 2 2; do
    sleep "$delay"
    read -r now rest < /proc/uptime
    echo "uptime $now pid $pid"
    dumpsys gfxinfo com.smartisanos.keyguard | grep -m1 'Total frames rendered'
    cut -d ' ' -f 14,15 "/proc/$pid/stat"
    dumpsys power | grep 'mWakefulness='
done
