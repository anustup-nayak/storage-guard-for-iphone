#!/usr/bin/env python3
"""The user's protected people and chats, kept in ~/.storage-guard-for-iphone/ (never in the skill).

add --person NAME ... --chat NAME ... --keep TEXT ... [--total 128]   only ever adds
add --nobody                                                          the user said there is nobody to protect
show
remove NAME      for the user, in their own terminal: it asks them to type the name
"""
import argparse, json, pathlib, sys

HOME = pathlib.Path.home() / ".storage-guard-for-iphone"
FILE = HOME / "profile.json"
LISTS = {"person": "people", "chat": "chats", "keep": "keep"}


def load():
    if not FILE.exists():
        sys.exit("No profile yet. Ask the user who must never be deleted, then run guard_profile.py add.")
    try:
        d = json.loads(FILE.read_text(encoding="utf-8"))
        ok = all(isinstance(d.get(k, []), list) and all(isinstance(x, str) and x.strip() for x in d.get(k, [])) for k in LISTS.values())
        ok = ok and (d.get("people") or d.get("nobody") is True)  # an empty list alone could be damage
    except (OSError, ValueError, AttributeError):
        ok = False
    if not ok:
        sys.exit(f"The protected list is damaged: {FILE}. Stop, and ask the user to check it. Don't replace it.")
    return {"people": [], "chats": [], "keep": [], "total_gb": None, **d}


def save(d):
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = FILE.with_suffix(".tmp")
    tmp.touch(0o600)
    tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(FILE)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("add")
    for n in LISTS:
        c.add_argument("--" + n, action="append", default=[])
    c.add_argument("--total", type=float)
    c.add_argument("--nobody", action="store_true")
    s.add_parser("show")
    s.add_parser("remove").add_argument("name")
    a = p.parse_args()
    if a.cmd == "add":
        d = load() if FILE.exists() else {"people": [], "chats": [], "keep": [], "total_gb": None}
        for flag, key in LISTS.items():
            for x in map(str.strip, getattr(a, flag)):
                if x and x.lower() not in map(str.lower, d[key]):
                    d[key].append(x)
        if a.nobody and d["people"]:
            p.error("people are already protected: " + ", ".join(d["people"]) + ". Only the user can remove them.")
        if not a.nobody and not d["people"]:
            p.error("give --person for each protected person, or --nobody if the user said so")
        d["total_gb"] = a.total or d.get("total_gb")
        d["nobody"] = not d["people"]
        save(d)
    elif a.cmd == "remove":
        d = load()
        if not sys.stdin.isatty():
            sys.exit("Only the user can remove a protection. Ask them to run this in their own terminal.")
        if input(f"Stop protecting {a.name}? Type the name again to confirm: ").strip() != a.name:
            sys.exit("Nothing changed.")
        for key in LISTS.values():
            d[key] = [x for x in d[key] if x.lower() != a.name.lower()]
        d["nobody"] = not d["people"]
        save(d)
    print(json.dumps(load(), indent=1, ensure_ascii=False))
