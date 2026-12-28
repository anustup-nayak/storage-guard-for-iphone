#!/usr/bin/env python3
"""Read, list and check the macOS Photos library. Never deletes anything."""
import argparse, json, re, subprocess, sys, unicodedata

from guard_profile import load as load_profile
from holding_area import held_ids, load_ids as load

APP = 'const P=Application("com.apple.Photos");'
VIDEO = (".mov", ".mp4", ".m4v", ".avi", ".3gp")
# Albums named after someone, or anywhere inside a folder named after them. Asks level by level, in bulk, for speed.
NAMED_ALBUMS = APP + """function run(v){const n=new RegExp(v[0],'i'),has=s=>n.test((s||'').normalize('NFC')),pick=[];
const groups=(x,d)=>d?x.flat(d-1):[x];let at=P,inside=[false];
for(let d=0;inside.length;d++){
 const ids=groups(at.albums.id(),d),names=groups(at.albums.name(),d);
 inside.forEach((yes,k)=>ids[k].forEach((id,m)=>{if(yes||has(names[k][m]))pick.push(id)}));
 const sub=groups(at.folders.name(),d);
 if(sub.length!==inside.length||ids.length!==inside.length)throw new Error('Photos folders could not be read');
 inside=inside.flatMap((yes,k)=>sub[k].map(f=>yes||has(f)));at=at.folders}
return JSON.stringify([...new Set(pick.flatMap(id=>P.albums.byId(id).mediaItems.id()))])}"""
MAX_BATCH = 100  # as many as a person can really look through


def js(code, *args):
    r = subprocess.run(["osascript", "-l", "JavaScript", "-e", code, *args],
                       capture_output=True, text=True, timeout=300)
    if r.returncode:
        sys.exit("Photos did not answer: " + r.stderr.strip())
    return json.loads(r.stdout)


def save(p, data):
    try:
        with open(p, "x", encoding="utf-8") as f:  # x: never replace a file
            json.dump(data, f)
    except FileExistsError:
        sys.exit(f"{p} already exists. Choose a new file name.")


def ids_of(p):
    return [x["id"] if isinstance(x, dict) else x for x in load(p)]


def snapshot(a):
    d = js(APP + """const m=P.mediaItems,g=[m.id(),m.filename(),m.width(),m.height(),m.size(),m.date()];
JSON.stringify(g[0].map((x,i)=>({id:x,name:g[1][i],w:g[2][i],h:g[3][i],size:g[4][i],date:g[5][i]?g[5][i].toISOString():null})))""")
    save(a.out, d)
    print(len(d), "items")


def protected_ids():
    """Worked out fresh from the user's profile every time, never taken from a file someone could edit."""
    people, out = load_profile()["people"], {}
    if not people:
        print("The user said there is nobody to protect")
        return set()
    for n in people:
        out[n] = js(APP + "function run(v){return JSON.stringify(P.search({for:v[0]}).map(x=>x.id()))}", n)
        print(n, len(out[n]))
        if not out[n]:
            sys.exit(f"No matches for {n}: the safety check can't be trusted. Stop.")
    out["albums"] = js(NAMED_ALBUMS, "|".join(re.escape(unicodedata.normalize("NFC", p)) for p in people))
    print("in albums or folders named after them", len(out["albums"]))
    return set().union(*out.values())


def find(a):
    fam, rows, hits = protected_ids(), [], 0
    for x in load(a.snapshot):
        video = (x["name"] or "").lower().endswith(VIDEO)
        ratio = (x["h"] or 0) / (x["w"] or 1)
        ok = video if a.kind == "videos" else not video and (1.95 <= ratio <= 2.4 or (a.older and 1.74 <= ratio <= 1.8))
        if ok and x["id"] in fam:
            hits += 1
        elif ok:
            rows.append(x)
    rows.sort(key=lambda x: -(x["size"] or 0))
    rows = rows[:a.top] if a.top else rows
    save(a.out, rows)
    print(len(rows), "candidates,", round(sum(x["size"] or 0 for x in rows) / 1e9, 2), "GB;", hits, "protected items left out")
    if a.kind == "videos":
        print("Photos often misses people in videos. The user must watch each one before deciding.")


def album(a):
    want = ids_of(a.approved)
    if len(want) > MAX_BATCH:
        sys.exit(f"Refused: {len(want)} items. Use batches of {MAX_BATCH} or fewer, so the user can look at every one.")
    bad = set(want) & protected_ids()
    if bad:
        sys.exit(f"Refused: {len(bad)} items are linked to protected people. Leave them out and tell the user.")
    have = set(js(APP + "JSON.stringify(P.mediaItems.id())"))
    gone = [i for i in want if i not in have]
    if gone or not want:
        sys.exit(f"Refused: {len(gone)} of {len(want)} items are no longer in the library.")
    if not a.no_hold:
        loose = set(want) - held_ids()
        if loose:
            sys.exit(f"Refused: {len(loose)} items have no checked copy in the holding area. Run holding_area.py hold first. "
                     "Use --no-hold only if the user, told what that means, said they don't want copies.")
    q = lambda s: '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    script = f"""tell application id "com.apple.Photos"
if exists album {q(a.name)} then error "album already exists"
set a to make new album named {q(a.name)}
add {{{", ".join("media item id " + q(i) for i in want)}}} to a
delay 1
set text item delimiters to linefeed
return (id of media items of a) as text
end tell"""
    r = subprocess.run(["osascript", "-"], input=script, capture_output=True, text=True, timeout=300)
    if r.returncode:
        sys.exit("Photos did not make the album: " + r.stderr.strip())
    got = r.stdout.split()
    if set(got) != set(want):
        sys.exit(f"Album has {len(got)} items, expected {len(set(want))}. Do not delete.")
    print("Album matches the list:", len(got), "- now the user looks through it and presses Delete themselves")


def verify(a):
    b, n, want = set(ids_of(a.before)), set(ids_of(a.after)), set(ids_of(a.approved))
    extra = b - n - want
    print("approved still there:", len(want & n), "| other items gone:", len(extra), "| new items:", len(n - b))
    if extra:
        names = {x["id"]: x["name"] for x in load(a.before)}
        print("Ask the user about:", [names[i] for i in list(extra)[:20]])
        sys.exit(1)


p = argparse.ArgumentParser(description=__doc__)
s = p.add_subparsers(required=True)
for fn, names in ((snapshot, ["out"]), (find, ["snapshot", "out"]),
                  (album, ["approved", "name"]), (verify, ["before", "after", "approved"])):
    c = s.add_parser(fn.__name__)
    for n in names:
        c.add_argument(n)
    c.set_defaults(fn=fn)
    if fn is album:
        c.add_argument("--no-hold", action="store_true", help="the user said they don't want copies kept first")
    if fn is find:
        c.add_argument("--kind", choices=["videos", "phone-shaped"], required=True)
        c.add_argument("--older", action="store_true", help="also older 16:9 portraits")
        c.add_argument("--top", type=int)
a = p.parse_args()
a.fn(a)
