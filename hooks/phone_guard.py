#!/usr/bin/env python3
"""Blocks common commands and file edits that could wipe things from an iPhone or change who is protected.

A seat belt, not a cage: it can't see taps on a mirrored screen or inside other scripts, and it can be got round.
"""
import json, re, sys

RULES = [
    (r"\bideviceinstaller\b[^\n;|&]*(\b(uninstall|install|upgrade|archive|restore|remove-archive)\b|\s-[a-zA-Z]*[Uigr]\b)", "adds or removes apps on the phone"),
    (r"\bafcclient\b", "can delete phone files with no way back"),
    (r"\bidevicebackup2?\b[^\n;|&]*\b(restore|erase|unback|changepw|encryption)\b", "can erase or overwrite the phone"),
    (r"\b(idevicerestore|ideviceactivation|ideviceprovision)\b", "can erase or change the phone"),
    (r"\bpymobiledevice3\b[^\n;|&]*\b(uninstall|install|erase|restore|rm|remove|push|shell)\b", "can erase or change the phone"),
    (r"\bcfgutil\b[^\n;|&]*\b(erase|restore|remove-app|remove-profile|install-app|install-profile|clear-passcode)\b", "can erase or change the phone"),
    (r"\bdevicectl\b[^\n;|&]*\b(uninstall|install|erase)\b", "adds or removes things on the phone"),
    (r"\bimole\s+clean\b(?![^\n;|&]*--dry-run)", "deletes photos from the phone"),
    (r"\bifuse\s(?![^\n;|&]*\bro\b)", "mounts the phone so files can be deleted; add -o ro"),
    (r"(?s)\bosascript\b.*\bPhotos\b.*\b(delete|remove)\b", "deletes in the Photos app"),
    (r"\b(rm|mv|trash|unlink|rmtree|shred)\b[^\n]*(\.photoslibrary|\.storage-guard-for-iphone)", "removes the photo library or the protected list"),
    (r"(>|\btee\b|\bsed\b[^\n]*-i|write_text|\bopen\(|\bcp\b)[^\n]*\.storage-guard-for-iphone/profile\.json", "changes who is protected"),
    (r"\.storage-guard-for-iphone/profile\.json[^\n]*(write_text|['\"]w['\"])", "changes who is protected"),
    (r"\bHOME=[^\n]*\b(guard_profile|photos_tool)\.py", "uses a different protected list"),
    (r"\bguard_profile\.py['\"]?\s+remove\b", "removes a protection"),
]


def reason(tool, args):
    if tool != "Bash":
        path = str(args.get("file_path", "")).replace("\\", "/")
        return "changes who is protected" if path.endswith(".storage-guard-for-iphone/profile.json") else None
    cmd = str(args.get("command", "")).replace("\\\n", " ")
    return next((why for rule, why in RULES if re.search(rule, cmd)), None)


if __name__ == "__main__":
    try:
        call = json.load(sys.stdin)
        why = reason(call.get("tool_name", "Bash"), call.get("tool_input", {}))
    except Exception as e:
        print(f"Storage Guard for iPhone could not check this command: {e}", file=sys.stderr)
        sys.exit(2)  # 2 blocks; any other error code would let it through
    if why:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": f"Storage Guard for iPhone blocked this: it {why}. Don't look for another way. "
                                        "Tell the user; if they want it, they can run it themselves in their own terminal."}}))
