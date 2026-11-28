# Photo ki asli delete ki buniyaad (pocket 12, 2026-11-28, preview)

Plan pocket 12: "Test file: save → padhna → delete → dobara padhne par 'nahi hai'; purani files Supabase me, ginti aur size pehle = baad."
No photo of any entry was deleted. There is no photo-delete switch yet (pocket 13).

## What was built

- **Real delete in the storage code** (`backend/documents/drivers.py`):
  - Supabase `erase(path)`: deletes, then reads the file again; answers "deleted" only when Supabase itself says "not found". Any other answer (error, timeout, file still there) is an error, never "deleted".
  - Built-in (Emergent) storage cannot delete (platform rule). `erase(path)` writes a small note over the file ("SitePe: this file was removed"), reads it back and answers "blanked", never "deleted".
  - `gone(path)` = the read-again check used by both.
- **Old files → Supabase** (`backend/documents/shelf.py`, button "Supabase me lao" on Photo Storage screen `/settings/storage`, owner only; also `python tools/photos_to_supabase.py apply CODE`):
  copy → read back from Supabase → same fingerprint and size → only then the file's pointer changes (one atomic step; old place kept in `moved_from`). A file that fails any step stays where it was, with the reason on screen. Runs in the background, shows progress, can be started again (carries on). One run per company at a time.
  **The old copy in the built-in storage is NOT touched by this button** (so a backup restore of an older day still opens every photo). It gets blanked only when that photo is really deleted (pocket 13).
- **Delete test** (button "Delete test chalao", owner only): a 16×16 test image is saved, read, deleted and read again, on Supabase and on the built-in storage. Result card with each step. This is the only place in the code that calls `erase` (a test reads every backend file to prove it).
- Routes: `GET /api/storage/foundation`, `POST /api/storage/jobs/{move|delete_test}` (policies in `route_policies.json`; owner checked inside). Log collection `storage_jobs` (not an entry; added to `site_inactive_facts.NOT_ENTRIES`).

## Result

| Check | Result |
|---|---|
| Supabase: save → read → delete → read again | "not there" (HTTP 400 / statusCode 404 NoSuchKey), on screen and in tests |
| Built-in storage: save → read → blank → read again | only the note comes back; the original cannot be read |
| Old files in preview | 8 files · 8,814,478 bytes (ST7301: 7 removed photos 8.4 MB; NI0901: 1 photo in use) → all 8 in Supabase |
| Count and size before = after | Separate reader `backend/tests/tools/p12_old_files_check.py`: each of the 8 files read from Supabase has the same bytes and fingerprint as read from the built-in storage before; previews the same; old copies untouched; every company's register count and bytes as before; NI0901's in-use photo opens in the app with the same bytes. `fails: []` (`test_reports/pocket12/old_files_before.json`, `old_files_after.json`) |
| Own tests | `backend/tests/test_photo_shelf_iter303.py` 21 / 21 |
| Independent test | iteration_298: 0 defects; tester added 16 break attempts (`tests/test_photo_shelf_break_iter298.py`), all refused correctly; pocket 11 tests still 16 / 16; screen on desktop and phone width |
| Screens | `test_reports/pocket12/p12_screen_before.jpeg`, `p12_screen_after.jpeg` |

## Found and fixed while testing

- **Supabase answers "already exists" as HTTP 400 with statusCode "409"**, not HTTP 409. The storage code treated that as a failure, so a save retried after a lost answer (or a move that stopped between copy and switch) would have failed for ever. Now it is read as "already stored"; the move still reads the copy back and compares the fingerprint before switching.

## Seen, NOT changed

- Old stale test `tests/test_entry_documents.py` fails for old reasons (expects built-in storage, a deleted FU1750 bill, a removed function). Not from this work.
- Preview pod disk holds 60 very old files (`backend/uploads`, the first generation). Not in the file register; looked at in pocket 13.
- Files other than photos / PDF (old Word / Excel / text attachments of the second generation) are not accepted by the Supabase photo bucket: such a file would stay in the built-in storage with the reason shown. None exists in preview.

## For the owner, after deploy (Live)

- Photo Storage screen will show how many old files the built-in storage holds. "Supabase me lao" copies them to your Supabase (your plan's space: Free 1 GB). Nothing is deleted by it.
- "Delete test chalao" proves on a test file that your Live Supabase really deletes.

## Left in preview (nothing deleted)

- ST7301: BILL00023 (Lock Test Site) has no photo (test photos were taken off through the app; their removed rows stay in the register, in Supabase). `storage_jobs` has the runs, incl. one made-up "stopped" row of the tester.
- Tiny test objects in the built-in storage under `sitepe/_selftest/` and `sitepe/{company}/_selftest/delete-test.png` (blanked; the platform keeps them for ever).
- Run the `p12_old_files_check.py after` reader only right after a move: later test photos add rows to ST7301's register, so its "register as before" line then differs (not a defect).
