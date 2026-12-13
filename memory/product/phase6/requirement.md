# Phase 6 — Books: Universal Report book maker, other books, files

Version: phase-6 · Product: `/app/memory/product/overview.md` · Earlier phases stay valid. Home Books tabs (Phase 1, REQ-42/43) now lead into the real book maker.

## Goal
The Owner makes and reads the website's own Universal Report books on the phone exactly like the website (book → state → estimate → prepare with progress → outline → chapters → pages → PDF / Excel share), opens saved views and monthly books, and every other book / file block (Dues & Advance, Bank, Cash Day, Ledger, Loan & Interest, Audit, Subcontractor Statement PDF) works end-to-end.

## Must read first
`01-PIPELINE.md` §9 (all 9 points), §2 `file` block, `05-APP-RULES.md` (files part), `guide-5/pages/*universal*.md` and the other book pages (dues-advance-book, bank-book, cash-day-book, ledger, loan-interest, audit-book, subcontract.report), `guide-5/looks/universal-report.jpg` and book looks, `samples/universal-*.json`, code (read only) `/app/backend/owner_app/universal.py`, `files.py`, routers `owner_app*.py` universal routes.

## Pockets
1. Universal data: `GET /universal/options` (books, chapters, compare, units, positions, period, views, monthly.books, pickers, empty_state) held in memory
2. Home Books tabs → tap a book tab's "Open book" → Book maker screen for that book (sections pre-chosen from `books[].sections`)
3. Book maker screen: book name, chapter chips (on / off, from `chapters`), reorder (drag, `order`), "Usual order" reset
4. State builder rows (same liquid look as Phase 4 panel; reuse its pickers): sites, card sites, party types, parties, item categories, items (lists from `pickers`), positions, due above ₹, not paid for N days, period from–to (wheel), include idle sites (toggle), compare (`none / month / quarter / year / custom` + 2 dates for custom), unit
5. State = `empty_state` + owner's picks; unknown / wrong → the website's 400 line
6. Estimate: `POST /universal/estimate` → glass card "pages · sites · parties · items · period" before Prepare (updates on change, debounced)
7. Prepare: `POST /universal/books` → job; poll `GET /universal/books/{id}` every 1.5 s; liquid progress with `step` text; `failed` → `error`; `429` → "two books are being made, try in a moment" (the pipeline's line if given)
8. Outline: chapters list (title, about, pages count) as glass cards
9. Chapter: `chapters/{key}` → Phase 2 renderer (same block words)
10. Pages: `chapters/{key}/page?index=N` with next / previous pager and page n of m
11. PDF / Excel of the book: `POST .../files/pdf|excel` → poll every 2 s while `running` → `GET` file → share box → delete
12. Saved views: `options.views[]` as glass chips → `POST /universal/books` with that `state` as-is (no save / delete from app)
13. Monthly books: `options.monthly.books[]` → open by job id directly (`GET /universal/books/{id}` → outline)
14. 404 "This book is no longer kept. Prepare it again." → that line + "Prepare again" with the same state
15. Recent books in this session (memory only) on the Books section (max 3, website keeps 3)
16. Other books chips (Phase 1) open their reports with required pickers (Phase 2/4) — verify each: Dues & Advance, Bank Book, Cash Day Book, Individual Ledger, Loan & Interest (cursor), Audit (multi-table)
17. `file` block (e.g. Subcontractor Statement PDF): button with the block's label → fetch → share box → delete
18. Non-owner: no Universal tabs (403) — only other books (re-check REQ-44)
19. Files: cache only; deleted after share and on Darshan (Phase 2 rule reused)
20. Look: book maker as a calm, premium liquid-glass "book" feel (chapter chips glow, progress as a liquid fill bar), Light / Dark
21. Phase self-check live: one small book (1 site, 3 chapters) prepared, read, PDF + Excel; one saved view; one monthly book if any

## Functional requirements
- REQ-158 [event] When an Owner taps "Open book" on a Books tab, the system shall open the book maker with that book's `sections` chosen.
- REQ-159 [always] The system shall build the book state from `empty_state` plus the owner's picks only.
- REQ-160 [event] When a state row's list picker opens, the system shall load the global list named in `pickers` for that field.
- REQ-161 [state] While compare is `custom`, the system shall require both compare dates before Prepare.
- REQ-162 [event] When the state changes, the system shall show `POST /universal/estimate` pages, sites, parties, items and period.
- REQ-163 [event] When Prepare is tapped, the system shall `POST /universal/books` and poll `GET /universal/books/{id}` every 1.5 seconds showing `step`.
- REQ-164 [unwanted] If the job ends `failed`, then the system shall show its `error`.
- REQ-165 [unwanted] If Prepare answers 429, then the system shall show the pipeline's line and allow a retry later.
- REQ-166 [event] When the job is `done`, the system shall show the outline chapters.
- REQ-167 [event] When a chapter is tapped, the system shall draw `chapters/{key}` with the Phase 2 renderer.
- REQ-168 [event] When a chapter has pages, the system shall page through `chapters/{key}/page?index=N`.
- REQ-169 [event] When book PDF or Excel is tapped, the system shall POST the file job, poll every 2 seconds while running, then fetch and share the file.
- REQ-170 [event] When a saved view is tapped, the system shall prepare a book with that view's `state` unchanged.
- REQ-171 [event] When a monthly book is tapped, the system shall open it by its job id.
- REQ-172 [unwanted] If a book answers 404, then the system shall show "This book is no longer kept. Prepare it again." with "Prepare again".
- REQ-173 [event] When a `file` block button is tapped, the system shall fetch the file and open the share box.
- REQ-174 [always] The system shall delete every book / report file after share and on Darshan.
- REQ-175 [unwanted] If `/universal/options` answers 403, then the system shall show no Universal book maker.

## Quality requirements
```
Q-25  Tag: Parity.Book
      Scale: chapter values that differ from the same book prepared on the website with the same state
      Meter: 1 book, 3 chapters compared side by side
      Must: 0
      Plan: 0
Q-26  Tag: Speed.BookPoll
      Scale: extra requests beyond 1 per 1.5 s (job) / 1 per 2 s (file)
      Meter: network log during one prepare + PDF
      Must: 0
      Plan: 0
Q-27  Tag: Look.BookMaker
      Scale: owner's verdict on book maker, progress and outline
      Meter: human screenshots Light / Dark
      Must: "beautiful"
      Plan: "perfect"
```
