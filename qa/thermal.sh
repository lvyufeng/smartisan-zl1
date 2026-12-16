#!/system/bin/sh
# Run on zl1 via adb shell. Temperatures use the units exposed by X720 026S.
set -eu
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
n=${1:-6}
case "$n" in ''|*[!0-9]*) exit 2;; esac
[ "$n" -ge 1 ] && [ "$n" -le 60 ] || exit 2
root=/sys/class/thermal
sensor() {
    for z in "$root"/thermal_zone*; do
        read -r kind < "$z/type" || continue
        if [ "$kind" = "$1" ]; then echo "$z/temp";return;fi
    done
    echo "Missing sensor $1" >&2
    exit 1
}
skin=$(sensor xo_therm_buf)
bat=$(sensor battery)
t4=$(sensor tsens_tz_sensor4)
t6=$(sensor tsens_tz_sensor6)
t9=$(sensor tsens_tz_sensor9)
t11=$(sensor tsens_tz_sensor11)
cpu=/sys/devices/system/cpu/cpu2/cpufreq
# Report deltas rather than treating a single scaling_cur_freq read as load.
prev_total=-1
freq_distribution() {
    total=0; low=0; high=0
    if [ -r "$cpu/stats/time_in_state" ]; then
        while read -r freq ticks; do
            total=$((total+ticks))
            if [ "$freq" -eq 307200 ];then low=$ticks;fi
            if [ "$freq" -ge 1824000 ];then high=$((high+ticks));fi
        done < "$cpu/stats/time_in_state"
    fi
    if [ "$prev_total" -ge 0 ] && [ "$total" -gt "$prev_total" ] && [ "$low" -ge "$prev_low" ] && [ "$high" -ge "$prev_high" ];then
        dt=$((total-prev_total))
        printf ',%s,%s' "$((1000*(low-prev_low)/dt))" "$((1000*(high-prev_high)/dt))"
    else
        printf ',NA,NA'
    fi
    prev_total=$total;prev_low=$low;prev_high=$high
}
echo "skin=$skin battery=$bat service=$(getprop init.svc.thermal-engine)" >&2
echo uptime_s,skin_proxy_c,battery_mc,tsens4_dc,tsens6_dc,tsens9_dc,tsens11_dc,big_max_khz,big_now_khz,gpu_now_hz,backlight,online,big_min_permille,big_1824plus_permille
while [ "$n" -gt 0 ]; do
    read -r uptime rest < /proc/uptime
    printf '%s' "$uptime"
    for f in "$skin" "$bat" "$t4" "$t6" "$t9" "$t11" "$cpu/scaling_max_freq" "$cpu/scaling_cur_freq" /sys/class/kgsl/kgsl-3d0/gpuclk /sys/class/leds/lcd-backlight/brightness /sys/devices/system/cpu/online;do
        if read -r v 2>/dev/null < "$f";then printf ',"%s"' "$v";else printf ',NA';fi
    done
    freq_distribution
    echo
    n=$((n-1))
    if [ "$n" -gt 0 ];then sleep 2;fi
done
