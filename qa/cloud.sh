#!/bin/bash
# Run on an authorized adb host. Only output package-level counters.
set -euo pipefail
: "${ANDROID_SERIAL:?Set ANDROID_SERIAL to the ZL1 serial}"
phone() { timeout 12 adb -s "$ANDROID_SERIAL" shell "$1" </dev/null | tr -d '\r'; }
[[ $(phone 'getprop ro.product.device') == le_zl1 ]]
pkg=com.smartisanos.cloudsync
uid=$(phone "dumpsys package $pkg" | awk '/^    userId=/{split($1,a,"=");print a[2]}')
[[ $uid =~ ^[0-9]+$ ]]
phone "cat /proc/uptime; dumpsys power | grep -E 'mWakefulness=|Wake Locks: size='; dumpsys alarm" |
    awk 'NR==1{print "elapsed",$1} /mWakefulness=|Wake Locks: size=|Next wakeup:|ELAPSED_WAKEUP .*com.smartisanos.cloudsync}|HeartbeatInfo.*smartisan.push/{print}
    /:com.smartisanos.cloudsync .*running/{print; active=1; next}
    active && /alarms, last/{timing=$0;next}
    active && /walarm.*smartisan.push.PENDING_INTENT/{print timing;active=0}
    active && /^  [^ ]/{active=0}'
phone "cat /proc/net/xt_qtaguid/stats" | awk -v u="$uid" '
    $4==u && $3=="0x0"{rx+=$6;rp+=$7;tx+=$8;tp+=$9;n++}
    END{if(n)print "bytes_rx packets_rx bytes_tx packets_tx",rx,rp,tx,tp;else print "no network counters"}'
phone 'cat /proc/net/tcp /proc/net/tcp6' | awk -v u="$uid" '
    $8==u {n++; if($4=="01")e++} END{print "tcp total/established",n+0,e+0}'
phone "ps | grep ' com[.]smartisanos[.]cloudsync' || true" | while read -r user pid rest; do
    name=${rest##* }
    [[ $name == "$pkg" || $name == "$pkg":* ]] || continue
    [[ $pid =~ ^[0-9]+$ ]] || exit 2
    phone "cat /proc/$pid/stat" | awk -v p="$name" '{print p,"pid",$1,"start",$22,"cpu_ticks",$14+$15}'
done
