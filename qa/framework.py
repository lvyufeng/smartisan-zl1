"""Read-only ZL1 boot checks. Do not print location fixes or app data paths."""
import os
import re
import subprocess


def shell(command):
    return subprocess.check_output(['adb','-s',os.environ['ANDROID_SERIAL'],'shell',command],
                                   text=True,errors='replace',timeout=20,stdin=subprocess.DEVNULL)


def art_outcomes(log):
    """Count progress, explicit failure and unresolved cases after each address warning."""
    results = []
    latest = {}
    for line in log.splitlines():
        fields = line.split(None, 5)
        if len(fields) != 6 or not fields[2].isdigit():
            continue
        pid, message = fields[2], fields[5]
        if "Failed to find oatdata symbol at expected address" in message:
            latest[pid] = len(results)
            results.append("unknown")
        elif pid in latest:
            index = latest[pid]
            if any(marker in message for marker in
                   ("imageless running", "Could not create image space", "Fatal signal")):
                results[index] = "failed"
                del latest[pid]
            elif "registering native functions" in message:
                results[index] = "continued"
    return [results.count(label) for label in ("continued", "failed", "unknown")]


def main():
    if shell('getprop ro.product.device').strip() != 'le_zl1':
        raise SystemExit('wrong device')
    log = shell('logcat -d -v threadtime -s art:E AndroidRuntime:V libc:F SchedPolicy:E dex2oat:I KeyguardQuickCharge:E LocationManagerService:E')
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
    actions = {s.strip() for s in shell("dumpsys package | grep -F 'com.android.location.service.'").splitlines()}
    for pkg, interfaces in [
        ('com.qualcomm.location', ['FusedLocationProvider','v3.NetworkLocationProvider']),
        ('com.amap.android.location', ['v3.NetworkLocationProvider']),
        ('com.baidu.location.fused', ['FusedProvider','GeofenceProvider','ActivityRecognitionProvider']),
    ]:
        services = shell('dumpsys activity services '+pkg)
        for interface in interfaces:
            action = 'com.android.location.service.' + interface
            intent = 'intent={act=' + action + ' pkg=' + pkg + '}'
            active = any(intent in block and 'app=ProcessRecord{' in block
                         for block in services.split('* ServiceRecord{')[1:])
            print(pkg, interface, 'registered' if action+':' in actions else 'not listed',
                  'running' if active else 'no running service found')
    xtra = shell('logcat -d -s LocSvc_ApiV02:E')
    print('XTRA injection errors',sum('setXtraData' in s and 'failed status' in s
                                      for s in xtra.splitlines()))
    visible_log = shell('logcat -d -v threadtime -s IzatSvc_PassiveLocListener:E')
    print('IzatSvc_PassiveLocListener onLocationChanged errors',
          len(re.findall(r'\bE\s+IzatSvc_PassiveLocListener\s*:.*\bonLocationChanged\b', visible_log)))
    print(shell('getprop init.svc.thermal-engine;cat /sys/class/power_supply/battery/{status,capacity,current_now};cat /proc/uptime'))

    print("ART address warning continued/failed/unknown", art_outcomes(log))


if __name__ == "__main__":
    main()
