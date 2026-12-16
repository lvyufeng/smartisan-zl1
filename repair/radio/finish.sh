#!/sbin/sh
# Apply after precompile.sh in Android, in TWRP with /system mounted writable.
set -eu
[ "$(getprop ro.twrp.version)" = 3.7.0_9-0 ] || exit 2
cd /system || exit 2
old=6ec0611e6992e0dd0bc3bf2483ee7b510f4648e3e2986d5206c5064612952deb
grc=f09d5866f8ce03edb0006d555829d9da486aa5c44d62ccbfbeeafda395142e1f
v3=ea216a8db36e6360ae956fb31a688da32062eeb8e7fcc46316aec1167ab5cd2f
new=efa5b48d5115240d106f8dab4964033031602903e249d24feb27fcf54b03aecd
g=etc/gps.conf
bak=etc/.gps.before-xtra-pair
dir=priv-app/FusedLocation_Baidu
src=/data/local/tmp/zl1-flp-qa/FusedLocation_Baidu.odex
p=$dir/oat/arm64/FusedLocation_Baidu.odex
check() { echo "$1  $2" | sha256sum -c - || exit 1; }
label() {
    chown 0:0 "$1" || exit 1
    chmod "$2" "$1" || exit 1
    chcon u:object_r:system_file:s0 "$1" || exit 1
}
check 96bdeae39596f7097cffefcc9bdd67ef28545f0a03a17e0bc0cbe3f64ec1a8d8 "$dir/FusedLocation_Baidu.apk"
check 5c0dd8465ba9c06866e2d3186a6e45e530da622e9f1e78323dc38fb0869a92b7 framework/arm64/boot.art
case "$1" in
    odex)
        [ ! -e "$dir/oat" ] || exit 2
        check "$2" "$src"
        mkdir -p "$dir/oat/arm64" || exit 1
        label "$dir/oat" 0755
        label "$dir/oat/arm64" 0755
        cp "$src" "$p" || exit 1
        label "$p" 0644
        check "$2" "$p" ;;
    undo-odex)
        check "$2" "$p"
        rm "$p" && rmdir "$dir/oat/arm64" "$dir/oat" || exit 1 ;;
    xtra3|pair|grc)
        check "$old" "$g"
        [ ! -e "$bak" ] && [ ! -e "$g.new" ] || exit 2
        cp -p "$g" "$bak" || exit 1
        check "$old" "$bak"
        case "$1" in
            xtra3) expected=$v3; sed 's|/xtra2.bin|/xtra3grcej.bin|g' "$g" > "$g.new" ;;
            pair) expected=$new; sed '/^XTRA_SERVER_3=/d' "$g" > "$g.new" ;;
            grc) expected=$grc; sed 's/xtrapath1.izatcloud.net\/xtra2.bin/xtrapath4.izatcloud.net\/xtra3grc.bin/;s/xtrapath2.izatcloud.net\/xtra2.bin/xtrapath5.izatcloud.net\/xtra3grc.bin/;s/xtrapath3.izatcloud.net\/xtra2.bin/xtrapath6.izatcloud.net\/xtra3grc.bin/' "$g" > "$g.new" ;;
        esac
        check "$expected" "$g.new"
        label "$g.new" 0644
        mv "$g.new" "$g" || exit 1
        check "$expected" "$g" ;;
    undo-pair|undo-xtra3|undo-grc)
        case "$1" in
            undo-pair) check "$new" "$g" ;;
            undo-xtra3) check "$v3" "$g" ;;
            undo-grc) check "$grc" "$g" ;;
        esac
        check "$old" "$bak"
        label "$bak" 0644
        mv "$bak" "$g" || exit 1
        check "$old" "$g" ;;
    *) exit 2 ;;
esac
sync
