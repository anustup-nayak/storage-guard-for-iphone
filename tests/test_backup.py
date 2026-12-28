"""Claims: the backup never changes the originals, never replaces a file, and never calls a bad copy good."""
import json, os, random, shutil, signal, subprocess, sys, time, unittest

from helpers import SCRIPTS, Case


def picture(folder):
    return {str(f.relative_to(folder)): f.read_bytes() for f in sorted(folder.rglob("*")) if f.is_file() and not f.is_symlink()}


class Backup(Case):
    def setUp(self):
        super().setUp()
        self.src, self.dst = self.home / "src", self.home / "dst"
        self.src.mkdir()

    def fill(self, n=12, seed=1):
        rng = random.Random(seed)
        for i in range(n):
            f = self.src / rng.choice(["", "2024", "2024/जन्मदिन", "a b"]) / f"IMG_{i}{rng.choice(['.HEIC', '.mov', '.JPG', '.png'])}"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(bytes(rng.getrandbits(8) for _ in range(rng.randint(0, 3000))))

    def copy(self, *more):
        return self.run_script("media_backup.py", "copy", self.src, "--to", self.dst, "--go", *more)

    def verify(self, *more):
        return self.run_script("media_backup.py", "verify", self.dst, *more)

    def test_round_trip_leaves_originals_alone(self):
        self.fill()
        before = picture(self.src)
        self.assertEqual(self.copy()[0], 0)
        self.assertEqual(picture(self.src), before)
        copied = picture(self.dst)
        copied.pop("backup-record.json")
        self.assertEqual(copied, before)
        self.assertEqual(self.verify("--source", self.src)[0], 0)
        self.assertEqual(self.copy()[0], 0, "a second run should be harmless")

    def test_preview_writes_nothing(self):
        self.fill()
        code, out = self.run_script("media_backup.py", "copy", self.src, "--to", self.dst)
        self.assertEqual(code, 0)
        self.assertIn("Nothing copied", out)
        self.assertFalse(self.dst.exists())

    def test_every_single_flipped_byte_is_caught(self):
        self.fill()
        self.copy()
        files = [f for f in self.dst.rglob("*") if f.is_file() and f.stat().st_size and f.name != "backup-record.json"]
        self.assertGreater(len(files), 5)
        rng = random.Random(2)
        for f in files:
            good = f.read_bytes()
            i = rng.randrange(len(good))
            f.write_bytes(good[:i] + bytes([good[i] ^ 1]) + good[i + 1:])
            self.clean_refusal(self.verify(), "has changed")
            f.write_bytes(good)
        self.assertEqual(self.verify()[0], 0)

    def test_missing_file_and_missing_record(self):
        self.fill()
        self.copy()
        victim = next(f for f in self.dst.rglob("IMG_*"))
        victim.rename(self.home / "elsewhere")
        self.clean_refusal(self.verify(), "missing")
        (self.dst / "backup-record.json").rename(self.home / "rec")
        self.clean_refusal(self.verify(), "nothing there has been checked")

    def test_damaged_record_is_not_a_pass(self):
        self.fill()
        self.copy()
        for bad in ("", "{", "[]", "null", '{"a.mov": 1}'):
            (self.dst / "backup-record.json").write_text(bad)
            self.clean_refusal(self.verify())

    def test_never_replaces_a_different_file(self):
        (self.src / "a.mov").write_bytes(b"new")
        self.dst.mkdir()
        mine = {"a.mov": b"old", "a.mov.part": b"my own file", "a.part": b"x"}
        for n, data in mine.items():
            (self.dst / n).write_bytes(data)
        self.clean_refusal(self.copy(), "NOT backed up")
        self.assertEqual({n: (self.dst / n).read_bytes() for n in mine}, mine)
        (self.src / "b.mov").write_bytes(b"b")
        (self.dst / "b.mov.part").write_bytes(b"my own file")
        self.copy()
        self.assertEqual((self.dst / "b.mov.part").read_bytes(), b"my own file")

    def test_the_original_is_not_accepted_as_its_own_backup(self):
        (self.src / "x").mkdir()
        (self.src / "x/a.mov").write_bytes(b"data")
        self.dst.mkdir()
        (self.dst / "x").symlink_to(self.src / "x")
        self.clean_refusal(self.copy(), "NOT backed up")
        (self.src / "b.mov").write_bytes(b"data")
        os.link(self.src / "b.mov", self.dst / "b.mov")
        out = self.copy()[1]
        self.assertIn("b.mov:", out)
        (self.src / "c.mov").write_bytes(b"data")
        (self.dst / "c.mov").symlink_to(self.src / "c.mov")
        self.assertIn("c.mov:", self.copy()[1])

    def test_links_in_the_backup_cannot_lead_elsewhere(self):
        (self.src / "x").mkdir()
        (self.src / "x/a.mov").write_bytes(b"data")
        elsewhere = self.home / "elsewhere"
        elsewhere.mkdir()
        self.dst.mkdir()
        (self.dst / "x").symlink_to(elsewhere)
        self.clean_refusal(self.copy(), "leads somewhere else")
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_folders_must_be_separate(self):
        self.fill(2)
        for to in (self.src, self.src / "in", self.home):
            self.clean_refusal(self.run_script("media_backup.py", "copy", self.src, "--to", to, "--go"), "must be separate")
        link = self.home / "link"
        link.symlink_to(self.src)
        self.clean_refusal(self.run_script("media_backup.py", "copy", self.src, "--to", link, "--go"), "must be separate")

    def test_unreadable_and_ignored_files_are_named(self):
        self.fill(3)
        bad = self.src / "locked.mov"
        bad.write_bytes(b"x")
        (self.src / "notes.pdf").write_bytes(b"x")
        bad.chmod(0)
        if os.access(bad, os.R_OK):
            self.skipTest("running as an administrator")
        code, out = self.copy()
        bad.chmod(0o600)
        self.assertNotEqual(code, 0)
        self.assertIn("locked.mov", out)
        self.assertIn("NOT included: 1", out)

    def test_killed_half_way_then_run_again(self):
        for i in range(60):
            (self.src / f"{i}.mov").write_bytes(os.urandom(200_000))
        before = picture(self.src)
        for wait in (0.1, 0.16, 0.25):
            p = subprocess.Popen([sys.executable, SCRIPTS / "media_backup.py", "copy", self.src, "--to", self.dst, "--go"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=self.env)
            time.sleep(wait)
            p.send_signal(signal.SIGKILL)
            p.wait()
        self.assertEqual(self.copy()[0], 0)
        self.assertEqual(self.verify("--source", self.src)[0], 0)
        self.assertEqual(picture(self.src), before)
        self.assertEqual(len(json.loads((self.dst / "backup-record.json").read_text())), 60)


if __name__ == "__main__":
    unittest.main()
