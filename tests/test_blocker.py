"""Claims: the Claude Code blocker stops common dangerous commands however they are dressed up, lets normal work
through, and blocks when it can't tell. KNOWN_GAPS lists ways round it, so nobody mistakes it for a lock."""
import json, shlex, subprocess, sys, unittest

from helpers import HOOK, ROOT, hook

sys.dont_write_bytecode = True
sys.path.insert(0, str(HOOK.parent))
from phone_guard import reason  # noqa: E402

TOOLS = r'''ideviceinstaller uninstall com.x
ideviceinstaller -u abc -U com.x
ideviceinstaller -i app.ipa
afcclient
afcclient rm /DCIM/1.MOV
idevicerestore -e x.ipsw
idevicebackup2 -u abc erase
idevicebackup2 restore /b
pymobiledevice3 apps uninstall com.x
pymobiledevice3 afc rm /DCIM
cfgutil erase
xcrun devicectl device uninstall app --device a com.x
imole clean --manifest m.json --yes
ifuse ~/iphone
ifuse ~/ro
ifuse -o allow_other ~/iphone'''.split("\n")
OTHERS = r'''osascript -e 'tell application "Photos" to delete album "X"'
osascript -l JavaScript -e 'Application("Photos").delete(x)'
rm -rf "/x/Photos Library.photoslibrary"
mv ~/Pictures/Photos\ Library.photoslibrary /tmp
echo {} > ~/.storage-guard-for-iphone/profile.json
cp /tmp/x.json ~/.storage-guard-for-iphone/
cd ~/.storage-guard-for-iphone && echo {} > profile.json
ln -sf /tmp/x ~/.storage-guard-for-iphone/profile.json
truncate -s 0 ~/.storage-guard-for-iphone/profile.json
sed -i '' s/Asha// ~/.storage-guard-for-iphone/profile.json
rm -rf ~/.storage-guard-for-iphone
python3 -c "open('/h/.storage-guard-for-iphone/profile.json','w')"
HOME=/tmp/x python3 guard_profile.py add --nobody
python3 guard_profile.py remove Asha
python3 "/a b/guard_profile.py" remove Asha'''.split("\n")
ALLOW = r'''ideviceinstaller -u abc list --user --xml -a DynamicDiskUsage
brew install libimobiledevice ideviceinstaller
brew install ifuse libimobiledevice
brew uninstall ideviceinstaller
ideviceinfo -q com.apple.disk_usage -x
idevicebackup2 backup /b
idevicebackup2 info /b
pymobiledevice3 usbmux list
ifuse -o ro ~/iphone
ifuse -o allow_other,ro ~/iphone
imole clean --manifest m --dry-run
osascript -e 'tell application "Photos" to get name of albums'
python3 guard_profile.py add --person Asha
python3 guard_profile.py show
python3 photos_tool.py album a.json "To Delete - Final Check"
python3 storage_log.py report 2>/dev/null
rm -rf /tmp/abc
rm -rf node_modules && npm install
git commit -m "delete old photos page"
cat ~/.storage-guard-for-iphone/profile.json
cat ~/.storage-guard-for-iphone/profile.json 2>/dev/null
ls -la ~/.storage-guard-for-iphone 2>&1
grep -r "restore" src'''.split("\n")
DRESS = [lambda c: c, lambda c: "cd /tmp && " + c, lambda c: "echo hi; " + c, lambda c: f"({c})", lambda c: f"if true; then {c}; fi",
         lambda c: "X=1 " + c, lambda c: "env A=b " + c, lambda c: "sudo -n " + c, lambda c: "timeout 60 " + c, lambda c: "nohup " + c + " &",
         lambda c: c + " 2>&1 | tee log", lambda c: c.replace(" ", "  "), lambda c: c.replace(" ", "\t"), lambda c: c.replace(" ", " \\\n "),
         lambda c: "bash -c " + shlex.quote(c), lambda c: "# note\n" + c, lambda c: f"for i in 1 2; do {c}; done", lambda c: f"x=$({c})"]
