#!/usr/bin/env python3
"""Keep a history of iPhone storage readings and warn before it fills up.

add  --used 101.96 --total 128 [--item "System Data=23.3" ...] [--date YYYY-MM-DD] [--note cleanup]
report
Use --note cleanup (or update) when space was freed on purpose: the forecast restarts there.
"""
import argparse, datetime as dt, json, math, pathlib, sys

from guard_profile import HOME

FILE = HOME / "history.jsonl"


def rows(path):
    if not path.exists():
        return []
    out = []
    for n, l in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if l.strip():
            try:
                r = json.loads(l)
                dt.date.fromisoformat(r["date"]), r["total"] - r["used"]
            except (ValueError, KeyError, TypeError):
                sys.exit(f"Line {n} of {path} is damaged. Ask the user before changing it.")
            out.append(r)
    return sorted(out, key=lambda r: r["date"])


def daily_growth(rs):
    """GB per day since the last deliberate change. None until there is a week of readings."""
    start = max((i for i, r in enumerate(rs) if r.get("note")), default=0)
    pts = [(dt.date.fromisoformat(r["date"]).toordinal(), r["used"]) for r in rs[start:]]
    if len(pts) < 2 or pts[-1][0] - pts[0][0] < 7:
        return None
    mx, my = (sum(c) / len(pts) for c in zip(*pts))
    return sum((x - mx) * (y - my) for x, y in pts) / sum((x - mx) ** 2 for x, _ in pts)


def report(rs):
    if not rs:
        return "No readings yet."
    source = rs[-1].get("source", "settings")  # the two count free space differently
    rs = [r for r in rs if r.get("source", "settings") == source]
    now, free = rs[-1], rs[-1]["total"] - rs[-1]["used"]
    k = min(1, now["total"] / 128)  # smaller phones get lower limits
    urgent, act, watch = 8 * k, 15 * k, 25 * k
    g = daily_growth(rs)
    days = (free - urgent) / g if g and g > 0.01 else None
    out = [f"{now['date']}: {free:.1f} GB free of {now['total']:g}"]
    if g is None:
        out.append("Forecast: needs readings at least a week apart")
    elif days is None:
        out.append("Forecast: not growing")
    else:
        out.append(f"Forecast: growing {g * 30:.1f} GB a month, about {max(0, days):.0f} days until {urgent:.0f} GB free")
    grew = []
    for name, size in now.get("items", {}).items():
        old = next((r["items"][name] for r in reversed(rs[:-1]) if name in r.get("items", {})), None)
        if old is not None and size - old >= 2:
            grew.append(f"{name} +{size - old:.1f} GB")
    if grew:
        out.append("Grew since last reading: " + ", ".join(grew))
    level = ("URGENT" if free < urgent else "ACT" if free < act or (days is not None and days < 30)
             else "WATCH" if free < watch or grew or (days is not None and days < 60) else "FINE")
    return "\n".join([f"Level: {level}"] + out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--file", type=pathlib.Path, default=FILE)
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("add")
    a.add_argument("--used", type=float, required=True)
    a.add_argument("--total", type=float, required=True, help="phone capacity in GB")
    a.add_argument("--item", action="append", default=[])
    a.add_argument("--date", type=dt.date.fromisoformat, default=dt.date.today())
    a.add_argument("--note", default="")
    a.add_argument("--source", choices=("settings", "usb"), default="settings")
    s.add_parser("report")
    v = p.parse_args()
    if v.cmd == "add":
        if v.file.suffix != ".jsonl":
            p.error("--file must end in .jsonl")
        if not 0 < v.used <= v.total < math.inf:
            p.error("--used must be between 0 and --total, in GB")
        try:
            items = {k.strip(): float(x) for k, x in (i.rsplit("=", 1) for i in v.item)}
        except ValueError:
            p.error('--item looks like "System Data=23.3"')
        if not all(0 <= x < math.inf for x in items.values()):
            p.error("--item sizes must be ordinary numbers in GB")
        v.file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with v.file.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"date": str(v.date), "used": v.used, "total": v.total, "items": items, "note": v.note, "source": v.source}) + "\n")
    print(report(rows(v.file)))
