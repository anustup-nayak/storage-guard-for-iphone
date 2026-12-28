#!/usr/bin/env python3
"""Measure an iPhone over USB. Read-only: it runs only the three commands below.

  idevice_id -l                         find the phone
  ideviceinfo -q com.apple.disk_usage   free and total space
  ideviceinstaller list                 app sizes

Needs libimobiledevice and ideviceinstaller, a cable, and an unlocked phone that trusts this computer.
"""
import argparse, json, plistlib, shutil, subprocess, sys

GB = 1e9
TRUST = "Plug the phone in with a cable, unlock it, and tap Trust if it asks. The user enters the passcode."


def run(*cmd, timeout=90):
    if not shutil.which(cmd[0]):
        sys.exit(f"{cmd[0]} is not installed. Ask the user before installing; see references/usb-and-backup.md. "
                 "Screenshots of iPhone Storage work without it.")
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        sys.exit(f"{cmd[0]} got no answer from the phone. {TRUST}")
    if r.returncode:
        sys.exit(f"{cmd[0]} failed: {r.stderr.decode(errors='replace').strip()[:200]}\n{TRUST}")
    return r.stdout


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x >= 0


def unreadable(what):
    sys.exit(f"Could not read {what} from the phone. Use screenshots instead; don't guess the numbers.")


def plist(raw, what):
    start = raw.find(b"<?xml")
    try:
        return plistlib.loads(raw[max(start, 0):])
    except Exception:
        unreadable(what)


def pick_phone(wanted):
    ids = run("idevice_id", "-l").decode().split()
    if wanted:
        if wanted not in ids:
            sys.exit("That phone is not connected by USB.")
        return wanted
    if not ids:
        sys.exit(f"No phone found. {TRUST}")
    if len(ids) > 1:
        sys.exit("More than one device is connected. Unplug the others, or pass --udid with one of:\n" + "\n".join(ids))
    return ids[0]


def measure(udid):
    disk = plist(run("ideviceinfo", "-u", udid, "-q", "com.apple.disk_usage", "-x"), "storage figures")
    if not isinstance(disk, dict):
        unreadable("storage figures")
    total, free = disk.get("TotalDiskCapacity"), disk.get("AmountDataAvailable")
    if not (number(total) and number(free) and 0 < total and free <= total):
        sys.exit("The phone didn't report usable storage figures. Use screenshots instead; don't guess the numbers.")
    apps = plist(run("ideviceinstaller", "-u", udid, "list", "--user", "--xml", "-a", "CFBundleIdentifier",
                     "-a", "CFBundleDisplayName", "-a", "StaticDiskUsage", "-a", "DynamicDiskUsage"), "app sizes")
    if not isinstance(apps, list) or not all(
            isinstance(a, dict) and number(a.get("StaticDiskUsage", 0)) and number(a.get("DynamicDiskUsage", 0)) for a in apps):
        unreadable("app sizes")
    rows = [{"app": a.get("CFBundleDisplayName") or a.get("CFBundleIdentifier", "?"),
             "app_gb": a.get("StaticDiskUsage", 0) / GB, "data_gb": a.get("DynamicDiskUsage", 0) / GB} for a in apps]
    rows.sort(key=lambda a: -(a["app_gb"] + a["data_gb"]))
    return {"total_gb": total / GB, "free_gb": free / GB, "used_gb": (total - free) / GB, "apps": rows}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--udid")
    p.add_argument("--top", type=int, default=20)
    p.add_argument("--json", action="store_true")
    v = p.parse_args()
    m = measure(pick_phone(v.udid))
    if v.json:
        print(json.dumps(m, indent=1, ensure_ascii=False))
        sys.exit()
    print(f"{m['free_gb']:.1f} GB free of {m['total_gb']:.0f} (used {m['used_gb']:.1f})\n")
    print(f"{'App':32}{'App GB':>8}{'Data GB':>9}")
    for a in m["apps"][:v.top]:
        print(f"{a['app'][:31]:32}{a['app_gb']:8.2f}{a['data_gb']:9.2f}")
    if m["apps"] and not any(a["app_gb"] + a["data_gb"] for a in m["apps"]):
        print("Every app reports zero, so the phone isn't sharing app sizes. Use screenshots.")
    print("\nApp sizes are MINIMUMS: chat and video apps often keep far more in shared storage that USB can't see.")
    print("USB can't show System Data, Messages or reserved update space. Get those from Settings > General > iPhone Storage.")
    print(f"\nTo log: storage_log.py add --source usb --used {m['used_gb']:.1f} --total {m['total_gb']:.0f}")
