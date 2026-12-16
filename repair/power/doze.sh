#!/system/bin/sh
# Only tune pre-idle waits. Android 6 stores this global setting in /data.
set -eu
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
key=device_idle_constants
target=inactive_to=900000,idle_after_inactive_to=600000
current=$(settings get global "$key")
case "$current" in
    null|"$target") ;;
    *) echo "Existing custom idle settings left untouched" >&2; exit 3 ;;
esac
case "${1:-}" in
    apply) expected=$target ;;
    restore) expected=null ;;
    *) echo "usage: doze.sh apply|restore" >&2; exit 2 ;;
esac
if [ "$current" != "$expected" ]; then
    if [ "$expected" = null ]; then
        settings delete global "$key"
    else
        settings put global "$key" "$target"
    fi
fi
[ "$(settings get global "$key")" = "$expected" ] || exit 4
echo "$key=$expected"
