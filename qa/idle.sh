#!/system/bin/sh
# Two read-only snapshots, one before unplugging and one after reconnecting.
# Do not run continuous polling during idle. Use the same boot for both.
set -eu
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
dumpsys gfxinfo com.android.systemui | grep -m 1 'Uptime:.*Realtime:' || true
head -3 /sys/kernel/debug/lpm_stats/suspend
head -2 /sys/kernel/debug/suspend_stats
dumpsys power | tr -d '\000' | grep -E 'mWakefulness=|mHolding.*SuspendBlocker=|Wake Locks: size=|mDeviceIdleMode='
dumpsys deviceidle | grep -E 'mEnabled=|mForceIdle=|mScreenOn=|mCharging=|mState='
dumpsys battery | grep -E 'powered:|level:|temperature:'
dumpsys batterystats | grep -E 'Time on battery screen off:|Total run time:'
echo "USB mode: $(getprop sys.usb.state)"
cat /sys/devices/soc/6a00000.ssusb/power/{runtime_status,runtime_suspended_time}
