"""Compare one-shot ZL1 sensor reports from two boots. No raw sensor data."""
from pathlib import Path
import argparse
import re

def check(text):
    counts = {int(t): int(n) for t,n in re.findall(
        r'^type=(\d+) present=1 rc=0 events=(\d+)', text, re.M)}
    if any(counts.get(i,0)<2 for i in (1,2,4,11)):
        return 'missing events for accelerometer, magnetic field, gyro or rotation vector'
    metrics = re.findall(r'^mag_valid=(\d+) mag_changed=(\d+) mag_forward=(\d+)', text, re.M)
    if len(metrics)!=1:
        return 'expected one report with magnetic sample quality counters'
    valid, changed, forward = map(int,metrics[0])
    if valid!=counts[2] or valid!=forward or not 0<changed<valid:
        return 'invalid, static or non-monotonic magnetic samples'
    return None

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reports',type=Path,nargs=2)
    args=parser.parse_args()
    if args.reports[0].samefile(args.reports[1]):
        parser.error('supply separate captures from before and after reboot')
    for path in args.reports:
        error=check(path.read_text())
        if error:
            raise SystemExit(f'{path}: {error}')
    print('Both reports have changing samples. Verify boot separation and heading separately.')