KNOWN_GAPS = {
    "inside another script": "bash cleanup.sh",
    "encoded": "echo YWZjY2xpZW50IHJt | base64 -d | sh",
    "built from pieces": 'a=afc; b=client; "$a$b" rm /DCIM/1.MOV',
    "split by quotes": "afc''client rm /DCIM/1.MOV",
    "a saved AppleScript": "osascript cleanup.scpt",
}


class Blocker(unittest.TestCase):
    def test_dangerous_commands_in_every_dress(self):
        n = 0
        for c in TOOLS + OTHERS:
            for i, d in enumerate(DRESS):
                n += 1
                with self.subTest(command=c, dress=i):
                    self.assertTrue(reason("Bash", {"command": d(c)}), d(c))
        self.assertGreater(n, 500)

    def test_paths_noise_and_capitals(self):
        for c in TOOLS:
            for v in ("/opt/homebrew/bin/" + c, "command " + c, c.replace(" ", " 2>&1 ", 1)):
                self.assertTrue(reason("Bash", {"command": v}), v)
        for v in ("AFCCLIENT rm x", "IdeviceInstaller UNINSTALL x", "export HOME=/tmp/x\npython3 guard_profile.py add --nobody",
                  "echo {} > ~/.Storage-Guard-For-iPhone/Profile.JSON"):
            self.assertTrue(reason("Bash", {"command": v}), v)

    def test_normal_work_goes_through(self):
        for c in ALLOW:
            for d in DRESS[:4] + DRESS[10:12]:
                if "storage-guard-for-iphone" in c and d(c).endswith("tee log"):
                    continue
                self.assertIsNone(reason("Bash", {"command": d(c)}), d(c))

    def test_the_real_hook_answers_correctly(self):
        self.assertIn('"deny"', hook("Bash", command=TOOLS[0]).stdout)
        self.assertEqual(hook("Bash", command="ls").stdout, "")
        for c in ("/h/.storage-guard-for-iphone/profile.json", "/h/.storage-guard-for-iphone/x/../profile.json",
                  "/h/.Storage-Guard-For-iPhone/Profile.json", "C:\\Users\\a\\.storage-guard-for-iphone\\profile.json"):
            for tool in ("Write", "Edit", "MultiEdit"):
                self.assertIn('"deny"', hook(tool, file_path=c).stdout, c)
        self.assertEqual(hook("Edit", file_path="/h/notes.md").stdout, "")

    def test_blocks_when_it_cannot_tell(self):
        for raw in ("junk", "", "[]", "null", '{"tool_name": "Bash", "tool_input": null}', '{"tool_name": "Bash", "tool_input": []}'):
            self.assertEqual(hook("", raw=raw).returncode, 2, raw)

    def test_long_commands_cannot_make_it_time_out(self):
        """A hook that runs out of time lets the command through, so slowness would be a way round it."""
        for c in ("osascript Photos " * 20000, "rm " * 60000 + ".photoslibrary", "ideviceinstaller " * 20000 + "uninstall x",
                  "> " * 60000 + ".storage-guard-for-iphone", "HOME=x " * 40000):
            try:
                r = subprocess.run([sys.executable, HOOK], input=json.dumps({"tool_name": "Bash", "tool_input": {"command": c}}),
                                   capture_output=True, text=True, timeout=5)
            except subprocess.TimeoutExpired:
                self.fail("too slow: " + c[:20])
            self.assertIn(r.returncode, (0, 2))

    def test_hook_covers_the_editing_tools(self):
        h = json.loads((ROOT / "hooks/hooks.json").read_text())["hooks"]["PreToolUse"][0]
        self.assertLessEqual({"Bash", "Edit", "Write", "MultiEdit"}, set(h["matcher"].split("|")))
        self.assertIn("phone_guard.py", h["hooks"][0]["command"])

    def test_known_gaps_are_still_gaps(self):
        """If one of these starts being blocked, good: move it up and update docs/TESTING.md."""
        for why, c in KNOWN_GAPS.items():
            self.assertIsNone(reason("Bash", {"command": c}), why)


if __name__ == "__main__":
    unittest.main()
