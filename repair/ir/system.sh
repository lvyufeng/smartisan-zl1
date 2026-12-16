#!/sbin/sh
# Migrate the two known installed packages, retaining their original code directories.
set -eu
[ "$(getprop ro.twrp.version)" = 3.7.0_9-0 ] || exit 2
[ "$(getprop ro.product.device)" = le_zl1 ] || exit 2
grep -q ' /system ext4 rw,' /proc/mounts || exit 2
grep -q ' /data ext4 rw,' /proc/mounts || exit 2
a=/data/app
b=/data/.zl1-ir-before
r=com.letv.android.remotecontrol-2
q=com.uei.quicksetsdk.letv-1
s=/system/app
t=/system/.zl1-ir-stage
rh=78d917d2de673c44e08a754beafd3a5310a08fb1e6f983c33f98b18c12497925
qh=6d63508ba33ff038ff641de9a26c88c7923f4c835d21bcbcedaf4ecc081b26d7
check() { echo "$1  $2" | sha256sum -c -; }
libs() (
    cd "$1"
    sha256sum -c - <<'SUM'
90bc53e005b0e867f342ddacabfab9b43dfeceb08e6161f3514a08bfddeb68f6  libbvfixed.so
5c521a3e26390609a932ec448a83b5587386bba8991238392c19324fc1281bec  libcode.so
9c716b94c0c105071eeab187f278ca2f02f97e2f6e468cde24f8745144d62654  libirdevice.so
8a65ccf3654c5513caadb3fd0f838381a19281e9c355b051a427a8a3fdac9a82  libluajava.so
26ef5fcc869cfa35c445a7e4d7dfa9cec9e8b34450ad96188b751294c7ffb02a  libtruss.so
3c20aa13c2f797cc08cc108fd6475b419dfc48159356e1809a3f5ec89b203841  libtruss2.so
a5e4dd667bb1f3319219faf9d3f82876b6635bdf879a02a400181b99c476d6ed  libyzs_usc.so
SUM
)
verify() {
    check "$rh" "$1/Zl1Remote/Zl1Remote.apk"
    check "$qh" "$1/Zl1QuickSet/Zl1QuickSet.apk"
    libs "$1/Zl1Remote/lib/arm"
}
check 7fc986558c583dfb14e7d41cbb385676ac1f9b979fba71dd01f0c8f544f1e36a /system/etc/security/mac_permissions.xml
case "$1" in
 apply)
    for path in "$s/Zl1Remote" "$s/Zl1QuickSet" "$t" "$b"; do
        [ ! -e "$path" ] || exit 2
    done
    check "$rh" "$a/$r/base.apk"
    check "$qh" "$a/$q/base.apk"
    libs "$a/$r/lib/arm"
    mkdir "$t"
    mkdir -p "$t/Zl1Remote/lib/arm" "$t/Zl1QuickSet"
    cp "$a/$r/base.apk" "$t/Zl1Remote/Zl1Remote.apk"
    cp "$a/$q/base.apk" "$t/Zl1QuickSet/Zl1QuickSet.apk"
    for name in bvfixed code irdevice luajava truss truss2 yzs_usc; do
        cp "$a/$r/lib/arm/lib$name.so" "$t/Zl1Remote/lib/arm/"
    done
    for f in "$t"/* "$t"/Zl1Remote/lib "$t"/Zl1Remote/lib/arm "$t"/*/*.apk "$t"/Zl1Remote/lib/arm/*.so; do
        chown 0:0 "$f"
        if [ -d "$f" ]; then chmod 0755 "$f"; else chmod 0644 "$f"; fi
        chcon u:object_r:system_file:s0 "$f"
    done
    verify "$t"
    mkdir -m 0700 "$b"
    mv "$t/Zl1QuickSet" "$s/"
    mv "$t/Zl1Remote" "$s/"
    verify "$s"
    mv "$a/$q" "$b/"
    mv "$a/$r" "$b/"
    rmdir "$t" ;;
 restore)
    verify "$s"
    check "$rh" "$b/$r/base.apk"
    check "$qh" "$b/$q/base.apk"
    libs "$b/$r/lib/arm"
    for path in "$a"/com.letv.android.remotecontrol-* "$a"/com.uei.quicksetsdk.letv-* "$t"; do
        [ ! -e "$path" ] || exit 2
    done
    mkdir "$t"
    mv "$b/$r" "$a/"
    mv "$b/$q" "$a/"
    mv "$s/Zl1Remote" "$t/"
    mv "$s/Zl1QuickSet" "$t/"
    rmdir "$b" ;;
 *) exit 2 ;;
esac
sync
