# Contributing

The most useful help is a report from a real phone: what filled it, what freed space, and what didn't. Especially wanted:

- USB measuring on a real iPhone
- Telegram, Signal, WeChat, LINE and Messages
- Phones without iCloud Photos, 64 GB phones, Windows and Linux users
- How well each AI follows the safety rules

**Please remove private details from everything you post:** faces, names, phone numbers, chats, file names.

For changes:

1. Run `python3 -m unittest discover -s tests`, and `python3 tests/mutation_check.py` for safety rules.
2. Don't add anything that deletes, sends or uploads. Don't weaken a safety rule.
3. If code enforces a new rule, add a test that tries to break it.
4. Say what you tested, on which phone and iOS version, and what you didn't.
5. Use plain words. Many readers aren't technical.
