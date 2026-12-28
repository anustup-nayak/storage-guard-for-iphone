# Photos cleanup (Mac)

Needs the Mac's Photos app on the same iCloud Photos library. A deletion reaches every device and stays in Recently Deleted for about 30 days.

`scripts/photos_tool.py` reads, lists, builds review albums and checks. It has no delete command. The first run makes macOS ask to allow control of Photos; the user approves it. Work in a private temporary folder: `W=$(mktemp -d)`. It holds copies of private pictures, so delete it at the end **and** if you stop early.

```
T() { python3 <skill>/scripts/photos_tool.py "$@"; }
T snapshot $W/before.json                 # id, name, size and date of every item
T find $W/before.json $W/shots.json --kind phone-shaped
T find $W/before.json $W/videos.json --kind videos --top 100
python3 <skill>/scripts/holding_area.py hold $W/approved.json
T album $W/approved.json "To Delete - Final Check"
T verify $W/before.json $W/after.json $W/approved.json
```

`find` and `album` each work out the protected items afresh from Photos' text search and album names, and `album` refuses protected items and batches over 100. This misses people, children and **videos** especially, and can match captions instead of faces. It is a safety net, not proof. Tell the user how many items it found per name and ask if that sounds right. **Look at every candidate as well.** If the script finds nobody for a name, ask the user how that person is named in Photos.

## Order

1. **Duplicates.** Photos' Duplicates album. Merging deletes copies, so the user looks through the sets and presses Merge.
2. **Large videos.** Show the biggest one at a time: keep, delete, or back up then delete.
3. **Screenshots.** They free little; do them for tidiness. The Screenshots album misses old and forwarded ones, so also look for the phone's shape. Then sort them, since many are real photos:
   - Export originals to `W` and run `osascript -l JavaScript scripts/vision.js FILE...` (on-device; prints name, text lines, characters, faces, widest face). Likely a screenshot: 8+ lines, 60+ characters, widest face under 0.2.
   - Run `scripts/flag_records.js` the same way to set aside IDs, prescriptions, bank records and tickets for the user.
   - Leave out anything flagged as a record; don't open those pictures yourself.
   - Pictures you open are sent to the user's AI provider. Ask before the first one. Then look at all of them, large enough to recognise a face. Video-call screenshots can show family.

## Back up before deleting

For "upload, then delete": export originals, let the user upload them, and confirm the item count, that a few videos play, that Google Photos says **Backup complete** at **Original quality**, and that the account has room.

For phones without iCloud Photos, see `setups.md`.

**Never use "Free up space" in Google Photos while iCloud Photos is on.** It also deletes the originals from iCloud and every other device.

## Delete, one batch at a time

1. Take a fresh snapshot (a new file name each time: the scripts never replace a file). Hold copies (`holding-area.md`), then build the review album, 100 items at most.
2. **The user opens the album in Photos and scrolls through all of it.** They take out anything they want to keep.
3. If they removed any, count again and say the new number.
4. The user selects all in the album, checks the number in Image → "Delete N Photos" (or Videos, or Items) and presses it. "Remove from Album" isn't a deletion. If N is wrong, they cancel.
5. Snapshot again and run `verify`. If other items are missing, ask; the user may have deleted them. If not, point them to Recently Deleted → Recover at once.

**Shared Library:** deleting there removes photos for everyone in it. Ask whether they use one and leave shared items out.

At the end the user can remove the review album, and you delete `W`.
