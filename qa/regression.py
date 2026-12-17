"""One-shot Android 6 checks for an explicitly selected, authorized ZL1."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import time

PROBES = {
    "boot": ("getprop sys.boot_completed", "1"),
    "provisioned": ("settings get global device_provisioned", "1"),
    "setup": ("settings get secure user_setup_complete", "1"),
    "screen_off_fingerprint": ("settings get global quick_unlock_when_screen_off", "1"),
    "doze": ("dumpsys deviceidle enabled", "1"),
    "hal3_property": ("getprop persist.camera.HAL3.enabled", "1"),
    "thermal": ("getprop init.svc.thermal-engine", "running"),
    "zygote": ("getprop init.svc.zygote", "running"),
    "camera_service": ("service check media.camera", "Service media.camera: found"),
    "zram": ("cat /proc/swaps", None),
    "launcher_process": ("ps | awk '$NF==\"com.smartisanos.launcher\"{print \"running\";exit}'", "running"),
    "remote_files": (Path(__file__).with_name("ir_system.sh").read_text(), "system paths and 7 ARM libraries OK"),
}


def evaluate(name, raw):
    value = raw.strip()
    if name == "camera_service" and value == "Service media.camera: not found":
        return "FAIL"
    if not value or re.search(r"denied|error|exception|not found|unknown|unsupported", value, re.I):
        return "SKIP"
    if name == "zram":
        lines = value.splitlines()
        if lines[0].split()[:3] != ["Filename", "Type", "Size"]:
            return "SKIP"
        for line in lines[1:]:
            fields = line.split()
            if len(fields) < 3 or not fields[2].isdigit():
                return "SKIP"
            if fields[0].endswith("/zram0") and 520000 <= int(fields[2]) <= 524288:
                return "PASS"
        return "FAIL"
    if value.splitlines()[-1] == PROBES[name][1]:
        return "PASS"
    return "FAIL" if value in {"0", "null", "false", "stopped", "restarting"} else "SKIP"


def adb(serial, *args):
    try:
        proc = subprocess.run(["adb", "-s", serial, *args], timeout=20,
                              capture_output=True, text=True, errors="replace",
                              stdin=subprocess.DEVNULL)
        return proc.stdout.strip() if proc.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def check(serial, port):
    results = dict.fromkeys(PROBES, "SKIP")
    if adb(serial, "get-state") != "device":
        return "adb_unavailable", results
    if port and adb(serial, "get-devpath") != port:
        return "port_mismatch", results
    if adb(serial, "shell", "getprop ro.product.device") != "le_zl1":
        return "device_mismatch", results
    if not adb(serial, "shell", "getprop ro.smartisan.version").startswith("6.1.3-"):
        return "version_mismatch", results
    for name, (command, _) in PROBES.items():
        results[name] = evaluate(name, adb(serial, "shell", command))
        if name == "boot" and results[name] != "PASS":
            return "boot_pending", results
    if adb(serial, "get-state") != "device":
        return "disconnected", results
    return "sampled", results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port")
    parser.add_argument("--wait", type=int, default=0, help="seconds to await authorized ADB")
    args = parser.parse_args()
    serial = os.environ.get("ANDROID_SERIAL")
    if not serial:
        parser.error("set ANDROID_SERIAL")
    deadline = time.monotonic() + args.wait
    while True:
        state, results = check(serial, args.port)
        print(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "state": state,
                          "counts": Counter(results.values()), "checks": results}), flush=True)
        left = deadline - time.monotonic()
        if left <= 0 or state not in {"adb_unavailable", "boot_pending", "disconnected"}:
            break
        time.sleep(min(60, left))
    if state != "sampled":
        return 2
    return 1 if "FAIL" in results.values() else 2 if "SKIP" in results.values() else 0


if __name__ == "__main__":
    raise SystemExit(main())
