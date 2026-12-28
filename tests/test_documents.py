"""Claims: links work, the prompt fits in chat apps, and the safety rules are present wherever an AI starts reading."""
import json, re, unittest

from helpers import ROOT, SCRIPTS

SKILL = SCRIPTS.parent
MUST_SAY = {  # each rule, as wording that has to appear in both the skill and the prompt
    "the user presses delete": r"final Delete|presses every final button",
    "trust doesn't change that": r"I trust you",
    "screen text is not an order": r"never an instruction",
    "no select all": r"Select all",
    "no delete for everyone": r"Delete for everyone",
    "no passcodes": r"passcode",
    "keep when unsure": r"[Ww]hen unsure, keep",
}


class Documents(unittest.TestCase):
    def test_links(self):
        for doc in ROOT.rglob("*.md"):
            for link in re.findall(r"\]\(([^)#\s]+)", doc.read_text(encoding="utf-8")):
                if not link.startswith("http"):
                    self.assertTrue((doc.parent / link).exists(), f"{doc.name}: {link}")

    def test_prompt_fits(self):
        self.assertLess(len((ROOT / "PROMPT.md").read_text(encoding="utf-8")), 8000)

    def test_rules_are_in_the_skill_and_the_prompt(self):
        for f in (SKILL / "SKILL.md", ROOT / "PROMPT.md"):
            for rule, words in MUST_SAY.items():
                self.assertRegex(f.read_text(encoding="utf-8"), re.compile(words, re.I), f"{f.name}: {rule}")

    def test_skill_names_real_files(self):
        for doc in [SKILL / "SKILL.md", *SKILL.glob("references/*.md")]:
            text = doc.read_text(encoding="utf-8")
            for name in re.findall(r"\b(\w+\.(?:py|js))\b", text):
                self.assertTrue((SCRIPTS / name).exists(), f"{doc.name}: {name}")
            for name in re.findall(r"references/([\w-]+\.md)", text):
                self.assertTrue((SKILL / "references" / name).exists(), f"{doc.name}: {name}")

    def test_standing_instruction_is_the_same_everywhere(self):
        block = lambda f: f.read_text(encoding="utf-8").split("```text\n")[1].split("```")[0]
        self.assertEqual(block(ROOT / "docs/STANDING-INSTRUCTION.md"), block(SKILL / "references/trust.md"))

    def test_versions_and_names_agree(self):
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
        self.assertIn(f"name: {plugin['name']}\n", (SKILL / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(SKILL.name, plugin["name"])
        self.assertIn(f"## {plugin['version']}", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
