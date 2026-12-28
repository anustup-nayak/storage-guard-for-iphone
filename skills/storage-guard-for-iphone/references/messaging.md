# Messaging and social apps

Start from the apps that are largest on *this* phone. Don't walk through apps the user doesn't have.

## The question that decides everything: where do the originals live?

| Type | Usual examples | What clearing does |
|---|---|---|
| **On a server.** The phone holds a cache. | Telegram normal chats, Instagram, Messenger, Discord, Slack, Teams | Clearing the *cache* is usually safe; media downloads again when opened. |
| **On the phone.** | WhatsApp, Signal, WeChat, LINE, Telegram secret chats, Messages when iCloud sync is off | Deleting is permanent unless a backup has it. Reinstalling can lose everything. |
| **Synced.** | Messages in iCloud | Deleting removes it from every device. |

These are defaults, not facts about this phone: settings and versions differ. If you can't confirm which type an app is, treat it as "on the phone". Check its own help page before giving steps for an app not covered here.

In any app, tell apart **clear cache** (temporary files) and **clear chats, data or history** (the real thing). Read the button and the confirmation text before anyone taps.

**Offload** keeps an app's data, so it won't shrink a big "Documents & Data". **Delete and reinstall** does, and also removes drafts, downloads and anything not on a server. Suggest it only for server-type apps, after checking sign-in details and drafts.

## Settings that prevent growth, in any app

1. Auto-download of videos: off, or Wi-Fi only if the user wants them.
2. Auto-download of photos and documents: Wi-Fi. In phone-type apps, media never downloaded can expire and be lost.
3. Saving received media to Photos: off in general, on for protected chats where the app allows it. Otherwise each picture is stored twice.
4. Cache limit or "keep media" period, for server-type apps only.
5. Auto-delete or disappearing messages: don't suggest these to save space. They delete the pictures too.

Show current against recommended, and change only what is approved.

## App notes

**WhatsApp and WhatsApp Business.** Separate apps, separate settings; iPhone Storage may show one figure. Settings → Storage and Data → Manage Storage. Save to Photos is **on by default**. Set protected chats to Always before turning it off in general; locked chats can't use it. Clearing on Web or a computer won't reliably free the phone. No Recently Deleted. Never reinstall to save space.

**Telegram.** Settings → Data and Storage → Storage Usage. Clear the cache, then set Keep Media and a maximum cache size. Media stays in the cloud, except in secret chats, which exist only on the phone: never reinstall Telegram without asking about them. Some users report the figure staying high after clearing; recheck in iPhone Storage.

**Messages.** If Messages in iCloud is on, deletions reach every device; Recently Deleted holds them up to 30 days. Review large attachments in iPhone Storage → Messages, or inside a conversation. Leave Keep Messages on Forever: anything shorter deletes whole conversations with their pictures.

**Signal.** Settings → Data Usage for auto-download. Chats live on the phone; confirm a Signal backup exists, and what it covers, before deleting. Free backups may include only recent media.

**WeChat.** Settings → General → Storage. Clear Cache leaves chats alone but may free little. Clear Chat History removes the chats; assume there is no cloud copy. Back up to a computer first.

**Instagram, TikTok, Snapchat, Facebook.** Mostly cache. Use a clear-cache option if the version has one (TikTok does). Before reinstalling, check for drafts and unsaved memories, which may exist only on the phone.

**Slack, Teams, Discord and other work apps.** Mostly cache. Use the app's own clear-cache option. Work phones may be managed by an employer: don't remove those apps without asking.

## Before deleting media

1. Offer the holding area (`holding-area.md`): the user saves the items to the computer, then `holding_area.py hold-files` keeps a checked copy. Otherwise, confirm a backup or saved copy holds these exact items; some app backups leave out videos. If you can't confirm it, say "these will be gone forever" and get a separate yes for this batch. In a chat with protected people, propose nothing without a saved copy.
2. Leave out every protected chat. Family also turns up in ordinary and work groups.
3. Look at every item, not a sample. A blank preview counts as not looked at.
4. Show the items and count, and ask. Media only; leave documents.
5. After selecting, look at every ticked item again, not only the count: lists reorder and taps slip.
6. **The user presses the bin,** and picks "Delete for me", never "for everyone". Forward and Share are close by, so don't tap that toolbar yourself.

One chat at a time, checking the name in the header each time. Sort by largest and check the "selected" count before the bin. Never propose clearing a whole chat: it takes the documents and messages too.
