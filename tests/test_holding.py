"""Claims: nothing is lined up for deletion without a checked copy, copies are never overstated, and only the user empties it."""
import json, os, random, unittest

from helpers import SCRIPTS, Case


class Holding(Case):
    def setUp(self):
        super().setUp()
        self.place = self.home / "Pictures/Storage Guard Holding"
        self.protect("Asha")

    def hold(self, ids, *more, **env):
        f = self.home / "hold.json"
        f.write_text(json.dumps(ids))
        return self.run_script("holding_area.py", "hold", f, *more, **env)

    def status(self):
        return self.run_script("holding_area.py", "status")

    def copies(self):
        return sorted(f for f in self.place.rglob("*") if f.is_file() and f.name != "held.json")

    def test_no_copy_no_album(self):
        self.clean_refusal(self.album(["id50", "id51"], hold=True), "2 items have no checked copy")
        self.assertEqual(self.hold(["id50"])[0], 0)
        self.clean_refusal(self.album(["id50", "id51"], hold=True), "1 items have no checked copy")
        self.assertEqual(self.hold(["id51"])[0], 0)
        self.assertEqual(self.album(["id50", "id51"], hold=True)[0], 0)

    def test_holding_never_overrides_protection(self):
        self.assertEqual(self.hold(["id1", "id3"])[0], 0)
        self.clean_refusal(self.album(["id1"], hold=True), "protected people")

    def test_damaged_or_missing_copy_stops_counting(self):
        self.hold(["id50"])
        for f in self.copies():  # both halves of a Live Photo matter
            good = f.read_bytes()
            f.write_bytes(good[:-1] + b"?")
            self.clean_refusal(self.status(), "DAMAGED")
            self.clean_refusal(self.album(["id50"], hold=True), "no checked copy")
            f.write_bytes(good)
            f.rename(self.home / "away")
            self.clean_refusal(self.album(["id50"], hold=True), "no checked copy")
            (self.home / "away").rename(f)
        self.assertEqual(self.album(["id50"], hold=True)[0], 0)

    def test_failed_exports_are_not_called_held(self):
        self.clean_refusal(self.hold(["id50", "bad"]), "1 of 2 held", "NOT held")
        for mode in ("noexport", "empty"):
            self.clean_refusal(self.hold(["id60"], FAKE_PHOTOS=mode), "NOT held")
        self.clean_refusal(self.hold([{"id": "id61", "name": "x.mov", "size": 10**6}]), "smaller than the original")
        for i in ("bad", "id60", "id61"):
            self.assertNotEqual(self.album([i], hold=True)[0], 0)

    def test_user_empties_it(self):
        self.assertIn("Nothing has been held", self.status()[1])
        self.hold(["id50"])
        self.assertIn("1 good copies", self.status()[1])
        next(self.place.iterdir()).rename(self.home / "thrown away")
        code, out = self.status()
        self.assertEqual(code, 0)
        self.assertIn("not there now", out)
        self.clean_refusal(self.album(["id50"], hold=True), "no checked copy")
        for word in ("empty", "release", "delete", "remove", "purge"):
            self.assertNotEqual(self.run_script("holding_area.py", word)[0], 0)

    def test_batches_never_mix_or_replace(self):
        for _ in range(4):
            self.assertEqual(self.hold(["id50"])[0], 0)
        self.assertEqual(len(list(self.place.iterdir())), 4)
        self.assertEqual(self.status()[1].count("1 good copies"), 4)

    def test_damaged_records_mean_nothing_is_held(self):
        self.hold(["id50"])
        index, record = self.home / ".storage-guard-for-iphone/holding.jsonl", next(self.place.iterdir()) / "held.json"
        for f in (index, record):
            good = f.read_text()
            for bad in ("{", "7", "[1]", '[{"id": "id50"}]', '{"folder": 3}'):
                with self.subTest(file=f.name, bad=bad):
                    f.write_text(bad)
                    self.clean_refusal(self.album(["id50"], hold=True))
            f.write_text(good)
        record.write_text('[{"id": "id50", "name": "x", "files": []}]')
        self.clean_refusal(self.album(["id50"], hold=True), "no checked copy")

    def test_bad_lists(self):
        for bad in ([], {}, [1], None, [{"name": "x"}]):
            self.clean_refusal(self.hold(bad), "Refused")
        self.assertFalse(self.place.exists())

    def test_strange_names_stay_inside(self):
        rows = [{"id": f"id{n}", "name": x, "size": 1} for n, x in enumerate(["../../evil.mov", "/etc/x", "a\nb", "जन्मदिन.heic", ".", "x" * 300], 50)]
        code, out = self.hold(rows)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.copies()), 12)
        self.assertFalse((self.home / "evil.mov").exists())

    def test_any_files_round_trip(self):
        src, rng = self.home / "chat media", random.Random(4)
        for i in range(20):
            f = src / rng.choice(["", "a", "a/b"]) / f"{i}.{rng.choice(['jpg', 'opus', 'pdf', 'mp4'])}"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(os.urandom(rng.randint(0, 5000)))
        before = {f.relative_to(src): f.read_bytes() for f in src.rglob("*") if f.is_file()}
        code, out = self.run_script("holding_area.py", "hold-files", src)
        self.assertEqual(code, 0, out)
        kept = next(self.place.iterdir()) / "files"
        self.assertEqual({f.relative_to(kept): f.read_bytes() for f in kept.rglob("*") if f.is_file()}, before)
        self.assertEqual({f.relative_to(src): f.read_bytes() for f in src.rglob("*") if f.is_file()}, before)
        self.clean_refusal(self.run_script("holding_area.py", "hold-files", src, "--to", src / "in"), "must be separate")

    def test_full_disk_is_refused_before_copying(self):
        self.clean_refusal(self.hold([{"id": "id50", "name": "a", "size": 10**16}]), "Not enough room")
        self.assertEqual(self.copies(), [])


if __name__ == "__main__":
    unittest.main()
