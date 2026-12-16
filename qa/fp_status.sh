#!/system/bin/sh
# Read-only ZL1 diagnostics. No templates, input events or log buffers.
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
for name in gx_fpd fingerprintd; do
    state=$(getprop "init.svc.$name")
    case "$state" in running|stopped|restarting) ;; *) state=unknown ;; esac
    echo "$name=$state"
done
case "$(service check fingerprint 2>/dev/null)" in
    "Service fingerprint: found") binder=found ;;
    "Service fingerprint: not found") binder=missing ;;
    *) binder=unknown ;;
esac
echo "fingerprint_service=$binder"
power=$(dumpsys power 2>/dev/null | grep -m 1 'mWakefulness=')
case "${power#*mWakefulness=}" in
    Awake|Asleep|Dozing|Dreaming) echo "power=${power#*mWakefulness=}" ;;
    *) echo power=unknown ;;
esac
devices=$(cat /proc/bus/input/devices 2>/dev/null) || devices=''
case "$devices" in
    *gf318m*) echo gf318m=present ;;
    *'N: Name='*) echo gf318m=absent ;;
    *) echo gf318m=unknown ;;
esac
