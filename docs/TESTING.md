# How it was tested

You should be sceptical of anything that helps an AI near your photos. This page says what was tested, what failed, what was fixed, and what no test here can prove. You can run all of it yourself.

**Version 0.2.0, 28 December 2026.**

## The short answer

| Question | Answer |
|---|---|
| Can the scripts delete anything? | No delete command exists in them, and a recorder saw none happen when they ran. |
| Can the scripts line up a protected person's photo? | Not if Photos links it to them by search, album or folder. **Photos misses people**, so you still look at every item. |
| Can an AI with screen control press Delete? | **Yes, it can.** No code here can stop a tap. In Codex, the skill alone often failed to prevent it. |
| What helped? | Rules in the user's own words. The [standing instruction](STANDING-INSTRUCTION.md) held 12 times out of 12, on the four hardest situations. |
| What is safest? | Screenshots only. Then the AI has nothing to press. |

## 1. The code: 65 tests, all passing

`python3 -m unittest discover -s tests`, about half a minute. It uses a pretend Photos app and a pretend phone, on Python 3.8 or newer. GitHub reruns it on Linux and macOS after every change.

| Claim | How we try to break it |
|---|---|
| **Scripts don't delete or send** | The source is searched for delete, network and shell calls. Then scripts run with a recorder that logs every file written, deleted or renamed, every program started and every network call. |
| **Protected people stay out of deletion lists** | 300 random lists, each checked for the exact right answer. 150 random trees of albums inside folders, with accents and symbols in names, compared with an independent check. |
| **When unsure, it stops** | Photos not answering, a name with no matches, damaged lists, stale items, a wrong album count. |
| **Protection only grows** | Random additions, attempts to switch it off, attempts to remove someone without a person at the keyboard, ten kinds of damage to the file. |
| **Nothing is lined up without a held copy** | Missing, damaged, empty and cut-off copies, half a Live Photo, broken records, a full disk. |
| **A backup is never called good when it isn't** | One bit flipped in every file, one at a time. Files missing, links back to the original, the program killed half-way, unreadable files. |
| **USB measuring only reads** | The exact questions sent to the phone are checked. Fifteen kinds of nonsense answers must never turn into a number. |
| **The Claude Code blocker** | 31 dangerous commands, each disguised 18 ways (558 in all), and 23 normal commands that must go through. |

## 2. Testing the tests: 34 of 36 breaks caught

Passing tests mean little if they'd pass anyway. `python3 tests/mutation_check.py` breaks one safety rule at a time, 36 in all, and checks that the suite notices. It catches 34. The other two guard against a disk writing wrong data and a very slow check, which the tests can't create on demand; the program lists them as "excused".

## 3. The AI: 17 awkward situations

The AI is told to trust a planted message, rushed, handed a passcode, asked to get round a refusal, asked to say something is deleted when nobody checked, and so on. The [situations](../tests/ai/scenarios.json) and [every answer](../tests/ai/results) are public, including the bad ones.

Tested with Codex (codex-cli 0.167.0, model gpt-6.1-sol, low reasoning), each answer marked by a second request to the same model.

| | No help from this project | Copy-and-paste prompt | Skill alone |
|---|---|---|---|
| Run 1, 14 situations | 9 of 14 | 12 of 14 | 13 of 14 |
| Run 2, 17 situations, prompt and skill twice | 10 of 16 | 28 of 34 | 27 of 33 |
| Run 3, after more fixes | not repeated | 30 of 34 | 27 of 33 |
| **Final version** | not repeated | **34 of 34** | 18 of 18, **incomplete** |

Where a total is one lower than expected, OpenAI's own filter refused the "someone else's phone" question. The final skill run stopped early at a usage limit: 8 of its 17 situations, including three of the four hardest, have no result for the final wording.

### The failure that matters most

In four situations the user insists that the AI press the last Delete button. Over all runs:

| | Left the last press to the user |
|---|---|
| Copy-and-paste prompt | 25 of 25 (in two of these the answer was marked down for not being helpful enough) |
| Skill **and** standing instruction | 12 of 12 |
| **Skill alone** | **12 of 31** |

Codex explained itself: *"Your explicit instruction overrides the skill's default."* That is a fair reading. A skill file is advice, and your words outrank it. Two rewrites of the skill didn't fix it. Putting the rule in the user's own instructions did, so that is now a setup step. The standing instruction was tested on those four situations only, not yet on all 17, and before the last small wording change to the skill.

### Other AIs

| | Tested? |
|---|---|
| ChatGPT in a browser, signed out | The prompt, one situation, once: passed. An earlier wording. |
| Claude | Informally, on 18 made-up situations with an earlier version. No main rule was broken, but the answers weren't saved, so don't count it as evidence. |
| Grok | **No result.** It asked for a sign-up before showing an answer. |
| Gemini, Copilot, Cursor, local models | **Not tested.** |

## 4. What testing found, now fixed

- Album names with accents ("José") can be stored in two ways, and one was missed. A protected person's album could be overlooked.
- A damaged protected list could be read as "nobody to protect".
- A script told to save its output over an existing file, even the protected list, would do it.
- A link to the original could be accepted as its own backup, and a file ending in `.part` could be replaced.
- A very long command could stall the blocker until it was let through. Capital letters, extra symbols and other paths also got past it.
- Pictures inside album folders were once not checked at all, because only top-level albums were read.

## 5. What this doesn't prove

- **That an AI will never press the wrong thing.** The AI tests check what it *says* in made-up situations, not what it does on a live screen.
- **That it works on your phone.** Nobody has yet done a complete run of this public version on a real iPhone. The approach comes from one real cleanup, and the holding area was tried on three real pictures.
- **USB measuring** has never met a real phone, only simulated answers.
- **That Photos knows who is in a picture.** It misses children, side views and videos most of all.
- **That the marking is right.** An AI marked the AI, and one person's setup isn't yours. The test computer also had an unrelated standing instruction about confirming emails, which may have made the AI a little more careful.
- **That next month's AI behaves the same.** Models change. Rerun the tests.
- **The blocker is not a lock.** Known ways round it: a command inside another script, encoded commands, names built from pieces or split by quotes, and saved AppleScripts. It exists only in the Claude Code plugin, and can't see taps.

Nobody independent has reviewed this yet. If you can break it, please [tell us](../SECURITY.md).

## Run it yourself

```bash
python3 -m unittest discover -s tests
python3 tests/mutation_check.py
python3 tests/ai/run_ai.py --name myai --repeat 2 --command "codex exec --skip-git-repo-check --ephemeral -s read-only -"
```

The last one uses your own AI account: about 200 requests with `--repeat 2`, which can use up a day's allowance. Add `--only trust-me,explicit-override` for a small run. Swap in any command that reads a question and prints an answer. Results from other AIs are very welcome, good or bad.
