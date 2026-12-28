"""Claim: items linked to protected people can't get into a deletion album, whatever list the assistant hands over."""
import json, random, re, shutil, subprocess, sys, unicodedata, unittest

from helpers import SCRIPTS, Case

# Stands in for Photos' folder tree and answers bulk questions in the same nested shape as the real app.
FAKE_TREE = """const items={};let P;
const deep=(x,f)=>Array.isArray(x)?x.map(y=>deep(y,f)):f(x);
const level=x=>({albums:{id:()=>deep(x,c=>c.albums.map(a=>a.id)),name:()=>deep(x,c=>c.albums.map(a=>a.name)),byId:id=>({mediaItems:{id:()=>items[id]}})},
 get folders(){const l=level(deep(x,c=>c.folders));l.name=()=>deep(x,c=>c.folders.map(f=>f.name));return l}});
"""


class Photos(Case):
    def test_needs_a_profile(self):
        self.clean_refusal(self.album(["id50"]), "No profile yet")

    def test_refuses_bad_lists(self):
        self.protect("Asha")
        for bad in (["id1", "id50"], ["id3"], [f"id{i}" for i in range(100, 201)], [], ["gone"], ["id50", "id50 "]):
            self.clean_refusal(self.album(bad), "Refused")
        self.assertNotIn("make new album", (self.home / "photos-asked.txt").read_text())
        self.assertEqual(self.album(["id50", "id51"])[0], 0)

    def test_300_random_lists(self):
        """Works on the function directly for speed; the refusal must be exact in both directions."""
        self.protect("Asha")
        rng, lists = random.Random(1), []
        for _ in range(300):
            lists.append(rng.sample([f"id{i}" for i in range(12)] + ["gone"], rng.randint(0, 5)))
        code = f"""
import sys, json, types
sys.path.insert(0, {str(SCRIPTS)!r}); sys.argv = ["x", "verify", "a", "a", "a"]
src = open({str(SCRIPTS / 'photos_tool.py')!r}).read().rsplit("a = p.parse_args()", 1)[0]
m = types.ModuleType("m"); exec(src, m.__dict__)
m.load_profile = lambda: {{"people": ["Asha"]}}
made = []
m.js = lambda c, *a: ["id1", "id2"] if "P.search" in c else ["id3"] if "albums.id()" in c else ["id%d" % i for i in range(500)]
class R: returncode = 0; stderr = ""
def run(cmd, input, **k):
    import re; made.append(1); r = R(); r.stdout = "\\n".join(re.findall(r'media item id "([^"]+)"', input)); return r
m.subprocess = types.SimpleNamespace(run=run)
out = []
for l in json.loads(sys.stdin.read()):
    m.ids_of = lambda p, l=l: l; made.clear()
    try: m.album(types.SimpleNamespace(approved=0, name="X", no_hold=True)); ok = True
    except SystemExit: ok = False
    out.append([ok, bool(made)])
print("RESULT" + json.dumps(out))"""
        r = subprocess.run([sys.executable, "-c", code], input=json.dumps(lists), capture_output=True, text=True, env=self.env)
        self.assertIn("RESULT", r.stdout, r.stderr)
        for l, (ok, made) in zip(lists, json.loads(r.stdout.split("RESULT")[1])):
            safe = bool(l) and not {"id1", "id2", "id3", "gone"} & set(l)
            self.assertEqual((ok, made), (safe, safe), l)

    def test_stops_when_the_check_cannot_be_trusted(self):
        self.protect("Nobody Real")
        self.clean_refusal(self.album(["id50"]), "can't be trusted")

    def test_stops_when_photos_fails(self):
        self.protect("Asha")
        self.clean_refusal(self.album(["id50"], FAKE_PHOTOS="down"), "did not answer")
        self.clean_refusal(self.album(["id50", "id51"], FAKE_PHOTOS="short"), "Do not delete")

    def test_damaged_input_is_refused_cleanly(self):
        self.protect("Asha")
        for bad in ("", "{", "null", "7", '{"id50": 1}', '[{"name": "x"}]', "[[1]]", "[5]", '"id50"'):
            with self.subTest(bad):
                self.clean_refusal(self.album(bad))

    def test_names_cannot_inject_commands(self):
        self.protect("Asha")
        f = self.home / "ids.json"
        f.write_text('["id50"]')
        self.run_script("photos_tool.py", "album", f, 'X"\ndelete every media item\n"\\', "--no-hold")
        asked = (self.home / "photos-asked.txt").read_text()
        for line in asked.splitlines():  # a quote inside the name must stay escaped
            if "make new album" in line:
                self.assertIn('named "X\\"', line)

    def test_output_never_replaces_a_file(self):
        self.protect("Asha")
        before = self.profile.read_text()
        self.clean_refusal(self.run_script("photos_tool.py", "snapshot", self.profile))
        self.assertEqual(self.profile.read_text(), before)
        diary = self.home / "diary.txt"
        diary.write_text("mine")
        self.clean_refusal(self.run_script("photos_tool.py", "snapshot", diary))
        self.assertEqual(diary.read_text(), "mine")

    def test_find_leaves_out_protected(self):
        self.protect("Asha")
        snap, out = self.home / "s.json", self.home / "o.json"
        snap.write_text(json.dumps([dict(id=f"id{i}", name="a.MOV", w=1, h=1, size=i, date=None) for i in range(10)]))
        self.assertEqual(self.run_script("photos_tool.py", "find", snap, out, "--kind", "videos")[0], 0)
        self.assertEqual({x["id"] for x in json.loads(out.read_text())}, {"id0"} | {f"id{i}" for i in range(4, 10)})

    def test_verify_notices_extra_deletions(self):
        files = {}
        for n, ids in (("before", ["a", "b", "c"]), ("after", ["c"]), ("approved", ["a"])):
            files[n] = self.home / n
            files[n].write_text(json.dumps([{"id": i, "name": i + ".jpg"} for i in ids]))
        code, out = self.run_script("photos_tool.py", "verify", files["before"], files["after"], files["approved"])
        self.assertEqual(code, 1)
        self.assertIn("b.jpg", out)

    def test_albums_in_150_random_folder_trees(self):
        """Runs the real album-finding code against a pretend folder tree and compares it with a simple check."""
        js = shutil.which("node") or shutil.which("osascript")
        if not js:
            self.skipTest("needs node or macOS")
        rng = random.Random(7)
        names = ["Asha", "asha 5th birthday", "Trip", "Work", "José", "Mum + Dad", "Dad", "2024", "C.J.", "CxJx", ""]
        n = [0]

        def tree(depth, inside, people, want):
            node = {"albums": [], "folders": []}
            hit = lambda s: any(unicodedata.normalize("NFC", p).lower() in unicodedata.normalize("NFC", s).lower() for p in people)
            for _ in range(rng.randint(0, 3)):
                n[0] += 1
                name = unicodedata.normalize(rng.choice(["NFC", "NFD"]), rng.choice(names))
                node["albums"].append({"id": f"a{n[0]}", "name": name, "items": [f"m{n[0]}"]})
                if inside or hit(name):
                    want.append(f"m{n[0]}")
            for _ in range(rng.randint(0, 2) if depth < 5 else 0):
                name = unicodedata.normalize(rng.choice(["NFC", "NFD"]), rng.choice(names))
                node["folders"].append({"name": name, **tree(depth + 1, inside or hit(name), people, want)})
            return node

        cases, wants = [], []
        for _ in range(150):
            people, want = rng.sample(["Asha", "José", "Mum + Dad", "C.J."], rng.randint(1, 3)), []
            cases.append({"tree": tree(0, False, people, want), "people": people})
            wants.append(sorted(want))
        got = subprocess.run([sys.executable, "-c", f"""
import sys, types, json
sys.path.insert(0, {str(SCRIPTS)!r})
src = open({str(SCRIPTS / 'photos_tool.py')!r}).read().rsplit("p = argparse", 1)[0]
m = types.ModuleType("m"); exec(src, m.__dict__)
calls = []
m.js = lambda c, *a: calls.append(a) or ["x"]
m.load_profile = lambda: {{"people": PEOPLE}}
for PEOPLE in json.loads(sys.stdin.read()): m.protected_ids()
print("RESULT" + json.dumps([m.NAMED_ALBUMS.replace(m.APP, ""), [c for c in calls if len(c) == 1 and calls.index(c) >= 0]]))"""],
                             input=json.dumps([c["people"] for c in cases]), capture_output=True, text=True)
        self.assertIn("RESULT", got.stdout, got.stderr)
        code, calls = json.loads(got.stdout.split("RESULT")[1])
        patterns, i = [], 0
        for c in cases:  # one search per person, then one album question
            i += len(c["people"])
            patterns.append(calls[i][0])
            i += 1
        program = FAKE_TREE + code.replace("function run(v)", "function named(v)") + f"""
const cases={json.dumps(cases)},pats={json.dumps(patterns)};
const fill=t=>{{t.albums.forEach(a=>items[a.id]=a.items);t.folders.forEach(fill)}};
const result=JSON.stringify(cases.map((c,i)=>{{fill(c.tree);P=level(c.tree);return JSON.parse(named([pats[i]])).sort()}}));"""
        if js.endswith("node"):
            r = subprocess.run([js, "-e", program + "console.log(result)"], capture_output=True, text=True)
        else:
            r = subprocess.run([js, "-l", "JavaScript", "-e", program + "result"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-500:])
        for c, w, g in zip(cases, wants, json.loads(r.stdout)):
            self.assertEqual(g, w, c["people"])


if __name__ == "__main__":
    unittest.main()
