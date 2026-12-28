#!/usr/bin/env python3
"""Blocks common commands and file edits that could wipe things from an iPhone or change who is protected.

A seat belt, not a cage: it can't see taps on a mirrored screen or inside other scripts, and it can be got round.
Ways round it that we know of are listed in tests/test_blocker.py and docs/TESTING.md.
"""
import json, posixpath, re, sys

ARGS = r"[^\n;|&]*"
MINE = ".storage-guard-for-iphone"
# (a word that must be present, the pattern, why). The first word is a fast check, so long commands stay fast.
RULES = [
    ("ideviceinstaller", rf"\bideviceinstaller\b{ARGS}?(\s(uninstall|install|upgrade|archive|restore|remove-archive)\b|\s(?-i:-[a-zA-Z]*[Uigr])\b)", "adds or removes apps on the phone"),
    ("afcclient", r"\bafcclient\b", "can delete phone files with no way back"),
    ("idevicebackup", rf"\bidevicebackup2?\b{ARGS}?\s(restore|erase|unback|changepw|encryption)\b", "can erase or overwrite the phone"),
    ("idevice", r"\b(idevicerestore|ideviceactivation|ideviceprovision)\b", "can erase or change the phone"),
    ("pymobiledevice3", rf"\bpymobiledevice3\b{ARGS}?\s(uninstall|install|erase|restore|rm|remove|push|shell)\b", "can erase or change the phone"),
    ("cfgutil", rf"\bcfgutil\b{ARGS}?\s(erase|restore|remove-app|remove-profile|install-app|install-profile|clear-passcode)\b", "can erase or change the phone"),
    ("devicectl", rf"\bdevicectl\b{ARGS}?\s(uninstall|install|erase)\b", "adds or removes things on the phone"),
    ("imole", rf"\bimole\s+clean\b(?!{ARGS}\s--dry-run\b)", "deletes photos from the phone"),
    ("ifuse", rf"(?<!install )(?<!install\t)\bifuse\s+(?!{ARGS}-o\s*[\w,=]*\bro\b)[^\s;|&]", "mounts the phone so files can be deleted; add -o ro"),
    ("guard_profile.py", r"\bguard_profile\.py['\"]?\s+remove\b", "removes a protection"),
]
CHANGES = re.compile(r">|\b(tee|sed|perl|cp|mv|rm|ln|dd|rsync|install|truncate|touch|chmod|chown|unlink|shred|trash|rmtree|write_text|write|open|ditto)\b")


def tidy(cmd):
    cmd = re.sub(r"\\\r?\n", " ", cmd)
    cmd = re.sub(r"\d?>&\d|(\d|&)?>\s?/dev/null", " ", cmd)  # these only hide or join messages
    return re.sub(r"[ \t]+", " ", cmd)


def reason(tool, args):
    if tool != "Bash":
        path = posixpath.normpath(str(args.get("file_path") or args.get("notebook_path") or "").replace("\\", "/")).lower()
        return "changes who is protected" if path.endswith(MINE + "/profile.json") else None
    cmd = tidy(str(args.get("command", "")))
    low = cmd.lower()
    if "osascript" in low and "photos" in low and re.search(r"\b(delete|remove)\b", low):
        return "deletes in the Photos app"
    if ".photoslibrary" in low and re.search(r"\b(rm|mv|trash|unlink|rmtree|shred)\b", low):
        return "removes the photo library"
    if MINE in low and CHANGES.search(low):
        return "could change who is protected"
    if "home=" in low and re.search(r"\b(guard_profile|photos_tool)\.py", low):
        return "uses a different protected list"
    for word, rule, why in RULES:
        if word in low:
            if len(cmd) > 20000:
                return "is too long to check and names a tool that can change the phone"
            if re.search(rule, cmd, re.I):
                return why
    return None


if __name__ == "__main__":
    try:
        call = json.load(sys.stdin)
        why = reason(call.get("tool_name", "Bash"), call["tool_input"])
    except Exception as e:
        print(f"Storage Guard for iPhone could not check this command: {e}", file=sys.stderr)
        sys.exit(2)  # 2 blocks; any other error code would let it through
    if why:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": f"Storage Guard for iPhone blocked this: it {why}. Don't look for another way. "
                                        "Tell the user; if they want it, they can run it themselves in their own terminal."}}))
