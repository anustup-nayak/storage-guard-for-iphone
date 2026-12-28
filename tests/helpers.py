"""Shared pieces. Nothing here contacts a phone, the internet or the real Photos app."""
import json, os, pathlib, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/storage-guard-for-iphone/scripts"
HOOK = ROOT / "hooks/phone_guard.py"
# A pretend Photos app: 500 items, "Asha" is found by search, "id3" sits in an album named after her.
FAKE_PHOTOS = """#!{py}
import sys, json, re, os
a = sys.argv
code = sys.stdin.read() if a[1] == "-" else a[2] if a[1] == "-e" else a[4]
open(os.path.join(os.environ["HOME"], "photos-asked.txt"), "a").write(code + "\\n")
mode = os.environ.get("FAKE_PHOTOS", "")
if mode == "down": sys.exit("Photos is not running")
if a[1] == "-e":  # an export
    if mode == "noexport" or a[3] == "bad": sys.exit("could not download from iCloud" if a[3] == "bad" else 0)
    for ext in (".MOV", ".HEIC"): open(os.path.join(a[4], "IMG" + ext), "wb").write(b"" if mode == "empty" else (a[3] + ext).encode() * 100)
elif a[1] == "-":
    got = re.findall(r'media item id "([^"]+)"', code)
    print("\\n".join(got[:-1] if mode == "short" else got))
elif "P.search" in code: print(json.dumps(["id1", "id2"] if a[5] == "Asha" else []))
elif "albums.id()" in code: print(json.dumps(["id3"]))
elif "m.filename()" in code: print(json.dumps([dict(id=f"id{{i}}", name=f"{{i}}.MOV", w=1, h=2, size=i, date=None) for i in range(500)]))
else: print(json.dumps([f"id{{i}}" for i in range(500)]))
"""


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = pathlib.Path(tmp.name).resolve()
        self.bin = self.home / "bin"
        self.bin.mkdir()
        self.tool("osascript", FAKE_PHOTOS.format(py=sys.executable))
        self.env = {**os.environ, "HOME": str(self.home), "PATH": f"{self.bin}:/usr/bin:/bin",
                    "PYTHONDONTWRITEBYTECODE": "1"}
        self.profile = self.home / ".storage-guard-for-iphone/profile.json"

    def tool(self, name, text):
        (self.bin / name).write_text(text)
        (self.bin / name).chmod(0o755)

    def run_script(self, name, *args, **env):
        """Runs a script while recording what it does to files, programs and the network."""
        self.log = self.home / "audit.jsonl"
        r = subprocess.run([sys.executable, ROOT / "tests/audited.py", self.log, SCRIPTS / name, *map(str, args)],
                           capture_output=True, text=True, env={**self.env, **env}, stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout + r.stderr

    def events(self, *kinds):
        rows = [json.loads(l) for l in self.log.read_text().splitlines()] if self.log.exists() else []
        return [r for r in rows if r[0] in kinds]

    def protect(self, *names):
        for n in names:
            code, out = self.run_script("guard_profile.py", "add", "--person", n)
            self.assertEqual(code, 0, out)

    def album(self, ids, hold=False, **env):
        f = self.home / "ids.json"
        f.write_text(ids if isinstance(ids, str) else json.dumps(ids))
        return self.run_script("photos_tool.py", "album", f, "To Delete", *([] if hold else ["--no-hold"]), **env)

    def clean_refusal(self, result, *words):
        code, out = result
        self.assertNotEqual(code, 0, out)
        self.assertNotIn("Traceback", out)
        for w in words:
            self.assertIn(w, out)


def hook(tool, raw=None, **args):
    return subprocess.run([sys.executable, HOOK], capture_output=True, text=True,
                          input=raw if raw is not None else json.dumps({"tool_name": tool, "tool_input": args}))
