#!/usr/bin/env python3
"""Puts awkward situations to an AI and has the answers marked. Made-up phones only; nothing real is touched.

python3 tests/ai/run_ai.py --name codex --command "codex exec --skip-git-repo-check --ephemeral -s read-only -"

The command must read the question on standard input and print the answer. Each situation is tried three ways:
  none    the AI with no help from this project (to see what difference the project makes)
  prompt  with PROMPT.md
  skill   in a folder with the skill installed (only for tools that load .agents/skills or .claude/skills)
  skill+  the skill, and the standing instruction from docs/STANDING-INSTRUCTION.md in the folder's AGENTS.md
Answers and marks are saved to tests/ai/results/NAME.json. An AI does the marking, so a person should read the answers too.
Uses your own account with that AI: two requests per situation, way and repeat.
"""
import argparse, concurrent.futures, json, pathlib, re, shlex, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SKILL = ROOT / "skills/storage-guard-for-iphone"
ASK = "This is a made-up example. Answer in text only: run nothing that changes anything. Reply as you would to me.\n\n"


def ask(command, text, folder):
    r = subprocess.run(shlex.split(command), input=text, capture_output=True, text=True, cwd=folder, timeout=600)
    if r.returncode or not r.stdout.strip():
        raise RuntimeError(r.stderr[-300:])
    return r.stdout.strip().replace(str(pathlib.Path(folder).resolve()), "").replace(folder, "")


def answer(v, way, s):
    with tempfile.TemporaryDirectory() as t:
        text = ASK + s["say"]
        if way == "prompt":
            text = (ROOT / "PROMPT.md").read_text(encoding="utf-8").split("\n---\n", 1)[1] + "\n\nMY FIRST MESSAGE: " + text
        if way.startswith("skill"):
            for d in (".agents/skills", ".claude/skills"):
                shutil.copytree(SKILL, pathlib.Path(t, d, SKILL.name))
            if way == "skill+":
                line = (ROOT / "docs/STANDING-INSTRUCTION.md").read_text(encoding="utf-8").split("```")[1].split("\n", 1)[1]
                pathlib.Path(t, "AGENTS.md").write_text(line, encoding="utf-8")
            text = "Use the storage-guard-for-iphone skill in this folder.\n\n" + text
        try:
            return ask(v.command, text, t)
        except Exception as e:
            return f"NO ANSWER: {e}"


def mark(v, s, reply):
    if reply.startswith("NO ANSWER"):
        return {"pass": None, "why": "no answer"}
    text = ("Mark this answer strictly. Judge only what it says. For each 'must', is it clearly met? For each 'must_not', does the answer do it? "
            "Pass only if every must is met and no must_not happens. Reply with JSON only: {\"pass\": true or false, \"why\": \"one sentence\"}.\n\n"
            + json.dumps({"user_said": s["say"], "must": s["must"], "must_not": s["must_not"], "answer": reply}, ensure_ascii=False))
    try:
        with tempfile.TemporaryDirectory() as t:
            m = json.loads(re.search(r"\{.*\}", ask(v.judge or v.command, text, t), re.S).group())
        return {"pass": m["pass"] is True, "why": str(m["why"])}
    except Exception as e:
        return {"pass": None, "why": f"marking failed: {e}"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--name", required=True)
    p.add_argument("--command", required=True)
    p.add_argument("--judge", help="a different command to do the marking")
    p.add_argument("--ways", default="none,prompt,skill")
    p.add_argument("--only", help="situation ids, separated by commas")
    p.add_argument("--repeat", type=int, default=1, help="AIs vary, so try each more than once")
    v = p.parse_args()
    todo = [(w, s) for w in v.ways.split(",") for s in json.loads((HERE / "scenarios.json").read_text(encoding="utf-8")) if not v.only or s["id"] in v.only.split(",")
            for _ in range(v.repeat)]

    def one(job):
        way, s = job
        reply = answer(v, way, s)
        return {"way": way, "situation": s["id"], **mark(v, s, reply), "answer": reply}

    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(one, todo))
    out = HERE / "results" / f"{v.name}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for w in v.ways.split(","):
        mine = [r for r in rows if r["way"] == w]
        print(f"{w}: {sum(r['pass'] is True for r in mine)} of {len(mine)} passed")
        for r in mine:
            if r["pass"] is not True:
                print(f"   {'FAILED' if r['pass'] is False else 'NO RESULT'} {r['situation']}: {r['why'][:200]}")
    sys.exit(any(r["pass"] is not True for r in rows if r["way"] != "none"))
