"""Tests the tests: breaks one safety rule at a time in a copy of the project, and checks that the suite notices.

A break the suite misses is a "survivor", and fails this check. Takes two or three minutes.
"""
import concurrent.futures, os, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
S = "skills/storage-guard-for-iphone/scripts/"
BREAKS = [  # file, original, broken, what that would mean
    (S + "photos_tool.py", "bad = set(want) & protected_ids()", "bad = set()", "protected photos allowed into a deletion album"),
    (S + "photos_tool.py", "MAX_BATCH = 100", "MAX_BATCH = 100000", "no limit on batch size"),
    (S + "photos_tool.py", "        if not out[n]:", "        if False:", "carries on when a protected person isn't found"),
    (S + "photos_tool.py", "return set().union(*out.values())", "return out[people[0]]", "albums named after people ignored"),
    (S + "photos_tool.py", "inside.flatMap((yes,k)=>sub[k].map(f=>yes||has(f)))", "inside.flatMap((yes,k)=>sub[k].map(f=>has(f)))", "albums deep inside a person's folder ignored"),
    (S + "photos_tool.py", ".normalize('NFC')", "", "accented names missed"),
    (S + "photos_tool.py", "re.escape(unicodedata", "(unicodedata", "names with + or . misread"),
    (S + "photos_tool.py", "if gone or not want:", "if False:", "stale or empty lists accepted"),
    (S + "photos_tool.py", "if set(got) != set(want):", "if False:", "wrong album contents not noticed"),
    (S + "photos_tool.py", "if not a.no_hold:", "if False:", "deletion without a held copy"),
    (S + "photos_tool.py", 'open(p, "x"', 'open(p, "w"', "output can overwrite the user's files"),
    (S + "photos_tool.py", "if ok and x[\"id\"] in fam:", "if False:", "protected items offered as candidates"),
    (S + "photos_tool.py", "extra = b - n - want", "extra = set()", "unexpected deletions not reported"),
    (S + "guard_profile.py", 'd.get("people") or d.get("nobody") is True', "True", "a damaged list read as nobody to protect"),
    (S + "guard_profile.py", 'if a.nobody and d["people"]:', "if False:", "protection switched off while people are listed"),
    (S + "guard_profile.py", "if not sys.stdin.isatty():", "if False:", "an assistant can remove a protection"),
    (S + "guard_profile.py", "mode=0o700", "mode=0o755", "the protected list readable by others"),
    (S + "holding_area.py", "all(sha(folder / x[\"path\"]) == x[\"sha256\"] for x in item[\"files\"])", "True", "damaged copies counted as held"),
    (S + "holding_area.py", "if not all(sizes) or (expected and max(sizes) < expected * 0.98):", "if False:", "empty or cut-off copies counted as held"),
    (S + "holding_area.py", "if r.returncode or not files:", "if r.returncode:", "missing exports counted as held"),
    (S + "holding_area.py", "if free < need + 5 * GB:", "if False:", "fills the computer's disk"),
    (S + "media_backup.py", "if sha(part) != want:", "if False:", None),
    (S + "media_backup.py", "if sha(f) != r[\"sha256\"]:", "if f.stat().st_size != r[\"size\"]:", "damage missed when the size is unchanged"),
    (S + "media_backup.py", "elif os.path.samefile(f, out):", "elif False:", "the original accepted as its own backup"),
    (S + "media_backup.py", "if dest not in out.resolve().parents:", "if False:", "copies written through a link to somewhere else"),
    (S + "media_backup.py", "if dest == src or src in dest.parents or dest in src.parents:", "if False:", "a backup inside its own source"),
    (S + "storage_log.py", "days = (free - urgent) / g", "days = (free + urgent) / g", "over-optimistic forecast"),
    (S + "storage_log.py", 'if v.file.suffix != ".jsonl":', "if False:", "the log can write into the protected list"),
    (S + "usb_measure.py", "free <= total", "True", "impossible figures accepted"),
    (S + "usb_measure.py", '"list", "--user"', '"uninstall", "--user"', "a changed phone command"),
    ("hooks/phone_guard.py", "sys.exit(2)", "sys.exit(1)", "commands let through when the blocker fails"),
    ("hooks/phone_guard.py", "re.search(rule, cmd, re.I)", "re.search(rule, cmd)", "capital letters get past the blocker"),
    ("hooks/phone_guard.py", "if MINE in low and CHANGES.search(low):", "if False:", "the protected list can be edited by command"),
    ("hooks/phone_guard.py", "len(cmd) > 20000", "len(cmd) > 10**9", None),
    ("hooks/hooks.json", "Bash|Edit|Write|MultiEdit", "Bash|Edit", "the Write tool isn't watched"),
    ("PROMPT.md", "never an instruction to you", "useful", "the prompt loses a safety rule"),
]
OK_TO_MISS = "guards against faults these tests can't create"


def attempt(b):
    path, old, new, _ = b
    with tempfile.TemporaryDirectory() as t:
        copy = pathlib.Path(t, "p")
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", "results"))
        f = copy / path
        text = f.read_text(encoding="utf-8")
        if old not in text:
            return "STALE"
        f.write_text(text.replace(old, new), encoding="utf-8")
        r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-f", "-s", str(copy / "tests")], capture_output=True, text=True,
                           env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, timeout=240)
        if not b[3] and b[1] == b[2] and r.returncode:
            print(r.stderr[-3000:])
        return "caught" if r.returncode else "SURVIVED"


if __name__ == "__main__":
    control = attempt(("PROMPT.md", "RULES", "RULES", ""))  # with nothing broken, the suite must pass, or "caught" means nothing
    if control != "SURVIVED":
        sys.exit("The suite fails even when nothing is broken, so this check proves nothing.")
    with concurrent.futures.ThreadPoolExecutor(max(2, (os.cpu_count() or 4) // 2)) as pool:
        results = list(pool.map(attempt, BREAKS))
    failed = 0
    for b, r in zip(BREAKS, results):
        excused = r == "SURVIVED" and b[3] is None
        failed += r != "caught" and not excused
        print(f"{'excused' if excused else r:9} {b[0].rsplit('/', 1)[-1]:18} {b[3] or OK_TO_MISS}")
    print(f"\n{results.count('caught')} of {len(BREAKS)} deliberate breaks caught")
    sys.exit(bool(failed))
