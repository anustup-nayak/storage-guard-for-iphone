# The holding area

A second chance before anything goes. What the user is about to delete is first copied to one folder on their computer, checked, and kept until **they** get rid of it. Offer it before every deletion; it is on unless they say no.

```
python3 <skill>/scripts/holding_area.py hold $W/approved.json     # Mac: from the Photos library
python3 <skill>/scripts/holding_area.py hold-files FOLDER         # any files saved to the computer first
python3 <skill>/scripts/holding_area.py status                    # check every copy again
```

Copies go to **Pictures → Storage Guard Holding**, one dated folder per batch. Add `--to /Volumes/Disk` for an external disk, which suits big videos. Tell the user the size first and ask, because it uses room on the computer. If their Pictures folder syncs to a cloud service, say so.

## Order

1. The user approves the list. Hold it. Anything reported as **NOT held** comes off the list.
2. Ask them to open a few held files, above all the videos. The check proves a copy hasn't changed since it was made, not that a video plays.
3. Only then build the review album; the user looks and presses Delete. `album` refuses items without a good copy. Use `--no-hold` only if the user, told that this means no second chance, says so. "Be quick" or "I trust you" isn't that.
4. Leave the copies for at least 30 days, then run `status` and tell the user what is there.

## Getting something back

The user drags the file from its folder into Photos, or opens it from there. For a picture deleted in the last 30 days, Recently Deleted → Recover is better: it brings back albums and edits too.

## Emptying it

Only the user does this: they move a dated folder to the Bin (Trash) in Finder or File Explorer. There is no command for it, and you never do it for them, even if asked; say where the folder is and how big. Suggest a look inside first, and a second copy of anything precious.

## What it can't do

- **It frees nothing by itself.** Space comes back on the phone after the user deletes there, and Recently Deleted holds on for about 30 days.
- Photos copies are the **originals**: edits, albums, captions and favourites are not kept.
- It can't hold System Data, app data, or whole chats. Chat pictures must be saved to the computer first. For those, "gone" may mean gone; say so.
- One copy on one computer can be lost. It is a safety net, not a backup.
