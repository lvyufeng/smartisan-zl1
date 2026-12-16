#!/system/bin/sh
# Read only. All memory sizes in /proc/meminfo and /proc/swaps are KiB.
set -eu
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
cat /proc/uptime
head -1 /proc/stat
cat /proc/swaps
grep -E '^(MemAvailable|AnonPages|SwapTotal|SwapFree|SwapCached):' /proc/meminfo
grep -E '^(pswpin|pswpout|allocstall|pgmajfault) ' /proc/vmstat
for f in disksize max_comp_streams comp_algorithm orig_data_size compr_data_size mem_used_total failed_reads failed_writes invalid_io;do
    if read -r value 2>/dev/null < "/sys/block/zram0/$f"; then
        echo "$f=$value"
    else
        echo "$f=NA"
    fi
done
printf 'swappiness='; cat /proc/sys/vm/swappiness
printf 'page_cluster='; cat /proc/sys/vm/page-cluster
