#!/system/bin/sh
# Two read-only snapshots, one before unplugging and one after reconnecting.
# Do not run continuous polling during idle. Use the same boot for both.
set -eu
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
dumpsys gfxinfo com.android.systemui | grep -m 1 'Uptime:.*Realtime:' || true
head -3 /sys/kernel/debug/lpm_stats/suspend
grep -E "^(success|fail|failed_[a-z_]+):[[:space:]]*[0-9]+[[:space:]]*$" /sys/kernel/debug/suspend_stats
dumpsys power | tr -d '\000' | grep -E 'mWakefulness=|mHolding.*SuspendBlocker=|Wake Locks: size=|mDeviceIdleMode='
dumpsys deviceidle | grep -E 'mEnabled=|mForceIdle=|mScreenOn=|mCharging=|mState='
dumpsys battery | grep -E 'powered:|level:|temperature:'
dumpsys batterystats | grep -E 'Time on battery screen off:|Total run time:'
echo "USB mode: $(getprop sys.usb.state)"
cat /sys/devices/soc/6a00000.ssusb/power/{runtime_status,runtime_suspended_time}
for metric in status current_now charge_counter; do
    node=/sys/class/power_supply/battery/$metric
    if [ -r "$node" ] && read -r val 2>/dev/null < "$node"; then
        echo "battery_$metric=$val"
    fi
done
if [ -r /sys/kernel/debug/wakeup_sources ]; then
    grep -E '^((6a00000\.ssusb|qcom_rx_wakelock|PowerManagerService\.WakeLocks|Fp_wakelock|PowerManagerService\.Broadcasts|qpnp_fg_update_sram)|ipc[0-9a-fA-F]{8}_kworker/u?[0-9]+:[0-9]+)([[:space:]]|$)' /sys/kernel/debug/wakeup_sources |
    while read -r name count events wakeups expired active total rest; do
        echo "source=$name events=$events wakeups=$wakeups active_ms=$active total_ms=$total"
    done
fi
