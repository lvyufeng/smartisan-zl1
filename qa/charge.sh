#!/system/bin/sh
# Read-only sample. Does not change battery state or charge limits.
set -eu
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
mode=default
if [ "$#" -gt 0 ]; then
    if [ "$#" -eq 1 ] && [ "$1" = --tsv ]; then
        mode=tsv
    else
        echo "usage: $0 [--tsv]" >&2
        exit 2
    fi
fi
cd /sys/class/power_supply/battery
if [ "$mode" = tsv ]; then
    read -r up rest < /proc/uptime || { echo "charge.sh: cannot read /proc/uptime" >&2; exit 1; }
    read -r status < status || { echo "charge.sh: cannot read battery status" >&2; exit 1; }
    read -r capacity < capacity || { echo "charge.sh: cannot read battery capacity" >&2; exit 1; }
    read -r current < current_now || { echo "charge.sh: cannot read battery current_now" >&2; exit 1; }
    if [ -z "$up" ] || [ -z "$status" ] || [ -z "$capacity" ] || [ -z "$current" ]; then
        echo "charge.sh: incomplete battery data" >&2
        exit 1
    fi
    log=$(logcat -d -s KeyguardQuickCharge:E) || { echo "charge.sh: logcat failed" >&2; exit 1; }
    if errors=$(printf '%s\n' "$log" | grep -c 'readpowerCurrent error'); then
        :
    else
        rc=$?
        if [ "$rc" -eq 1 ]; then
            errors=0
        else
            echo "charge.sh: error counting logcat entries" >&2
            exit 1
        fi
    fi
    state=$(printf '%s' "$status" | tr ' ' '_')
    printf '%s\t%s\t%s\t%s\t%s\n' "$up" "$state" "$capacity" "$current" "$errors"
    exit 0
fi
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
