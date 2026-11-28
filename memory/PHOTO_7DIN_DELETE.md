# Inactive site ki photos: 7 din Restore, phir hamesha ke liye delete (pocket 13, 2026-11-28, preview)

Plan pocket 13: "Test site par poori rehearsal pass; entries barabar; switch band."

**Where things stand:** the photo-delete switch is OFF in every company (preview). The only photos ever deleted are TEST photos that the rehearsal
itself uploaded on the site "TEST P13 Photo Site" of the throwaway company ST7301. No owner company was touched. Live is untouched (not deployed).

## The two locks

1. **Company switch** (Inactive Sites screen, card "Photo delete · <company>", owner only). OFF from the start. Turning it ON needs:
   the company name typed, Supabase connected and answering, and a passed "Delete test" of that company (Photo Storage screen, pocket 12).
   It is one company at a time; nobody but that company's owner can change it (not an admin, not the platform panel).
   Turning it OFF stops every running count at once; photos still there are kept.
2. **The site must be inactive**, and each photo is asked again just before it is deleted (site still inactive, switch still on, count not
   restored / stopped, entry still on this site, file not on another site's entry).

## What happens (switch ON)

- Site made inactive → a 7-day count starts by itself. A site that was already inactive starts only when the owner presses **Delete photos**
  (site name typed). The confirm screen of "Make inactive" says how many photos go and on which day, the unchecked-entries warning and the tax line.
- During the 7 days every photo opens as before. Chip on the site row ("Deleting in 5 days") and on every entry's photo strip ("Hatengi: 19 Mar").
- **Restore photos**: count stops, photos stay, site stays inactive. **Reactivate**: count is cancelled by itself. **Delete photos** later: a fresh 7 days.
- After the 7th day, in the night run (2:30 AM IST, with the existing night job; no new schedule): up to 500 photos of a site per night.
  Each photo: file + preview (+ the old built-in copy and its preview, if the file was moved in pocket 12) are deleted, then read again from the
  storage; only when the storage itself says "not there" the photo is written down as deleted. The built-in storage cannot delete: the file is
  written over with a small note and the result is "Blanked", never "Deleted".
- A photo that could not be deleted is tried again the next night; after 3 nights it shows "Could not be deleted" (red line in the morning mail,
  button **Try again**). It is never called deleted.
- **Stop** (while deleting): the photos still there are kept; the ones already gone cannot come back.
- **Before = After**: every entry of the site is read byte for byte before the night's work and again after every 50 photos. One difference →
  cleaning stops by itself, red line in the morning mail, nothing more is deleted until the owner presses Delete photos again.
- **Entries are never written.** The note "Photo hata di gayi — site inactive · date" is read from a separate register
  (`photo_purge_register`); the bill / challan / payment document stays byte for byte what it was (money, date, number, checking status, even its photo list).
- After: grey tile with the note, file name, upload date and size on the entry page, in Checking and in the photo viewer. The photo count chips do not count gone photos.
- **Delete certificate** (Excel / PDF, button on the site's photo list): one line per photo: entry type and number, date, party, file name, size,
  fingerprint, result, when, and from which places it was deleted. Kept for ever.
- **Backup restore**: the register, the site counts and the switch are never rolled back by a restore (`KEPT_ON_RESTORE`); after a restore the
  file register is marked again. Entries come back, photos do not; the same note shows again.
- Morning mail (7 AM): "site: photos N din me hat jayengi", "photos hat rahi hain", "photo delete poora (· N photo nahi mit saki)", red "photo ki safai ruk gayi — hisaab badla".

## Which photos

- Every photo / PDF on an entry whose site is the inactive site: every entry type that can carry photos and has a site (23 types; salary
  payments are company-level for photos and are never touched), all three generations of attachments, also photos someone "removed" earlier whose file was still in storage. An entry without its own site (loan drawdown / loan payment)
  follows its parent's site, the same rule the photo tag uses.
- **Kept, always:** a company-level entry's photo; a file that is also on a bill / challan of another site; Company Drive files (they are not entry photos).
- **Held, the owner decides with one tap (Keep / Delete):** the photo's tag names another site; the entry is linked to two sites
  (site transfer, transfer challan, wallet transfer).
- **Held, cannot go from here:** a photo that is on an entry but not in the file register; a file whose stored path another photo also uses.

## Where it is

- Backend: `site_photo_purge.py` (rules, register, night run), `site_photo_certificate.py`, `routers/site_photos.py`
  (`/api/site-photos/switch`, `/{site}/photos|delete|restore|stop|retry|held/{id}|certificate`; owner checked inside every route).
  Hooks: `routers/site_inactive.py` (count starts / is cancelled after the proof passed), `routers/cron_jobs.py` (night run),
  `morning_mail.py`, `routers/documents.py` + `routers/uploads.py` (note in place of the photo, HTTP 410 on the file),
  `backup_service.py`, `routers/storage_usage.py` + `documents/shelf.py` (deleted photos are no longer counted as stored).
- Collections: `photo_delete_switch`, `site_photo_plans`, `photo_purge_register` (none is an entry). History lines go to `site_status_events`.
- Screens: Inactive Sites (`pages/InactiveSitesPage.jsx`, `components/sites/PhotoSwitchCard.jsx`, `SitePhotoBar.jsx`, `SitePhotosDialog.jsx`),
  Make-inactive dialog (`StatusChangeDialog.jsx`), entry photo strip (`components/documents/DocumentTile.jsx`, `EntryDocuments.jsx`, `DocumentLightbox.jsx`).

## Decisions taken (owner may change)

- The plan says the owner turns the switch on "site ka naam type karke". Built as: **company name** typed for the company's switch;
  **site name** typed when a site is made inactive and when "Delete photos" is pressed on an already inactive site.
- 500 photos per site per night; entries compared after every 50 photos.
- `owner_alerts` (messages to the owner) was counted as "entries of a site" in the before / after reading of pocket 11. It is a message list,
  not an entry: taken out, so an alert marked "seen" during a reading cannot stop a status change or a photo cleaning.
- The site's "Proof & statement" button is now looked up by itself (photo lines in the history could have pushed it out of the 60-line list).

## Seen, NOT changed

- Preview pod disk holds about 60 very old first-generation files. No entry names them, so nothing here can say whose they are: untouched.
- Old stale test `tests/test_entry_documents.py` still fails for old reasons (see PHOTO_DELETE_BUNIYAAD.md).
- "Photos added to an inactive site later go after 7 days" (plan section 9): cannot happen now, because an inactive site takes no new photo at all.
- A direct 2-minute private photo link is Phase 2 of the plan: not built.

## For the owner, after deploy (Live)

1. Photo Storage screen: "Supabase me lao" (if old files are there) and "Delete test chalao".
2. Inactive Sites screen: card "Photo delete". Read it, press "Turn on…", type the company name. Do this in each company you want it in.
3. From then on a site made inactive loses its photos 7 days later, unless you press Restore photos. Sites that are already inactive wait for your "Delete photos".
4. A deleted photo cannot come back, not even from a backup. Keep paper originals of bills (tax: 6–8 years).
