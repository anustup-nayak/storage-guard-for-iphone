# Sources

Built from a real cleanup of a full 128 GB iPhone on iOS 27, then checked against:

- Apple, How to check the storage on your iPhone and iPad: https://support.apple.com/en-us/108429
- WhatsApp, saving media and auto-download: https://faq.whatsapp.com/476272750957554/ and https://faq.whatsapp.com/366146522333492/
- Apple, Delete messages and attachments: https://support.apple.com/guide/iphone/delete-messages-and-attachments-iph2c9c4bfcb/ios
- Telegram, clearing cache: https://telegram.org/blog/cache-and-stickers
- Signal, storage and backups: https://support.signal.org/hc/en-us/articles/360049673331-Storage-Management and https://support.signal.org/hc/en-us/articles/9708267671322-Signal-Secure-Backups
- Apple Community threads on System Data. These are user reports, not confirmed fixes.

Some ideas were adapted, reworded and with new code, from MIT-licensed projects: `org-iphone-storage` in github.com/itsryanarmani/skills (Google Photos backup checks, USB measuring), github.com/chenhg5/imole (backing up and checking before deleting), github.com/heyzgj/storage-cleanup-skill (safety labels) and github.com/brettridenour/iphone-battery-cleanup (iPhone Mirroring tips).

Tested hands-on: iPhone Storage, automatic updates, Photos on a Mac, WhatsApp. The notes on other apps come from their help pages, third-party guides and general knowledge, and have not been tested on a phone. USB measuring was written from the tools' source code and tested only with simulated output.
