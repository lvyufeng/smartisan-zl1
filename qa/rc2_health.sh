#!/system/bin/sh
# Read-only observations. Log counts are limited to the current ring buffer.
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
echo "year=$(date +%Y)"
echo "auto_time=$(settings get global auto_time)"
echo "touch_sounds=$(settings get system sound_effects_enabled)"
state=$(dumpsys nfc 2>/dev/null | grep -m1 '^mState=')
case "$state" in mState=on|mState=off) echo "nfc=${state#mState=}" ;; *) echo nfc=unknown ;; esac
logs=$(logcat -d -b main -b system -s NfcService:E IzatSvc_PassiveLocListener:E ActivityManager:E 2>/dev/null) || logs=''
case "$logs" in
    *' E '*) printf '%s\n' "$logs" | awk '
      /NfcService:.*applyRouting -20/ {n++}
      /IzatSvc_PassiveLocListener:.*Exiting with error/ {i++}
      /ActivityManager:.*Unable to mark boot complete for abi/ {a++}
      END {printf "nfc_routing_markers=%d\nizat_errors=%d\nart_marker_errors=%d\n",n,i,a}' ;;
    *) echo log_counts=unknown ;;
esac
