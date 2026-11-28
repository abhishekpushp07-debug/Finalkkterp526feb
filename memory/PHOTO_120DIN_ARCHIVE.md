# 120-din archive + storage patti (pocket 14, 2026-11-28, preview)

Plan pocket 14: "Move hui photo archive se khulti hai; fail hua move photo ko wahin chhodta hai."

**Where things stand:** built and rehearsed in Preview on the throwaway company ST7301 with TEST photos only. Live is untouched (not deployed).
No real photo in Preview is old enough yet (the oldest upload is 21 Nov 2026), so the nightly run has nothing to move there.

## The rule

- A photo / PDF goes to the **archive shelf** when its entry's date AND its upload are both older than **120 days** (fixed). "Older than" is
  to the hour for the upload and to the IST day for the entry: an entry dated exactly 120 days ago goes the next day.
- Active sites too. Inactive sites too (a site whose 7-day delete count is running is left alone: its photos are about to be deleted).
- The same file on a challan and on the bill made from it: the later of the two dates decides.
- A photo someone "removed" earlier still sits in storage: it is archived by the same rule (it takes working room otherwise).
- Never archived: Company Drive files, files in the built-in storage (they must first be brought to Supabase, pocket 12), a file whose
  entry cannot be found or has no date.
- Only the **original** moves. The small preview stays on the working shelf, so tiles show at once.

## How one photo moves (never "delete first, then copy")

1. The file is marked "being archived" (one worker per file).
2. Supabase is asked what the working copy is: size + fingerprint. Size must equal the file register.
3. **Copy inside Supabase** to the second private bucket `sitepe-archive` (the bytes do not come through the ERP server).
4. Supabase is asked what the archive copy is: size + fingerprint must be the same. If not, the copy is taken back.
5. Only now the file's pointer changes to the archive (one conditional write; if the record changed meanwhile the copy is taken back).
6. The move is written in `photo_archive_register` (kept on backup restore).
7. The archive is asked once more, then the working copy is deleted and read back ("not there").
   If this last step fails the photo simply exists twice and already opens from the archive; the next night removes the left-over copy.

Any failure in steps 1–5 leaves the photo exactly where it was: same pointer, same bytes, opens as before.
An archive copy is taken back only while the working storage still holds the photo.

## The night

- Runs with the existing 2:30 AM IST job (`photo-night`), **after** the inactive-site delete work, never beside it. No new schedule.
- **The night's own test first:** a throwaway file is saved, copied to the archive, its working copy deleted, then opened from the archive
  and compared byte for byte. If this fails, no photo is touched that night (red line in the morning mail and on the Photo Storage screen).
- Up to 300 photos per company per night, oldest upload first. Five failures in a row = the storage stopped answering: the rest waits.
- Supabase not connected or not answering: the archive is off, nothing moves.
- No owner switch: moving a photo to the archive deletes nothing the app cannot open again. (The 7-day delete keeps its own switch, OFF.)

## What people see

- Old bill / challan / payment…: preview tiles at once; small indigo chip **Archive** on the tile. Tap: "Archive se la rahe hain…", then the
  original, straight from the archive. Same in Checking, in the photo viewer and for Download. Same rights as before.
- **Photo Storage screen** (owner + admin), block "Working aur Archive shelf": Working size, Archive size, a line
  "Working + Archive = Storage me kul" (must always be equal), what last night did (moved / nothing old enough / what could not move and why),
  and a site-wise table Working · Archive.
- Morning mail: a red line only when last night left something stuck ("N photo archive me nahi ja saki: jahan thi wahin hai") or the night's test failed.

## With the 7-day delete (pocket 13)

- An archived photo of an inactive site is deleted from the archive too. The certificate names the places: "Archive: file",
  "Supabase: preview", and when they exist "Supabase: working copy" (left-over) and "Archive: unfinished copy" (a move that died half-way).
- Rehearsed: all four cases deleted and read back as "not there" in both buckets; entries byte for byte the same.

## Backup restore

- `photo_archive_register` and `photo_archive_runs` are never rolled back. After a restore the file register is older than the move, so
  every archived photo is pointed at the archive again (`photo_archive.restamp`, called right after the delete register's restamp).

## Where it is

- Backend: `photo_archive.py` (rule, move, night, strip facts, mail lines, restamp); `documents/drivers.py` (`SupabaseArchiveDriver`,
  `info()`, `copy_to()`); hooks in `routers/cron_jobs.py`, `routers/documents.py` (chip, preview from the working shelf),
  `routers/storage_usage.py` (`shelves`), `site_photo_purge.places_of`, `backup_service.py`, `morning_mail.py`, `site_inactive_facts.NOT_ENTRIES`.
- No new route, no new right, no new button. Nothing here writes an entry.
- Screens: `components/storage/ShelfStrip.jsx` (on `pages/StorageUsagePage.js`), chip in `components/documents/DocumentTile.jsx` and `DocumentLightbox.jsx`.
- Tests: `tests/test_photo_archive_iter305.py` (12, real Supabase, about 6 min). Helpers: `tests/tools/p14_rehearsal.py` (leaves archived TEST
  photos on site "TEST P14 Screen Site" for a screen check).
- Supabase facts measured (2026-11-28): `GET /object/info/{bucket}/{path}` gives size + etag (the file's md5) without reading bytes;
  `POST /object/copy` with `destinationBucket` copies across private buckets and keeps the etag; a taken place answers HTTP 400 with
  statusCode "409"; a missing file answers HTTP 400 with statusCode "404".

## Decisions taken (owner may change)

- No per-company switch for the archive (the plan has none): it starts by itself on the first night after deploy.
- The preview's own check each night is by size + fingerprint asked from Supabase, not by downloading every photo again (that would bring every
  old photo through the ERP server each night and use Supabase download quota). The night's throwaway test file IS compared byte for byte.
- A photo is not brought back to the working shelf when its entry's date is later changed to a recent one: it keeps opening from the archive.
- 300 photos per company per night.

## Seen, NOT changed

- A direct 2-minute private photo link and a cheaper storage for the archive are Phase 2 of the plan: not built. The original still comes
  through the ERP server when someone opens it.
- Old first-generation photos without a small preview show the original in the tile; if such a file were archived its tile would read the
  archive. None exists in Supabase today (previews are made for every photo uploaded through the current screens).

## For the owner, after deploy (Live)

1. Nothing to switch on. From the first night, photos older than 120 days (entry date and upload) start moving, 300 per company per night.
2. Photo Storage screen shows Working / Archive and what last night did. A red line there (and in the morning mail) means some photo could not
   move; it is still where it was and opens.
3. The archive lives in the same Supabase account, in a second private bucket `sitepe-archive` (made by itself on the first night).
