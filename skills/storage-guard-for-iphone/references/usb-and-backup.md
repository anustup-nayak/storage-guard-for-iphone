# Measuring by USB, and backups you can trust

Both are optional. Screenshots are enough for most phones.

## Measure by USB

Good for exact free space and a quick ranking of apps. It only reads.

**Setup, once.** Ask before installing: it is a free, open-source download.

- Mac: `brew install libimobiledevice ideviceinstaller`
- Linux: the same tools from the distribution's packages, often `libimobiledevice-utils` and `ideviceinstaller`
- Windows: use screenshots

Then a cable, phone unlocked, and Trust This Computer. The user taps Trust and enters the passcode. Say that trusting a computer lets it read data from the phone, so only do this on their own.

```
python3 <skill>/scripts/usb_measure.py
```

**What it can't see.** App sizes are minimums. Chat and video apps often keep most of their data in shared storage that USB doesn't count, so a small WhatsApp, Telegram or WeChat figure means nothing. System Data, Messages and reserved update space don't appear at all. Always ask for the iPhone Storage screenshots too, and believe Settings when they disagree.

Log these readings with `--source usb`. Settings and USB count free space differently, so the log keeps the two apart.

Never run `ideviceinstaller uninstall` or `afcclient`: they can remove things from the phone, and `afcclient` skips Recently Deleted.

## Back up photos to a disk, with proof

Most useful when iCloud Photos is off, because the phone may hold the only copy.

1. **Get the originals into a folder.**
   - Mac: Image Capture (built in) imports from the phone. Turn **off** "Delete after import". Or in Photos: File → Export → Export Unmodified Original.
   - Windows: the phone's DCIM folder in File Explorer, or import with the Photos app.
   - Linux: mount the phone with `ifuse`, read-only (`-o ro`).
2. **See what is there** (it also names file types it leaves out): `media_backup.py scan FOLDER --only videos --top 20`
3. **Preview, then copy** to an external disk: `media_backup.py copy FOLDER --to /Volumes/Disk/iphone --only videos --older-than 180`, then again with `--go` after a yes. Every file is read back and compared in full, not only by size.
4. **Eject the disk, plug it back in, and check again** before deleting anything: `media_backup.py verify /Volumes/Disk/iphone`

Limits to state plainly:

- If iCloud Photos is on with Optimise, some originals are not on the phone. DCIM then holds only part of the library. Use Export Unmodified Original, or iCloud's own download.
- A match proves the copy equals the folder in step 1. Compare the item count with the phone as well.
- Edits may not be included with unmodified originals.
- One copy is not a backup once the phone's version is gone. Suggest a second place for anything precious.

A verified backup makes deletion *safer*, not approved. Protected people stay off every list, the user still says yes to the exact items, and with iCloud Photos on, deleting removes them from every device.
