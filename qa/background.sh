#!/system/bin/sh
# Pass durations in seconds. Samples CPU time for process groups, including threads.
# Output per process: name, PID, start ticks, user + system ticks.
# Match both PID and start ticks before taking a delta. This kernel uses 100 ticks/s.
set -eu
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
[ "$#" -gt 0 ] || set -- 40 40 40
for delay in 0 "$@"; do
    case $delay in ''|*[!0-9]*) exit 2 ;; esac
    [ "$delay" -le 600 ] || exit 2
    sleep "$delay"
    read -r now rest < /proc/uptime
    echo "time $now"
    head -1 /proc/stat
    ps | while read -r user pid ppid vsz rss wchan pc state name; do
        case "$name" in
            com.smartisanos.intelligenwords*|com.smartisanos.keyguard*|com.android.systemui*|com.smartisanos.launcher|com.smartisanos.cloudsync*|com.smartisanos.appstore*|com.smartisanos.gamestore*|com.smartisanos.tracker*|com.smartisanos.ideapills*|system_server|/system/bin/surfaceflinger|surfaceflinger|com.android.settings)
                read -r line < "/proc/$pid/stat" || exit 1
                fields=${line##*) }
                set -- $fields
                echo "proc $name $pid ${20} $((${12}+${13}))"
                ;;
        esac
    done
    dumpsys power | grep -E 'mWakefulness=|Wake Locks: size=|mHolding.*SuspendBlocker='
    cat /sys/class/thermal/thermal_zone28/temp /sys/class/thermal/thermal_zone29/temp
done
