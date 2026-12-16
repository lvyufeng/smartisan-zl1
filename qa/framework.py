"""Read-only ZL1 boot checks. Do not print location fixes or app data paths."""
import os
import re
import subprocess


def shell(command):
    return subprocess.check_output(['adb','-s',os.environ['ANDROID_SERIAL'],'shell',command],
                                   text=True,errors='replace',timeout=20,stdin=subprocess.DEVNULL)


if shell('getprop ro.product.device').strip() != 'le_zl1':
    raise SystemExit('wrong device')
log = shell('logcat -d -v threadtime -s art:E SchedPolicy:E dex2oat:I KeyguardQuickCharge:E LocationManagerService:E')
for name, pattern in [('compiles',r'dex2oat took '),('scheduler errors','add_tid_to_cgroup failed'),
                      ('charge errors','readpowerCurrent error'),('location bind errors','Unable to bind')]:
    print(name,len(re.findall(pattern,log)))
paths = set()
for arch, stem, name in re.findall(
        r"Failed to find absolute path for '/data/dalvik-cache/(arm64|arm)/system@([\w@.-]+)@([\w.-]+)\.(?:apk|jar)@classes.dex'", log):
    if '..' in stem or '..' in name:
        continue
    paths.add('/system/'+stem.replace('@','/')+'/oat/'+arch+'/'+name+'.odex')
if paths:
    found = set(shell('ls '+' '.join(sorted(paths))).split())
    print('cache misses with prebuilt counterpart',len(found & paths),'of',len(paths))
    for path in sorted(paths - found):
        print('check separately',path)
actions = shell('dumpsys package | grep "com.android.location.service."')
for a in ['FusedLocationProvider','FusedProvider','GeofenceProvider','ActivityRecognitionProvider']:
    print(a, 'registered' if 'com.android.location.service.'+a+':' in actions else 'not listed')
print(shell('getprop init.svc.thermal-engine;cat /sys/class/power_supply/battery/{status,capacity,current_now};cat /proc/uptime'))
