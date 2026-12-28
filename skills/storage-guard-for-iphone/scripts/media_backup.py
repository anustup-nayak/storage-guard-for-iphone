#!/usr/bin/env python3
"""List, copy and check photos and videos in a folder. It never deletes or overwrites anything.

scan   SOURCE                 totals by type and year, and the largest items
copy   SOURCE --to BACKUP     preview; add --go to copy and check every file
verify BACKUP [--source DIR]  read every backup file again and compare it with the record

SOURCE is a folder: photos exported from Photos or Image Capture, or a phone's DCIM folder.
A Live Photo (picture + short clip) is kept together and counts as a photo.
"""
import argparse, datetime as dt, hashlib, json, os, pathlib, shutil, sys, tempfile
from collections import defaultdict

VIDEO = {".mov", ".mp4", ".m4v", ".avi", ".3gp", ".mts", ".m2ts", ".webm", ".mkv", ".hevc"}
PHOTO = {".heic", ".heif", ".jpg", ".jpeg", ".png", ".gif", ".dng", ".tif", ".tiff", ".webp", ".avif", ".bmp",
         ".cr2", ".cr3", ".nef", ".arw", ".raf", ".rw2", ".orf"}
RECORD = "backup-record.json"
GB = 1e9


def groups(src):
    """Files that share a folder and name (picture, clip, edits) form one item."""
    found = defaultdict(list)
    for folder, _, names in os.walk(src, onerror=lambda e: sys.exit(f"Can't read {e.filename}")):
        for n in names:
            f = pathlib.Path(folder, n)
            if f.suffix.lower() in VIDEO | PHOTO | {".aae"} and not n.startswith("._") and not f.is_symlink():
                found[(folder, f.stem.lower())].append(f)
    out = []
    for files in found.values():
        kinds = {f.suffix.lower() for f in files}
        if not kinds & (VIDEO | PHOTO):
            continue
        stats = [f.stat() for f in files]
        out.append({"files": sorted(files), "kind": "photo" if kinds & PHOTO else "video",
                    "size": sum(s.st_size for s in stats),
                    "date": dt.date.fromtimestamp(min(s.st_mtime for s in stats))})
    return sorted(out, key=lambda g: -g["size"])


def report_ignored(src):
    other = [f for f in src.rglob("*") if f.is_file() and f.suffix.lower() not in VIDEO | PHOTO | {".aae"}
             and not f.name.startswith(".")]
    if other:
        kinds = ", ".join(sorted({f.suffix.lower() or "no extension" for f in other}))
        print(f"NOT included: {len(other)} files of other types ({kinds}). They are not backed up.")


def chosen(v):
    cutoff = dt.date.today() - dt.timedelta(days=v.older_than)
    return [g for g in groups(v.source) if (v.only == "all" or g["kind"] + "s" == v.only)
            and g["size"] >= v.min_mb * 1e6 and (not v.older_than or g["date"] <= cutoff)]


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def load(dest):
    f = dest / RECORD
    if not f.exists():
        return {}
    try:
        rec = json.loads(f.read_text(encoding="utf-8"))
        ok = all(isinstance(r["sha256"], str) for r in rec.values())
    except (OSError, ValueError, AttributeError, TypeError, KeyError):
        ok = False
    if not ok:
        sys.exit(f"The record {f} is damaged, so nothing there counts as checked. Start a new, empty backup folder.")
    return rec


def save(dest, rec):
    tmp = dest / (RECORD + ".tmp")
    tmp.write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(dest / RECORD)


def scan(v):
    items = chosen(v)
    years = defaultdict(lambda: [0, 0])
    for g in items:
        c = years[(g["date"].year, g["kind"])]
        c[0] += 1; c[1] += g["size"]
    print(f"{len(items)} items, {sum(g['size'] for g in items) / GB:.2f} GB (dates are file dates)")
    for (y, k), (n, s) in sorted(years.items()):
        print(f"  {y} {k}s: {n}, {s / GB:.2f} GB")
    report_ignored(v.source)
    print(f"Largest {min(v.top, len(items))}:")
    for g in items[:v.top]:
        print(f"  {g['size'] / 1e6:9.1f} MB  {g['date']}  {g['files'][0].relative_to(v.source)}")


