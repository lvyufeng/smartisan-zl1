#!/sbin/sh
# TWRP 3.7, /system mounted rw. Stock 026S package, no resigning.
set -eu
[ "$(getprop ro.twrp.version)" = 3.7.0_9-0 ] || exit 2
cd /system || exit 2
dir=priv-app/FusedLocation_Baidu
p=$dir/FusedLocation_Baidu.apk
o=vendor/overlay/Zl1Idle.apk
backup=vendor/.zl1-idle-before-flp
old=740fb06d844c2a6c497bc1596b5ac0a45c7afaa00adfc622a2680301016f6959
new=18597872d5a1b1999353f4d0f28b5d29eee3a62ca4ad0863bb0eb46902b018dc
stock=96bdeae39596f7097cffefcc9bdd67ef28545f0a03a17e0bc0cbe3f64ec1a8d8
check() { echo "$1  $2" | sha256sum -c - || exit 1; }
label() {
    chown 0:0 "$1" || exit 1
    chmod "$2" "$1" || exit 1
    chcon u:object_r:system_file:s0 "$1" || exit 1
}
case "$1" in
    apply)
        check "$old" "$o"
        check "$new" /tmp/Zl1Idle-v3.apk
        check "$stock" /tmp/FusedLocation_Baidu.apk
        [ ! -e "$dir" ] && [ ! -e "$backup" ] || exit 2
        cp -p "$o" "$backup" || exit 1
        check "$old" "$backup"
        mkdir "$dir" || exit 1
        label "$dir" 0755
        cp /tmp/FusedLocation_Baidu.apk "$p" || exit 1
        label "$p" 0644
        check "$stock" "$p"
        src=/tmp/Zl1Idle-v3.apk
        expected=$new ;;
    restore)
        check "$new" "$o"
        check "$stock" "$p"
        check "$old" "$backup"
        src=$backup
        expected=$old ;;
    *) exit 2 ;;
esac
tmp=vendor/.zl1-idle-stage
[ ! -e "$tmp" ] || exit 2
cp "$src" "$tmp" || exit 1
check "$expected" "$tmp"
label "$tmp" 0644
mv "$tmp" "$o" || exit 1
check "$expected" "$o"
if [ "$1" = restore ]; then
    rm "$p" || exit 1
    rmdir "$dir" || exit 1
    rm "$backup" || exit 1
fi
sync
