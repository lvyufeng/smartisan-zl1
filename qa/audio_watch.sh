#!/system/bin/sh
# Only aggregate mixer counters. No UI, input, audio capture or device changes.
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
limit=${1:-45}
case "$limit" in ''|*[!0-9]*|0*) exit 2 ;; esac
[ "$limit" -le 120 ] || exit 2
i=0
prev=
while [ "$i" -le "$limit" ]; do
    row=$(dumpsys media.audio_flinger 2>/dev/null | awk '
        /Output thread/ { threads++ }
        threads==1 && /Standby:/ { state=$2 }
        threads==1 && /Total writes:/ { writes=$3 }
        END { if (writes ~ /^[0-9]+$/ && state ~ /^(yes|no)$/) print writes,state }')
    now=${row%% *}
    if [ -n "$now" ] && [ -n "$prev" ] && [ "$now" -ge "$prev" ]; then
        echo "sample=$i writes_delta=$((now-prev)) standby=${row#* }"
    else
        echo "sample=$i writes_delta=unknown"
    fi
    prev=$now
    i=$((i+1))
    if [ "$i" -le "$limit" ]; then sleep 1; fi
done
