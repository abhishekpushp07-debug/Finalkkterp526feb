# LAST PHASE (user-named, PENDING — do after everything else; do not rush)

Saved 2026-11-19 on the owner's instruction (Batch 15 planning chat, Hinglish).

## Site deactivation without breaking ledgers
- Over 4–5 years the company collects many sites; when a site's work is finished the owner wants to **deactivate** it.
- Problem today: deactivating must NEVER damage any party ledger or site hisaab. **Entries are kept forever** (their size does not matter).
- What must go: the **photos / attachments** of that site (they are the heavy load). On "site deactivate", find every photo of that site by its tags and delete it from storage (Emergent / Supabase), keeping the entry rows, totals and ledgers exactly as they are.
- The entry should still say a photo existed and was removed with the site (no broken thumbnails).

## Photo tags (rule: ALWAYS, ALWAYS)
Every saved photo must carry three tags so the clean-up can find it:
1. **party** — whose name the photo is saved under (party_id + name)
2. **site** — which site it belongs to (site_id + name)
3. **date** — the entry's date
Implemented in Batch 15 time (`backend/routers/documents.py` → `uploaded_files.tags` + indexed `site_id`), with a one-time back-fill for older photos.

## When starting this phase
- Ask the owner: confirm flow (who may deactivate, warning screen, undo window, reactivation), and whether reports should hide inactive sites by default.
- Dry-run first: count photos + bytes per site from tags; then delete; record an audit event per site.
