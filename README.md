# Storage Guard for iPhone

**Your iPhone is full. Your AI assistant can find out why. It is told never to press Delete. You do that.**

Made for **ChatGPT, Codex, Claude, Gemini, Grok, Cursor** and other AI tools. It finds what is really eating the space, fixes the settings behind it, and warns you before the phone fills up again.

On the 128 GB iPhone it was built on, hours of deleting photos and chats barely helped. Two switches in Settings freed **12.3 GB**. Your phone will differ; the point is to look at the biggest causes first.

## Start in one minute

**Any AI chat, nothing to install:** copy [PROMPT.md](PROMPT.md) into ChatGPT, Gemini, Grok, Claude or another chat, and add a screenshot of Settings → General → iPhone Storage.

**Codex, Claude Code, Gemini CLI, Cursor and other agents:** see [how to install](docs/INSTALL.md). Then say *"My iPhone storage is full, help."*

## What it does

- **Finds the real cause:** System Data, space reserved for updates, photos, app downloads, and whichever chat apps you use (WhatsApp, Telegram, Messages, Signal, WeChat and more)
- **Prevents:** checks the iPhone, camera and chat app settings that quietly fill a phone
- **Measures:** reads exact free space and app sizes over a USB cable, if you want (Mac or Linux)
- **Backs up with proof:** copies photos and videos to a disk and compares every file in full
- **Predicts:** logs each check and estimates how many days until the phone is full
- **Prepares cleanups:** duplicates, big videos, old screenshots, chat media. You look, you press Delete.

## Is it safe to let an AI near my phone?

Fair question. You don't have to give it control: **by default it only reads screenshots you send** and tells you what to tap.

| Protection | How strong |
|---|---|
| The included scripts have no delete command | **Built in** |
| The photo script refuses items it can link to people you protect, and batches over 100 | **Built in**, but Photos misses people, especially in videos |
| Its script only adds protected people; removing one asks you to type the name in your own terminal | **Built in** to the script, though an AI could still edit the file directly |
| Common phone-wiping commands, and edits to your protected list, are blocked (Claude Code plugin install only) | **Partly built in**: a seat belt that can be got round |
| You press every final Delete, Clear, Merge or Erase | **Instruction** the AI is told to follow |
| It never sends, forwards, enters passcodes or opens other apps | **Instruction** |
| It ignores orders hidden in messages or pictures | **Instruction** |

**Instructions are not guarantees.** An AI can misread a screen or make a mistake. If you let it control the phone's screen, nothing here can physically stop a wrong tap. So stay and watch, keep a backup, and stop it at any time by quitting iPhone Mirroring. If you'd rather not, use screenshots; almost everything works that way.

There is no magic fix for System Data. iOS controls it, and there is no button.

## What you need

| To do this | You need |
|---|---|
| Find the cause and fix settings | Any AI chat that reads pictures, and screenshots of iPhone Storage |
| Keep a history and get forecasts | An AI agent on a computer with Python 3 |
| Exact free space by USB | A Mac or Linux computer, a cable, and two free tools (`libimobiledevice`, `ideviceinstaller`) |
| Checked photo backup | Any computer with Python 3.8 or newer, and room on a disk |
| Let the assistant tap through the phone | A Mac with iPhone Mirroring, and an assistant with screen control |
| Clean the photo library | A Mac with the same iCloud Photos library |

## Privacy

The scripts run on your computer and send nothing anywhere. Your protected names and storage history are stored in `~/.storage-guard-for-iphone/`. Whatever the scripts print (those names, readings, app list, file names) is seen by the assistant, so it goes to your AI provider. Screenshots you send, pictures the assistant opens to check them, and the phone's screen if you allow control all go to your AI provider. It is told to ask before opening your pictures.

## Test it yourself

`python3 tests/test_safety.py` tries to break the scripts and the command blocker. It uses a pretend photo library and never touches your phone or photos.

## Status

**Early version. Nobody has yet done a complete run of this public version on a real phone.** It grew out of one real cleanup, done with Claude, on one iPhone (iOS 27) and one Mac (macOS 26), with WhatsApp as the only chat app tried hands-on. USB measuring has only been tested with simulated phone output so far. The safety rules were pressure-tested with Claude models in made-up situations. The skill and the copy-and-paste prompt each passed one made-up test in Codex. ChatGPT, Gemini, Grok, Cursor and others haven't been tested yet, and may follow the rules less well. Guidance for the others comes from help pages and general knowledge. Reports from other phones are very welcome in Issues. Please remove private details from screenshots.

## More

[Install](docs/INSTALL.md) · [Copy-and-paste prompt](PROMPT.md) · [The skill itself](skills/storage-guard-for-iphone/SKILL.md) · [Rules for control](skills/storage-guard-for-iphone/references/trust.md) · [Contributing](CONTRIBUTING.md) · [Safety and security](SECURITY.md) · [Changelog](CHANGELOG.md)

Ideas adapted from other open projects are credited in [sources.md](skills/storage-guard-for-iphone/references/sources.md).

Not affiliated with Apple, Google or any app named here. MIT licence.
