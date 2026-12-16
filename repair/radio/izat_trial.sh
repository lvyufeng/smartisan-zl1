#!/sbin/sh
# ZL1 M1 6.1.3 only. Compare QNP preferred against EUI OSNLP, keep existing OS provider.
set -eu
[ "$(getprop ro.twrp.version)" = 3.7.0_9-0 ] || exit 2
cd /system/etc || exit 2
orig=46b8a81ed1bc17cdf1d9582fbbce2d9d4390a8573a06395e6b64096ab2675015
trial=bd586a7957b609de4a0057e83aa30959935922358537fd742542cf0320399d04
backup=.izat.conf.before-nlp
tmp=.izat.conf.trial
check() { echo "$1  $2" | sha256sum -c - || exit 1; }
[ ! -e "$tmp" ] || exit 2
trap 'rm -f "$tmp"' EXIT
case "$1" in
    apply)
        check "$orig" izat.conf
        if [ ! -e "$backup" ]; then cp -p izat.conf "$backup" || exit 1; fi
        check "$orig" "$backup"
        sed 's/^NLP_MODE = 4$/NLP_MODE = 1/' "$backup" > "$tmp" || exit 1
        expected=$trial ;;
    restore)
        check "$trial" izat.conf
        check "$orig" "$backup"
        cp -p "$backup" "$tmp" || exit 1
        expected=$orig ;;
    *) exit 2 ;;
esac
check "$expected" "$tmp"
chown 0:0 "$tmp" || exit 1
chmod 0644 "$tmp" || exit 1
chcon u:object_r:system_file:s0 "$tmp" || exit 1
mv "$tmp" izat.conf || exit 1
sync
check "$expected" izat.conf
