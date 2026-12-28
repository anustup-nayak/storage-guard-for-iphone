# Install

The skill is a plain folder with a `SKILL.md` file, a format many AI tools share. Pick your tool. Menus and plans change, so check your tool's own help if a step looks different.

Using it means you accept the [disclaimer](../DISCLAIMER.md). In short: your own risk, your own backups.

Skills can include code that runs on your computer. Look through [the scripts](../skills/storage-guard-for-iphone/scripts) first, or ask your AI to explain them.

**After installing in any agent, add the [standing instruction](STANDING-INSTRUCTION.md).** It takes a minute, and in our tests it was what made Codex keep the last Delete press for you.

## Any AI chat, nothing to install

Copy [PROMPT.md](../PROMPT.md) into a new chat and add a screenshot. Made for ChatGPT, Gemini, Grok, Copilot, Claude, and local models that can read pictures. For repeated use, put it in the instructions of a ChatGPT Project, a custom GPT or a Gemini Gem.

## OpenAI Codex

```bash
git clone https://github.com/anustup-nayak/storage-guard-for-iphone.git
mkdir -p ~/.agents/skills
cp -R storage-guard-for-iphone/skills/storage-guard-for-iphone ~/.agents/skills/
```

Start a new Codex session and say *"My iPhone storage is full"*, or name the skill: `$storage-guard-for-iphone`.

## ChatGPT with skill uploads

Some ChatGPT plans and workspaces allow skill uploads. Download `storage-guard-for-iphone.zip` from [Releases](https://github.com/anustup-nayak/storage-guard-for-iphone/releases) and add it where you manage skills. If you don't see that option, use [PROMPT.md](../PROMPT.md). ChatGPT in a browser or phone app can't reach your Mac's Photos app or a USB cable, so it works from screenshots.

## Claude Code

```
/plugin marketplace add anustup-nayak/storage-guard-for-iphone
/plugin install storage-guard-for-iphone@storage-guard-for-iphone
```

This is the only install that includes the command blocker.

## Claude app

Upload `storage-guard-for-iphone.zip` from [Releases](https://github.com/anustup-nayak/storage-guard-for-iphone/releases) where you manage skills in Claude's settings.

## Gemini CLI

```bash
gemini skills install https://github.com/anustup-nayak/storage-guard-for-iphone.git --path skills/storage-guard-for-iphone
```

## Cursor, GitHub Copilot and others

The `skills` installer supports many tools and asks which ones you use:

```bash
npx skills add anustup-nayak/storage-guard-for-iphone
```

## An agent with no skill support

Clone the repository, open the folder in your agent and say: *"Read AGENTS.md and help me with my iPhone storage."*

## What works where

| | Chat app + PROMPT.md | Coding agent (Codex, Claude Code, Gemini CLI, Cursor…) |
|---|---|---|
| Find the cause, fix settings | Yes | Yes |
| Remembers past checks and forecasts | You keep the note | Yes |
| Photo library checks | No | On a Mac with your iCloud Photos library |
| USB measuring | No | Mac or Linux |
| Checked photo backups | No | Yes |
| Controls the phone's screen | No | Only with a screen-control tool, a Mac, and your say-so |
| Command blocker | No | Claude Code plugin only |

## Update or remove

Update by repeating the install. To remove it, delete the skill's folder or use your tool's remove command. Your protected names and history are kept separately in `~/.storage-guard-for-iphone/`; delete that folder too if you want nothing left.
