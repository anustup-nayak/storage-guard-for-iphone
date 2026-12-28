"""Claim: the scripts have no way to delete, send or upload anything."""
import ast, re, unittest

from helpers import SCRIPTS, Case

NETWORK = {"socket", "ssl", "http", "urllib", "urllib3", "requests", "ftplib", "smtplib", "asyncio", "webbrowser", "xmlrpc", "telnetlib"}
DELETERS = {"remove", "unlink", "rmtree", "rmdir", "removedirs", "truncate", "system", "popen", "eval", "exec", "execv", "execvp", "__import__"}
PROGRAMS = {"osascript", "idevice_id", "ideviceinfo", "ideviceinstaller"}


class NoHarm(Case):
    def test_source_has_no_delete_network_or_shell(self):
        found = sorted(SCRIPTS.glob("*.py"))
        self.assertGreaterEqual(len(found), 5)
        for f in found:
            for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    names = [a.name for a in node.names] + [getattr(node, "module", None) or ""]
                    self.assertFalse(NETWORK & {n.split(".")[0] for n in names}, f"{f.name}:{node.lineno}")
                if isinstance(node, ast.Call):
                    name = getattr(node.func, "attr", getattr(node.func, "id", ""))
                    self.assertNotIn(name, DELETERS, f"{f.name}:{node.lineno}")
                    self.assertFalse([k for k in node.keywords if k.arg == "shell"], f"{f.name}:{node.lineno}")

    def test_picture_readers_only_read(self):
        for f in SCRIPTS.glob("*.js"):
            self.assertIsNone(re.search(r"NSURLSession|NSURLRequest|dataWithContentsOfURL|https?:|removeItem|writeTo|doShellScript|NSTask|Application\(",
                                        f.read_text(encoding="utf-8")), f.name)

    def test_photos_is_never_asked_to_delete(self):
        self.protect("Asha")
        snap, out = self.home / "snap.json", self.home / "found.json"
        for args in (["snapshot", snap], ["find", snap, out, "--kind", "videos", "--top", "50"], ["album", out, "To Check", "--no-hold"],
                     ["verify", snap, snap, out]):
            code, text = self.run_script("photos_tool.py", *args)
            self.assertEqual(code, 0, text)
        asked = (self.home / "photos-asked.txt").read_text()
        self.assertIn("make new album", asked)
        self.assertIsNone(re.search(r"\b(delete|remove|empty|export|import|share)\b|\.delete|doShellScript|do shell script", asked, re.I), asked)

    def test_running_everything_deletes_and_sends_nothing(self):
        src, dst = self.home / "src", self.home / "dst"
        src.mkdir()
        (src / "a.mov").write_bytes(b"x" * 1000)
        ids = self.home / "ids.json"
        ids.write_text('["id50"]')
        self.protect("Asha")
        for call in (["guard_profile.py", "show"], ["storage_log.py", "add", "--used", 100, "--total", 128], ["storage_log.py", "report"],
                     ["photos_tool.py", "snapshot", self.home / "s.json"], ["holding_area.py", "hold-files", src],
                     ["holding_area.py", "hold", ids], ["holding_area.py", "status"], ["media_backup.py", "scan", src],
                     ["media_backup.py", "copy", src, "--to", dst, "--go"], ["media_backup.py", "verify", dst, "--source", src]):
            code, out = self.run_script(*call)
            self.assertEqual(code, 0, out)
        self.assertEqual(self.events("os.remove", "os.rmdir", "shutil.rmtree", "os.truncate", "os.system", "os.exec",
                                     "socket.connect", "socket.getaddrinfo", "socket.bind"), [])
        started = {e[1].rsplit("/", 1)[-1] for e in self.events("subprocess.Popen", "os.posix_spawn")}
        self.assertLessEqual(started, PROGRAMS)
        wrote = [e[1] for e in self.events("write")]
        self.assertTrue(wrote, "the recorder saw no writes, so this test proves nothing")
        self.assertEqual([w for w in wrote if w.startswith(str(src))], [], "wrote inside the user's own folder")


if __name__ == "__main__":
    unittest.main()
