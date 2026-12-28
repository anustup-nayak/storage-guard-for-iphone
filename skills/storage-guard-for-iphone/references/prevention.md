# Prevention

Settings that stop the phone filling up. Show one table of current against recommended, then change only what the user approves. Menu names move between iOS versions, so go by the screen. Record the agreed values in `~/.storage-guard-for-iphone/agreed-settings.md` so later checks look for drift instead of asking again.

## Settings

| Source of growth | Setting | Recommended |
|---|---|---|
| Photos | iCloud Photos, with Optimise iPhone Storage | On, if the user uses iCloud and has room; otherwise see `setups.md`. Watch iCloud space too: if iCloud fills, photos stop leaving the phone. |
| New videos | Camera → Record Video | 1080p at 30 fps. 4K at 60 fps is several times larger. Offer 4K for special family moments. |
| Camera format | Camera → Formats | High Efficiency; ProRAW and ProRes off unless used |
| iOS updates | Automatic iOS download and install | **Leave on** by default: it delivers security fixes. Offer off only if the phone is short of space, a large reserve shows, and the user will check for updates monthly. Suggest turning it back on once there is room. |
| Unused apps | Offload Unused Apps | Ask. It keeps app data, but an app must be downloaded again before use, which matters for banking or travel apps. |
| Apps from other devices | App Store → automatic App Downloads | Off |
| Music, podcasts, video apps | Automatic downloads, smart downloads | Off; delete after playing |
| Messaging and social apps | See `messaging.md` | For the apps that are large on this phone |
| Messages | Keep Messages | **Leave on Forever** unless the user decides otherwise. A shorter setting silently deletes old messages and the family photos in them. |

Never recommend a setting that deletes photos, messages or documents by itself without spelling out what would go. "Saves space automatically" is how things get lost.

## Early warnings

Log each reading, then act on the first level reached. Figures are for 128 GB and larger; the script lowers them for smaller phones (64 GB: 12.5, 7.5 and 4 GB).

| Level | Trigger | Action |
|---|---|---|
| Fine | 25 GB or more free, nothing growing fast | One-line report. Nothing else. |
| Watch | 15–25 GB free, or forecast under 60 days, or one item up 2 GB since last time | Find the cause and fix the setting behind it. No deletions yet. |
| Act | Under 15 GB free, or forecast under 30 days | Quick wins from SKILL.md, in order of size |
| Urgent | Under 8 GB free | Same day. Backups, updates and chat apps can start failing. |

Find out *why* something grew before clearing it. Clearing without changing the cause only delays the next time.

System Data swings by itself. One high reading isn't a trend: restart, and compare over two checks.

## Before things that need space

Check a few days ahead, so there is time to fix it:

- **iOS update:** download size plus 10 GB free. Back up first.
- **Trip, family event or long recording:** 20 GB or more free, and iCloud Photos fully synced before leaving. Move long recordings off the phone soon after, following `photos.md`.
- **New phone or repair:** backup finished that day, and chat apps that keep data on the phone backed up separately.

## Rhythm

- **Monthly, 5 minutes:** log a reading; check updates, last backup, iCloud space and settings drift.
- **Every 3 months:** duplicates merge, 20 largest new videos, apps unused for 3+ months. All as lists for approval.
- **After every iOS update:** recheck the settings table. Updates can change settings.
