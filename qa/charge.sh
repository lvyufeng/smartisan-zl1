#!/system/bin/sh
# Read-only sample. Does not change battery state or charge limits.
set -eu
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
cd /sys/class/power_supply/battery
read -r up rest < /proc/uptime
echo "elapsed=$up thermal=$(getprop init.svc.thermal-engine)"
for f in status capacity current_now voltage_now temp; do
    read -r value < "$f"
    echo "$f=$value"
done
echo "usb_type=$(cat /sys/class/power_supply/usb/type)"
dumpsys battery | grep -E 'UPDATES STOPPED|powered:|status:|level:|temperature:'
dumpsys power | grep -E 'mWakefulness=|Wake Locks: size='
echo "current_errors=$(logcat -d -s KeyguardQuickCharge:E | grep -c 'readpowerCurrent error' || true)"
