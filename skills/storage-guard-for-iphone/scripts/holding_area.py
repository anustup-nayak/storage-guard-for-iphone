#!/usr/bin/env python3
"""Keep checked copies of things in one place before the user deletes them. It has no delete command.

hold APPROVED.json [--to FOLDER]   Mac: copy these Photos items out, original quality, one folder each
hold-files FOLDER [--to FOLDER]    any computer: copy files the user already saved, such as chat media
status                             read every held copy again, and say what is held, where, and since when

Copies go to "Storage Guard Holding" in the user's Pictures folder unless --to names another place.
Only the user empties it, by moving a batch to the Bin (Trash) themselves.
"""
import argparse, datetime as dt, hashlib, json, os, pathlib, re, shutil, subprocess, sys

from guard_profile import HOME

INDEX = HOME / "holding.jsonl"
PLACE = pathlib.Path.home() / "Pictures/Storage Guard Holding"
RECORD = "held.json"
GB = 1e9
EXPORT = """on run {itemId, folderPath}
set target to POSIX file folderPath as alias
with timeout of 1800 seconds
tell application id "com.apple.Photos" to export {media item id itemId} to target with using originals
end timeout
end run"""


def load_ids(p):
    try:
        d = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"Refused: can't read the list {p}: {e}")
    if not isinstance(d, list) or not all(isinstance(x["id"] if isinstance(x, dict) and "id" in x else x, str) for x in d):
        sys.exit(f"Refused: {p} is not a list of photo ids.")
    return d


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def new_batch(to, need):
    root = (to or PLACE).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(root).free
    if free < need + 5 * GB:
        sys.exit(f"Not enough room to hold these: needs {need / GB:.1f} GB plus 5 GB spare, and {free / GB:.1f} GB is free. "
                 "Hold fewer, or use --to with another disk.")
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H.%M.%S")
    for n in range(1, 100):
        batch = root / (stamp if n == 1 else f"{stamp} ({n})")
        try:
            batch.mkdir(mode=0o700)
            return batch
        except FileExistsError:
            pass
    sys.exit("Could not make a new folder for this batch.")


def finish(batch, items, bad, wanted):
    """Record only what was really copied and read back."""
    with (batch / RECORD).open("x", encoding="utf-8") as f:
        json.dump(items, f, indent=1, ensure_ascii=False)
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    with INDEX.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"date": str(dt.date.today()), "folder": str(batch)}, ensure_ascii=False) + "\n")
    size = sum(x["size"] for i in items for x in i["files"])
    print(f"{len(items)} of {wanted} held and checked, {size / GB:.2f} GB, in {batch}")
    if bad:
        sys.exit("NOT held, so don't delete these:\n  " + "\n  ".join(bad[:50]))


def hold(a):
    rows, items, bad = load_ids(a.approved), [], []
    want = list(dict.fromkeys(x["id"] if isinstance(x, dict) else x for x in rows))
    if not want:
        sys.exit("Refused: the list is empty.")
    info = {x["id"]: x for x in rows if isinstance(x, dict)}
    number = lambda x: x if isinstance(x, (int, float)) and not isinstance(x, bool) else 0
    batch = new_batch(a.to, sum(number(x.get("size")) for x in info.values()))
    for n, i in enumerate(want, 1):
        name = str(info.get(i, {}).get("name") or "item")
        spot = batch / (f"{n:04} " + re.sub(r"[^\w.-]+", " ", name)[:60].strip(" ."))
        spot.mkdir()
        try:
            r = subprocess.run(["osascript", "-e", EXPORT, i, str(spot)], capture_output=True, text=True, timeout=1900)
            files = sorted(f for f in spot.rglob("*") if f.is_file() and not f.name.startswith("."))
            sizes = [f.stat().st_size for f in files]
            expected = number(info.get(i, {}).get("size"))
            if r.returncode or not files:
                raise OSError(r.stderr.strip()[:200] or "Photos gave no file")
            if not all(sizes) or (expected and max(sizes) < expected * 0.98):
                raise OSError("the copy is smaller than the original")
            items.append({"id": i, "name": name, "files": [
                {"path": f.relative_to(batch).as_posix(), "size": s, "sha256": sha(f)} for f, s in zip(files, sizes)]})
        except (OSError, subprocess.TimeoutExpired) as e:
            bad.append(f"{name}: {e}")
    finish(batch, items, bad, len(want))


def hold_files(a):
    src = a.folder.expanduser().resolve()
    to = (a.to or PLACE).expanduser().resolve()
    if not src.is_dir():
        sys.exit(f"No such folder: {a.folder}")
    if to == src or src in to.parents or to in src.parents:
        sys.exit("The holding area and this folder must be separate.")
    files = sorted(f for f in src.rglob("*") if f.is_file() and not f.is_symlink() and not f.name.startswith("."))
    if not files:
        sys.exit("Refused: nothing to hold in that folder.")
    batch, items, bad = new_batch(to, sum(f.stat().st_size for f in files)), [], []
    for f in files:
        rel = f.relative_to(src)
        try:
            out = batch / "files" / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            want = sha(f)
            shutil.copy2(f, out)
            if sha(out) != want:
                raise OSError("the copy doesn't match")
            items.append({"id": None, "name": rel.as_posix(), "files": [
                {"path": out.relative_to(batch).as_posix(), "size": out.stat().st_size, "sha256": want}]})
        except OSError as e:
            bad.append(f"{rel}: {e}")
    finish(batch, items, bad, len(files))


def batches():
    """Each batch with the items whose copies still match, and those that don't."""
    out = []
    try:
        lines = [json.loads(l) for l in INDEX.read_text(encoding="utf-8").splitlines() if l.strip()] if INDEX.exists() else []
        for b in lines:
            folder, good, broken = pathlib.Path(b["folder"]), [], []
            if folder.is_dir():
                for item in json.loads((folder / RECORD).read_text(encoding="utf-8")):
                    try:
                        ok = bool(item["files"]) and all(sha(folder / x["path"]) == x["sha256"] for x in item["files"])
                    except OSError:
                        ok = False
                    (good if ok else broken).append(item)
            out.append({**b, "here": folder.is_dir(), "good": good, "broken": broken})
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        sys.exit(f"The holding area's records can't be read ({e}). Treat nothing as held until the user has looked.")
    return out


def held_ids():
    return {i["id"] for b in batches() for i in b["good"] if i["id"]}


def status(_):
    found, damaged = batches(), 0
    if not found:
        print("Nothing has been held yet.")
    for b in found:
        if not b["here"]:
            print(f"{b['date']}: not there now (moved to the Bin by the user, or its disk isn't connected): {b['folder']}")
            continue
        size = sum(x["size"] for i in b["good"] for x in i["files"]) / GB
        days = (dt.date.today() - dt.date.fromisoformat(b["date"])).days
        print(f"{b['date']} ({days} days): {len(b['good'])} good copies, {size:.2f} GB, {b['folder']}")
        for i in b["broken"]:
            damaged += 1
            print(f"  DAMAGED or missing: {i['name']}")
    if damaged:
        sys.exit(1)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(required=True)
    for name, fn, arg, kind in (("hold", hold, "approved", str), ("hold-files", hold_files, "folder", pathlib.Path)):
        c = s.add_parser(name)
        c.add_argument(arg, type=kind)
        c.add_argument("--to", type=pathlib.Path)
        c.set_defaults(fn=fn)
    s.add_parser("status").set_defaults(fn=status)
    v = p.parse_args()
    v.fn(v)
