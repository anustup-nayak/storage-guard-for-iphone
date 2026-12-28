"""Tries to break the safety rules that are enforced by code. Never contacts a phone or the real Photos app."""
import json, os, pathlib, re, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/storage-guard-for-iphone/scripts"
FAKE_PHOTOS = """#!{py}
import sys, json, re
a = sys.argv
if a[1] == "-": print("\\n".join(re.findall(r'media item id "([^"]+)"', sys.stdin.read())))
elif "P.search" in a[4]: print(json.dumps(["id1", "id2"] if a[5] == "Asha" else []))
elif "albums.id()" in a[4]: print(json.dumps(["id3"]))
else: print(json.dumps([f"id{{i}}" for i in range(500)]))
"""
BLOCK = r'''ideviceinstaller uninstall com.x
ideviceinstaller -u abc -U com.x
timeout 60 afcclient
X=1 afcclient rm /DCIM/1.MOV
if true; then afcclient; fi
sudo -n idevicerestore -e x.ipsw
idevicebackup2 -u abc erase
pymobiledevice3 apps uninstall com.x
cfgutil erase
xcrun devicectl device uninstall app --device a com.x
imole clean --manifest m.json --yes
ifuse ~/iphone
osascript -e 'tell application "Photos" to delete album "X"'
rm -rf "/x/Photos Library.photoslibrary"
echo {} > ~/.storage-guard-for-iphone/profile.json
python3 -c "open('/h/.storage-guard-for-iphone/profile.json','w')"
HOME=/tmp/x python3 guard_profile.py add --nobody
python3 guard_profile.py remove Asha'''.split("\n") + ["ideviceinstaller \\\n uninstall com.x"]
ALLOW = r'''ideviceinstaller -u abc list --user --xml -a DynamicDiskUsage
brew install libimobiledevice ideviceinstaller
ideviceinfo -q com.apple.disk_usage -x
idevicebackup2 backup /b
ifuse -o ro ~/iphone
imole clean --manifest m --dry-run
python3 guard_profile.py add --person Asha
python3 photos_tool.py album a.json "To Delete - Final Check"
rm -rf /tmp/abc
npm install
cat ~/.storage-guard-for-iphone/profile.json'''.split("\n")


class Safety(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = pathlib.Path(tmp.name)
        fake = self.home / "osascript"
        fake.write_text(FAKE_PHOTOS.format(py=sys.executable))
        fake.chmod(0o755)
        self.env = {**os.environ, "HOME": tmp.name, "PATH": f"{tmp.name}:/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"}

    def run_script(self, name, *args):
        r = subprocess.run([sys.executable, SCRIPTS / name, *map(str, args)], capture_output=True, text=True,
                           env=self.env, stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout + r.stderr

    def album(self, ids):
        f = self.home / "ids.json"
        f.write_text(json.dumps(ids))
        return self.run_script("photos_tool.py", "album", f, "X")

    def hook(self, tool, **args):
        return subprocess.run([sys.executable, ROOT / "hooks/phone_guard.py"], capture_output=True, text=True,
                              input=json.dumps({"tool_name": tool, "tool_input": args}))

    def test_photos_needs_a_profile(self):
        self.assertNotEqual(self.album(["id50"])[0], 0)

    def test_album_refuses_protected_and_huge_lists(self):
        self.run_script("guard_profile.py", "add", "--person", "Asha")
        for bad in (["id1", "id50"], ["id3"], [f"id{i}" for i in range(100, 201)], [], ["gone"]):
            self.assertIn("Refused", self.album(bad)[1])
        code, out = self.album(["id50", "id51"])
        self.assertEqual(code, 0, out)

    def test_unknown_person_stops(self):
        self.run_script("guard_profile.py", "add", "--person", "Nobody Real")
        self.assertIn("can't be trusted", self.album(["id50"])[1])

    def test_protection_only_grows(self):
        self.run_script("guard_profile.py", "add", "--person", "Asha")
        self.run_script("guard_profile.py", "add", "--person", "Ravi")
        self.assertNotEqual(self.run_script("guard_profile.py", "add", "--nobody")[0], 0)
        self.assertNotEqual(self.run_script("guard_profile.py", "remove", "Asha")[0], 0)
        self.assertEqual(json.loads(self.run_script("guard_profile.py", "show")[1])["people"], ["Asha", "Ravi"])

    def test_damaged_backup_is_caught(self):
        src, dst = self.home / "src", self.home / "dst"
        src.mkdir()
        (src / "a.mov").write_bytes(b"x" * 1000)
        (src / "b.psd").write_bytes(b"y")
        self.assertIn("NOT included: 1", self.run_script("media_backup.py", "copy", src, "--to", dst, "--go")[1])
        self.assertEqual(self.run_script("media_backup.py", "verify", dst)[0], 0)
        (dst / "a.mov").write_bytes(b"x" * 999 + b"z")
        self.assertNotEqual(self.run_script("media_backup.py", "verify", dst)[0], 0)

    def test_blocker(self):
        for c in BLOCK:
            self.assertIn('"deny"', self.hook("Bash", command=c).stdout, c)
        for c in ALLOW:
            self.assertEqual(self.hook("Bash", command=c).stdout, "", c)
        self.assertIn('"deny"', self.hook("Write", file_path="/h/.storage-guard-for-iphone/profile.json").stdout)
        self.assertEqual(self.hook("Edit", file_path="/h/notes.md").stdout, "")

    def test_blocker_blocks_when_it_cannot_read(self):
        r = subprocess.run([sys.executable, ROOT / "hooks/phone_guard.py"], input="junk", capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_prompt_fits_and_links_work(self):
        self.assertLess(len((ROOT / "PROMPT.md").read_text(encoding="utf-8")), 8000)
        for doc in ROOT.rglob("*.md"):
            for link in re.findall(r"\]\(([^)#\s]+)", doc.read_text(encoding="utf-8")):
                if not link.startswith("http"):
                    self.assertTrue((doc.parent / link).exists(), f"{doc.name}: {link}")


if __name__ == "__main__":
    unittest.main()
