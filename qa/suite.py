"""Read-only Smartisan app counters on the authorized ADB host."""
import collections
import csv
import json
import sys
import os
import re
import subprocess


def shell(command):
    return subprocess.check_output(
        ['adb', '-s', os.environ['ANDROID_SERIAL'], 'shell', command],
        stdin=subprocess.DEVNULL, timeout=20, text=True, errors='replace').strip()


def snapshot():
    if shell('getprop ro.product.device') != 'le_zl1':
        raise ValueError('expected le_zl1')
    elapsed = float(shell('cat /proc/uptime').split()[0])
    targets = {s.rsplit('=', 1)[-1] for s in shell('pm list packages -f').splitlines()
               if 'smartisan' in s.lower() or 'com.cootek.smartdialer' in s}
    packages = shell('dumpsys package packages | grep -E "^  Package |^    userId="')
    ids = dict(re.findall(r'Package \[([^]]+)\].*\n +userId=(\d+)', packages))
    owners = collections.Counter(ids.values())
    names = {p: ids[p] for p in targets if p in ids}
    if targets - names.keys():
        raise ValueError('incomplete package mapping')
    net = collections.defaultdict(lambda: [0, 0, 0, 0])
    stats = shell('cat /proc/net/xt_qtaguid/stats')
    if not stats.startswith('idx '):
        raise ValueError('network counters unavailable')
    for line in stats.splitlines()[1:]:
        row = line.split()
        if row[2] == '0x0' and row[1] != 'lo' and row[3] in names.values():
            v = net[row[3]]
            for i in range(4):
                v[i] += int(row[5+i])
    alarms = shell('dumpsys alarm')
    wakes = {p: int(n) for p, n in re.findall(
        r'^  [\w]+:([\w.]+) \+\S+ running, (\d+) wakeups:', alarms, re.M)
             if p in names}
    pending = collections.Counter(p for p in re.findall(
        r'_WAKEUP #\d+: Alarm\{.*? ([\w.]+)\}', alarms) if p in names)
    procs = {}
    for line in shell('ps').splitlines():
        row = line.split()
        if row and row[-1].split(':')[0] in names and row[1].isdigit():
            procs[row[1]] = row[-1]
    cpu = {}
    if procs:
        for line in shell('cat ' + ' '.join('/proc/'+p+'/stat' for p in procs)).splitlines():
            pid = line.split()[0]
            if pid in procs:
                fields = line.rsplit(') ', 1)[1].split()
                cpu[procs[pid]+'#'+pid+'#'+fields[19]] = int(fields[11])+int(fields[12])
    return dict(time=elapsed, names=names, shared=sorted(set(names.values()) &
                {u for u in owners if owners[u] > 1}), net=net, cpu=cpu,
                wakes=wakes, pending=pending,
                power=shell('dumpsys power | grep -E "mWakefulness=|Wake Locks: size="'))


def compare(a, b, stream):
    if a['names'] != b['names'] or a['shared'] != b['shared'] or b['time'] <= a['time']:
        raise ValueError('use ordered snapshots from the same boot and package set')
    out = csv.writer(stream)
    out.writerow(['package', 'uid', 'shared', 'wakeups_since_boot', 'wakeups_delta',
                  'pending_wakeup_alarms', 'rx_bytes_total', 'tx_bytes_total',
                  'rx_bytes_delta', 'tx_bytes_delta', 'cpu_ticks_delta'])
    for p, uid in sorted(b['names'].items()):
        shared = uid in b['shared']
        w = b['wakes'].get(p, 0)
        dw = w - a['wakes'].get(p, 0)
        net = ['', '', '', '']
        if not shared and uid in b['net']:
            rx, _, tx, _ = b['net'][uid]
            r, _, t, _ = a['net'].get(uid, [0]*4)
            net = [rx, tx, rx-r, tx-t]
            if min(net) < 0:
                raise ValueError('network counter reset')
        if dw < 0:
            raise ValueError('alarm counter reset')
        def processes(s):
            return {k for k in s['cpu'] if k.split('#')[0].split(':')[0] == p}
        keys = processes(b)
        ticks = ''
        if keys and keys == processes(a):
            ticks = sum(b['cpu'][k]-a['cpu'][k] for k in keys)
        out.writerow([p, uid, shared, w, dw, b['pending'].get(p, 0), *net, ticks])


if __name__ == '__main__':
    if len(sys.argv) == 1:
        print(json.dumps(snapshot(), sort_keys=True))
    elif len(sys.argv) == 3:
        with open(sys.argv[1]) as first, open(sys.argv[2]) as last:
            compare(json.load(first), json.load(last), sys.stdout)
    else:
        raise SystemExit('usage: suite.py [before.json after.json]')
