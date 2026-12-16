#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
[ "$(getprop init.svc.thermal-engine)" = running ] || exit 2
dumpsys power | grep -q 'mWakefulness=Asleep' || exit 2
sample() {
    for i in 0 2; do
        total=0; high=0;
        while read -r f t; do
            total=$((total+t))
            if [ "$f" -ge 1324800 ]; then high=$((high+t)); fi
        done < /sys/devices/system/cpu/cpu$i/cpufreq/stats/time_in_state
        echo "cpu$i $total $high"
    done
    dumpsys gfxinfo com.android.systemui | grep -E 'Total frames rendered:|Janky frames:' | head -2
    dumpsys gfxinfo com.smartisanos.keyguard | grep -E "Total frames rendered:|Janky frames:" | head -2
    cat /sys/class/thermal/thermal_zone28/temp /sys/class/thermal/thermal_zone29/temp
}
sample
for n in 1 2 3 4; do
    input keyevent 224
    sleep 1
    input keyevent 223
    sleep 1
done
sample
