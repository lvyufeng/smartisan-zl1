#!/sbin/sh
# TWRP on ZL1 only. Run with /system mounted rw.
set -eu
[ "$(getprop ro.twrp.version)" = 3.7.0_9-0 ] || exit 2
cd /system/etc || exit 2
check() { echo "$1  $2" | sha256sum -c - || exit 1; }
check 496830eef91a5cde2f4c99f0a70179b17e8f4fb2f5bb51df08d890fd9e43fc57 ../lib/hw/audio.primary.msm8996.so
check 35c88cf4f49211776816e7ded7d028335f2984844c1fb1fd566b795c32b74f84 mixer_paths_letv.xml
stage() {
    name=$1
    old=$2
    new=$3
    backup=.$name.before-zl1-media
    tmp=.$name.zl1-stage
    [ ! -e "$tmp" ] || exit 2
    case "$action" in
        apply)
            check "$old" "$name"
            check "$new" "/tmp/zl1-$name"
            if [ ! -e "$backup" ];then cp -p "$name" "$backup" || exit 1;fi
            check "$old" "$backup"
            cp "/tmp/zl1-$name" "$tmp" || exit 1
            check "$new" "$tmp" ;;
        restore)
            check "$new" "$name"
            check "$old" "$backup"
            cp "$backup" "$tmp" || exit 1
            check "$old" "$tmp" ;;
        *) exit 2 ;;
    esac
    chown 0:0 "$tmp"
    chmod 0644 "$tmp"
    chcon u:object_r:system_file:s0 "$tmp" || exit 1
}
action=$1
stage media_profiles.xml 1185e38ed707230bd5647e10da80725bf73e767c74f76f95a70270cde0c18edc 4a155bf3ed11e67d45d3913d36f66e6914f94d213f43b2f094c6e18bf0200edf
stage audio_policy.conf 7b129995c6acecaeb3b5d7024a5fa044c5b1d2df9a0aa1bdb14fee2fa4f56c70 6baaf42025d0d33ecf96cb69baa051a90ba6f7f20d85cf9c6965593d355320d1
for f in media_profiles.xml audio_policy.conf;do
    mv ".$f.zl1-stage" "$f" || exit 1
    sha256sum "$f"
done
sync
