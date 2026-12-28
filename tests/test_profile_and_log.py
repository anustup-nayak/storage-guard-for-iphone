"""Claims: protection only grows, a damaged list stops everything, and the log never invents a forecast."""
import datetime as dt, json, random, sys, unittest

from helpers import SCRIPTS, Case

sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))
import storage_log  # noqa: E402


class Profile(Case):
    def people(self):
        return json.loads(self.profile.read_text())["people"]

    def test_protection_only_grows(self):
        rng, seen = random.Random(3), []
        for _ in range(25):
            name = rng.choice(["Asha", "ASHA", "Ravi", "Zoë", " Mum ", "Dad"])
            self.protect(name)
            if name.strip().lower() not in map(str.lower, seen):
                seen.append(name.strip())
            self.assertEqual(self.people(), seen)
        self.clean_refusal(self.run_script("guard_profile.py", "add", "--nobody"), "already protected")
        self.clean_refusal(self.run_script("guard_profile.py", "remove", "Asha"), "Only the user")
        self.assertEqual(self.people(), seen)

    def test_nobody_must_be_said_out_loud(self):
        self.clean_refusal(self.run_script("guard_profile.py", "add"))
        self.clean_refusal(self.run_script("guard_profile.py", "add", "--person", "  "))
        self.assertFalse(self.profile.exists())
        self.assertEqual(self.run_script("guard_profile.py", "add", "--nobody")[0], 0)
        self.assertEqual(self.album(["id1"])[0], 0)

    def test_damaged_profile_stops_everything(self):
        self.protect("Asha")
        for bad in ("", "{", "null", "[]", "{}", '{"people": []}', '{"people": null}', '{"people": "Asha"}', '{"people": [""]}', '{"people": [7]}'):
            with self.subTest(bad):
                self.profile.write_text(bad)
                self.clean_refusal(self.album(["id50"]))
                self.clean_refusal(self.run_script("guard_profile.py", "add", "--nobody"))

    def test_private_to_the_user(self):
        self.protect("Asha")
        self.assertEqual(self.profile.stat().st_mode & 0o077, 0)
        self.assertEqual(self.profile.parent.stat().st_mode & 0o077, 0)


class Log(Case):
    def test_bad_numbers_are_refused(self):
        for used, total in ((0, 128), (-1, 128), (129, 128), ("nan", 128), (50, "nan"), (50, "inf"), ("inf", "inf")):
            self.clean_refusal(self.run_script("storage_log.py", "add", f"--used={used}", f"--total={total}"))
        for item in ("X", "X=abc", "X=nan", "X=-3"):
            self.clean_refusal(self.run_script("storage_log.py", "add", "--used", 50, "--total", 128, "--item", item))
        self.assertFalse((self.home / ".storage-guard-for-iphone/history.jsonl").exists())

    def test_cannot_be_pointed_at_the_protected_list(self):
        self.protect("Asha")
        before = self.profile.read_text()
        self.clean_refusal(self.run_script("storage_log.py", "--file", self.profile, "add", "--used", 50, "--total", 128))
        self.assertEqual(self.profile.read_text(), before)

    def test_damaged_history_is_reported(self):
        self.run_script("storage_log.py", "add", "--used", 50, "--total", 128)
        with (self.home / ".storage-guard-for-iphone/history.jsonl").open("a") as f:
            f.write("{broken\n")
        self.clean_refusal(self.run_script("storage_log.py", "report"), "damaged")

    def rows(self, start, per_day, days, total=128, step=1):
        d0 = dt.date(2026, 1, 1)
        return [{"date": str(d0 + dt.timedelta(days=i)), "used": start + per_day * i, "total": total} for i in range(0, days + 1, step)]

    def test_forecast_matches_the_arithmetic(self):
        rng = random.Random(5)
        for _ in range(200):
            start, per_day = rng.uniform(40, 80), rng.uniform(0.05, 0.5)
            rs = self.rows(start, per_day, 20)
            want = (128 - rs[-1]["used"] - 8) / per_day
            self.assertIn(f"about {want:.0f} days until 8 GB free", storage_log.report(rs))

    def test_no_forecast_without_a_week_or_growth(self):
        self.assertIn("needs readings", storage_log.report(self.rows(90, 1, 6)))
        self.assertIn("not growing", storage_log.report(self.rows(90, -0.2, 20)))

    def test_less_space_is_never_a_calmer_level(self):
        order = ["FINE", "WATCH", "ACT", "URGENT"]
        for total in (64, 128, 256, 512):
            last = 0
            for used in range(1, total + 1):
                level = order.index(storage_log.report([{"date": "2026-01-01", "used": used, "total": total}]).split()[1])
                self.assertGreaterEqual(level, last)
                last = level
            self.assertEqual(last, 3)


if __name__ == "__main__":
    unittest.main()