def copy(v):
    src, dest = v.source, v.to.expanduser().resolve()
    if dest == src or src in dest.parents or dest in src.parents:
        sys.exit("The backup folder and the source folder must be separate.")
    files = [f for g in chosen(v) for f in g["files"]]
    size = sum(f.stat().st_size for f in files)
    report_ignored(src)
    if not v.go:
        print(f"Preview: {len(files)} files, {size / GB:.2f} GB, to {dest}. Nothing copied. Add --go after the user agrees.")
        return
    dest.mkdir(parents=True, exist_ok=True)
    todo = sum(f.stat().st_size for f in files if not (dest / f.relative_to(src)).exists())
    if shutil.disk_usage(dest).free < todo + 5 * GB:
        sys.exit(f"Not enough room: needs {todo / GB:.1f} GB plus 5 GB spare on the backup disk.")
    rec, bad = load(dest), []
    for i, f in enumerate(files):
        rel = f.relative_to(src)
        out = dest / rel
        try:
            want = sha(f)
            if dest not in out.resolve().parents:
                raise OSError("a link in the backup folder leads somewhere else")
            if not os.path.lexists(out):
                out.parent.mkdir(parents=True, exist_ok=True)
                handle, part = tempfile.mkstemp(dir=out.parent, prefix=".unfinished-", suffix=".part")  # always a new file
                os.close(handle)
                part = pathlib.Path(part)
                shutil.copy2(f, part)
                with part.open("r+b") as h:
                    os.fsync(h.fileno())  # really on the disk, not only in memory
                if sha(part) != want:
                    raise OSError("the copy doesn't match")
                part.rename(out)
            elif os.path.samefile(f, out):
                raise OSError("this is a link to the original, not a copy")
            elif sha(out) != want:
                raise OSError("a different file with this name is already in the backup")
            rec[rel.as_posix()] = {"size": out.stat().st_size, "sha256": want}
        except OSError as e:
            bad.append(f"{rel}: {e}")
        if i % 100 == 99:
            save(dest, rec)
    save(dest, rec)
    print(f"{len(files) - len(bad)} of {len(files)} files copied and checked, in {dest}")
    if bad:
        sys.exit("NOT backed up:\n  " + "\n  ".join(bad[:50]) + (f"\n  and {len(bad) - 50} more" if len(bad) > 50 else ""))


def verify(v):
    dest, rec = v.backup.expanduser().resolve(), None
    rec = load(dest)
    if not rec:
        sys.exit(f"No {RECORD} in {dest}, so nothing there has been checked.")
    bad = []
    for rel, r in rec.items():
        for label, base in (("backup", dest), ("source", v.source)):
            if base is None:
                continue
            f = base / rel
            try:
                if sha(f) != r["sha256"]:
                    bad.append(f"{rel}: {label} file has changed")
            except OSError:
                bad.append(f"{rel}: {label} file is missing or unreadable")
    print(f"{len(rec)} files in the record, {len(bad)} problems")
    if bad:
        sys.exit("\n".join("  " + b for b in bad[:50]))
    print("Every file in the record matches. This says nothing about files that were never copied.")


def folder(s):
    p = pathlib.Path(s).expanduser().resolve()
    if not p.is_dir():
        raise argparse.ArgumentTypeError(f"no such folder: {s}")
    return p


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    for name in ("scan", "copy"):
        a = s.add_parser(name)
        a.add_argument("source", type=folder)
        a.add_argument("--only", choices=("all", "photos", "videos"), default="all")
        a.add_argument("--older-than", type=int, default=0, metavar="DAYS")
        a.add_argument("--min-mb", type=float, default=0)
        if name == "scan":
            a.add_argument("--top", type=int, default=20)
        else:
            a.add_argument("--to", type=pathlib.Path, required=True)
            a.add_argument("--go", action="store_true")
    a = s.add_parser("verify")
    a.add_argument("backup", type=pathlib.Path)
    a.add_argument("--source", type=folder)
    v = p.parse_args()
    {"scan": scan, "copy": copy, "verify": verify}[v.cmd](v)
