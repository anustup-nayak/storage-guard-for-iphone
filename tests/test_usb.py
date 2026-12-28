"""Claims: USB measuring only ever asks the phone three read-only questions, and never guesses a number."""
import json, plistlib, sys, unittest

from helpers import Case

GOOD_DISK = {"TotalDiskCapacity": 128 * 10**9, "AmountDataAvailable": 26 * 10**9}
GOOD_APPS = [{"CFBundleIdentifier": "a.b", "CFBundleDisplayName": "Chat", "StaticDiskUsage": 10**9, "DynamicDiskUsage": 3 * 10**9}]
FAKE = """#!{py}
import sys, os
open(os.path.join(os.environ["HOME"], "asked.txt"), "a").write(repr([os.path.basename(sys.argv[0])] + sys.argv[1:]) + "\\n")
sys.stderr.write({err!r}); sys.stdout.buffer.write({out!r}); sys.exit({code})
"""


class Usb(Case):
    def phone(self, ids=b"PHONE1\n", disk=GOOD_DISK, apps=GOOD_APPS, code=0):
        dump = lambda x: x if isinstance(x, bytes) else plistlib.dumps(x)
        for name, out in (("idevice_id", ids), ("ideviceinfo", dump(disk)), ("ideviceinstaller", dump(apps))):
            self.tool(name, FAKE.format(py=sys.executable, out=out, err="", code=0 if name == "idevice_id" else code))

    def test_exact_questions(self):
        self.phone()
        code, out = self.run_script("usb_measure.py", "--json")
        self.assertEqual(code, 0, out)
        m = json.loads(out)
        self.assertEqual((round(m["free_gb"]), m["apps"][0]["data_gb"]), (26, 3.0))
        asked = (self.home / "asked.txt").read_text().splitlines()
        self.assertEqual(asked[:2], ["['idevice_id', '-l']", "['ideviceinfo', '-u', 'PHONE1', '-q', 'com.apple.disk_usage', '-x']"])
        self.assertTrue(asked[2].startswith("['ideviceinstaller', '-u', 'PHONE1', 'list', '--user', '--xml'"))
        self.assertEqual(len(asked), 3)
        self.assertEqual(self.events("write", "os.remove", "os.rename"), [])

    def test_bad_answers_never_become_numbers(self):
        for disk in (b"", b"junk", [], {}, "text", {"TotalDiskCapacity": 1}, {**GOOD_DISK, "AmountDataAvailable": -1},
                     {**GOOD_DISK, "AmountDataAvailable": 10**15}, {**GOOD_DISK, "TotalDiskCapacity": "128"}, {**GOOD_DISK, "TotalDiskCapacity": True}):
            with self.subTest(disk=str(disk)[:40]):
                self.phone(disk=disk)
                self.clean_refusal(self.run_script("usb_measure.py"), "guess")
        for apps in (b"junk", {}, ["x"], [{"StaticDiskUsage": "big"}], [{"DynamicDiskUsage": -5}]):
            with self.subTest(apps=str(apps)[:40]):
                self.phone(apps=apps)
                self.clean_refusal(self.run_script("usb_measure.py"), "guess")

    def test_no_phone_many_phones_locked_phone_no_tool(self):
        self.phone(ids=b"")
        self.clean_refusal(self.run_script("usb_measure.py"), "No phone found")
        self.phone(ids=b"A\nB\n")
        self.clean_refusal(self.run_script("usb_measure.py"), "More than one")
        self.clean_refusal(self.run_script("usb_measure.py", "--udid", "C"), "not connected")
        self.phone(code=1)
        self.clean_refusal(self.run_script("usb_measure.py"), "Trust")
        (self.bin / "idevice_id").unlink()
        self.clean_refusal(self.run_script("usb_measure.py"), "not installed")

    def test_strange_app_names_print_safely(self):
        self.phone(apps=[{"CFBundleDisplayName": "व्हाट्सऐप 💬" * 9}, {}])
        self.assertEqual(self.run_script("usb_measure.py")[0], 0)


if __name__ == "__main__":
    unittest.main()
