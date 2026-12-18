# Plan after 5.5.1 (18 Dec 2026)

Order = safety first, then the biggest user value, then polish. Each pocket = one area, own tests, before/after proof, no other pocket touched.

## Phase 1 — Safety leftovers (website, small)
- 1a 595 / 605: company closing — a new closing date must never be wiped by an old recovery; an interrupted closing request is completed, not dropped.
- 1b 592: staff closure — history line written before "approved" is marked.
- 1c 594 / 602: background file / Check everything — every right read during the run is remembered (not only start + end).
- 1d 619: one index on roznamcha_entries (company_id, expense_id) so Category Kharch stays fast. No data change.

## Phase 2 — Kai Site Filter (website + phone, biggest)
Found 18 Dec: the website report guard already applies ?site_id / ?site_ids to every Full Report read (58 of 59 change with Site on real data), and many sites already work there.
- 2a Website Full Reports page hides From / Period where the report never reads them (same 7 as phone 5.5.1 + Weekly / Monthly / Outstanding period); Site stays everywhere.
- 2b Shared "many sites" reading (site_ids, old site_id still works) for the 38, in groups (financial / parties / projects / inventory / operations). Proof per report: All = same, 1 site = same as before, 2 sites = A + B.
- 2c Of the 21: the ones where a site has a meaning start reading sites (Supplier / Subcontractor / Labour Contractor Analysis, Site Performance, Cost Analysis, Material vs Budget, Progress, Daily Progress ...), figures matched to the site-wise registers. Company-only ones (Tax Summary, Bank Reconciliation) stay without a site box, said clearly.
- 2d Website picker allows many sites; phone box becomes many-sites; guide 5.6.0 + CHANGES; App Agent test.

## Phase 3 — Reversal Entry Khulna (website + phone, small)
- Reversal line in Category Kharch opens the reversal entry itself (website link + phone link), the reversal shows "kis entry ko palta" with a link to the original.

## Phase 4 — Checking screen polish (website)
- 603 old-entry date picker hides the in-between days; 604 dates for people outside India; 606 Clear also clears module; 607 zero shows as 0.

## Phase 5 — Report Pin Karna (website API + App Agent screen)
- Owner (and anyone, own pins) pins up to 8 reports; stored per person in its own collection (not business data); catalog sends `pinned` on top of Home; a pin whose right is gone is hidden, not deleted.
- App Agent draws the pin / unpin; guide + samples.

## Parked (needs Owner word or by decision)
- 617 Create menu in /version: waits for the Owner's go on mobile entry forms.
- 618 old Check answer shows again when rights come back: kept (rights are back = may see).
- 510 guide sample shows 3 lines + "+N more": doc only, with Phase 2 guide.
- Historical checks only (no change unless proven): R-BUG-477 category loss, R-BUG-465 / 440 renamed stock.
