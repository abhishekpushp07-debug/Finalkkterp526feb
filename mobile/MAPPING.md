# धर्म — catalog mapping (Phase 1)

Checked against the preview test website's `/catalog` (ST7301 Owner, guide 5.0.1, 2026-12-13).

## Stories
Every report id and group key in the Phase 1 requirement table exists in `/catalog` under the same name. **No id was renamed, so nothing was remapped.**
A story shows when at least one of its ids, or one top-level report of its groups, is in `/catalog`. Its page lists those reports with no duplicates, using the names `/catalog` gives.

Code: `src/content.ts` → `STORIES`, `storyReports()`.

## Other decided tables
- Grid: `current-status`, `company-insights`, `audit-book`, `real-stock-status`, `register.payments`, `loan-interest`. All are present. A missing id drops out of the grid and the remaining tiles close up in order.
- Other books: `dues-advance-book`, `bank-book`, `cash-day-book`, `ledger`, `loan-interest`, `audit-book`. Chip names come from `/catalog`.
- Bill tabs: `register.bills`, `register.challans`, `register.kiraya`, `register.trip`, `register.fee`, `outstanding.payables`.
- Payment tabs: `register.payments`, `bank-book`, `register.govt-receipts`, `register.other-income`, `outstanding.receivables`.

## Where each label comes from
- Company name: `/universal/options` → `company`, which only answers for an Owner or Super Admin. `/version` has no company name. If options is refused, Home shows only the person's name.
- Checking strip: `/checking?limit=1` → `total`, plus the first 3 `types` with `count > 0`, in pipeline order.
- "+" sheet: `/masters` → `masters[]` with `can.add === true`, in the order the pipeline lists them.
- Books tabs: `/universal/options` → `books[].title`. Chapter rows map `sections` to `chapters[].title`.

## Phase 5: story viewer and All reports
- Story viewer (`app/(shell)/story/[key].tsx`): the modules are `shownStories()` in the Phase 1 order, the same stories the row shows. Each card shows the report `name`, its catalog `about` (the catalog has no `tagline` field, so `about` is the catalog's own line), and "needs <label>" for each shown `required` filter.
- All reports (`app/(shell)/all-reports.tsx`): first the `/catalog` `home` groups (available lines with their `also` lines), then the `more` groups (only `available` reports). Search runs over the loaded catalog and matches report name + group name, with no server call. A home line with `report: null` (Checking) opens the Checking tab.

## Phase 6: Books
- Book maker state rows = the `/catalog` filters of `universal-report` without `sections` / `order`, drawn by the Phase 4 panel. Values are turned into the state's types: multi → list, number → number, flag → true / false, others → text. The body is `empty_state` + picks only.
- `order` is sent only after the owner moves a chapter: the chosen chapters in his order, then the rest in the usual order. "Usual order" sends `[]`.
- Book files use `xlsx` for Excel (`/universal/books/{id}/files/{pdf|xlsx}`, as `owner_app/files.py` reads).

## Phase 7: Masters
- `/masters` names no list for the `*_id` fields, so each field's picker is read from the global list or the master that holds those rows (`src/masters/data.ts` SOURCES):
  - sites: `site_id`, `current_site_id`, `assigned_site_id`
  - parties: `party_id`, `owner_party_id`
  - party types: `party_type`
  - item categories: `category_id`, `item_category_ids`
  - Units master: `unit_id`, `base_unit_id`, `unit_ids`, and `unit` (keeps the unit name)
  - Projects master: `project_id`
  - HSN master: `hsn_code` (keeps the code)
  - `parent_id`: the same master
- Items: `category` (the name) is sent with the picked `category_id`, as the website's own rows keep both.
- Party bank add form = the website's PartyBank model (banking_name, bank_name, account_no required; ifsc, branch, is_main).

## Phase 37: guide 5.1.0 (the first 50 reports + दिखाओ)

The catalog's `groups` now carry the 50 reports (+ their levels); each may list other views in `dikhao`. The app already builds every story, grid tile, other book and Bill / Payment tab from the catalog (`reportIndex`), so a mapped report that is not in the catalog is hidden silently (D-33), no fallback. Audit (`scripts/verify/mapping_audit.py`, ST7301 Owner, 5.1.0 recording):

```
targets 68, shown 45, hidden 23
story wallet | register.roznamcha | not in the 50
story p2 | register.p2-deals | not in the 50
story labour | subcontract.cards | view of subcontract.report
story salary | register.salary-payments | not in the 50
story salary | salary-tds-pending | not in the 50
story pc | pc.site-wise | not in the 50
story pc | pc.officer-wise | not in the 50
story pc | pc.summary | not in the 50
story govt | tax-summary | not in the 50
story govt | register.fd-bg | not in the 50
story expenses | register.other-expenses | not in the 50
story expenses | category-kharch | not in the 50
story employees | employee-tracking | not in the 50
story employees | employee-tracking.team | not in the 50
story employees | employee-tracking.weekly | not in the 50
story employees | employee-tracking.me | not in the 50
story employees | employee-tracking.score | not in the 50
story history | global-history | not in the 50
story history | audit-trail | not in the 50
story quick | reports-hub | not in the 50
grid | loan-interest | not in the 50
other books | loan-interest | not in the 50
payment tab | outstanding.receivables | view of outstanding.payables
```

A target that is now a दिखाओ view (`subcontract.cards`, `outstanding.receivables`) is reached through its report's chooser. Stories left with no report disappear (Employees). Nothing in `content.ts` changed: the lists still name the old targets so they come back by themselves when the website sends them again.

## Phase 38: guide 5.2.0 (75 reports + Naye reports + Important story)

Same rule (D-40): a tile / story report shows only when its id is in this person's catalog. Re-run of `scripts/verify/mapping_audit.py` on the 5.2.0 recording (ST7301 Owner):

```
targets 68, shown 49, hidden 19
story wallet | register.roznamcha | not in the catalog
story p2 | register.p2-deals | not in the catalog
story labour | subcontract.cards | view of subcontract.report
story salary | register.salary-payments | view of salary.payment-status
story pc | pc.site-wise | not in the catalog
story pc | pc.officer-wise | not in the catalog
story pc | pc.summary | not in the catalog
story govt | register.fd-bg | not in the catalog
story expenses | register.other-expenses | not in the catalog
story expenses | category-kharch | not in the catalog
story employees | employee-tracking | not in the catalog
story employees | employee-tracking.team | not in the catalog
story employees | employee-tracking.weekly | not in the catalog
story employees | employee-tracking.me | not in the catalog
story employees | employee-tracking.score | not in the catalog
story history | global-history | not in the catalog
story history | audit-trail | not in the catalog
story quick | reports-hub | not in the catalog
payment tab | outstanding.receivables | view of outstanding.payables
```

**Back under 5.2.0** (hidden under 5.1.0): `loan-interest` (Home grid tile + Other books), `salary-tds-pending` (Salary story), `tax-summary` (Government story). `register.salary-payments` is now a दिखाओ view of Salary Payment Status (reached through its chooser). New on Home: the "Naye reports" section and the Important story (2nd), both from `naye` only.

## Phase 56: guides 5.3.0 + 5.4.0 (reports, Checking, account)

| Website (guide) | App | Where |
|---|---|---|
| 5.3 §1 Create form `days` (Aaj / Kal / Parson / 3 din pehle, `earliest`, `hint`, `outside`) | **for entry phase** (entry forms locked by the owner; not built) | — |
| 5.3 §2 Jaanch = Save old-day line (`errors[0]`) | **for entry phase** (not built) | — |
| 5.3 §3 `above` column (Wallet ledger `name` over `narration`) | D-45: value bold, target small and muted below; the target is not drawn alone; one only → that one; equal → once | `src/report/above.ts`, `src/report/Rows.tsx` |
| 5.3 §4 Checking `late` | D-46: calm tag `late.text · <India time>` under the status badge; same tag in the entry sheet | `src/checking/LateTag.tsx`, `EntryCard.tsx`, `EntrySheet.tsx`, `src/format.ts` `indiaTime` |
| 5.4 §1 `POST /jobs/check`, `GET /jobs/{id}` | D-47: Check everything = a job, polled every 3 s, paused in the background, done/total liquid bar, result drawn as the old /check; failed → website line; 404 → "Dobara shuru karo"; 423 → failed line | `src/report/jobs.ts`, `src/report/CheckAllSheet.tsx`, `src/books/LiquidProgress.tsx` (`part`) |
| 5.4 §1 `POST /jobs/files/{report}/{fmt}?<filters>`, `GET /jobs/{id}/file` | D-47: direct file first; 409 / 413 / 504 / too slow → the job with the screen's filters → progress → file → share. No catalog field says "use the background route" (none in 5.4.x), so the switch is the direct call's answer | `src/report/Footer.tsx` (`FileButton` `job`), `src/report/files*.ts` (`fetchShare`) |
| 5.4 §2 `files` on the new 25 + every दिखाओ view | buttons appear from each entry's own `files` (no app change; checked live) | `src/report/Footer.tsx` |
| 5.4 §3 `either` | D-48: filter panel first with "Party type ya Party chuniye"; Apply without one → that line, no request; closed → gate card | `src/report/ReportScreen.tsx` (`EitherGate`), `src/filters/FilterPanel.tsx`, `src/filters/model.ts` |
| 5.4 §4 catalog `empty` | D-49: Home + All Reports show `empty.text` + `empty.fix` | `app/(shell)/(tabs)/home.tsx`, `app/(shell)/all-reports.tsx`, `src/ui/Empty.tsx` (`fix`) |
| 5.4 §5 Company Insights cards ↔ reports | nothing to do in the app (figures are the website's) | — |
| 5.4 §6 `/version.company` | D-50: company name on Home (everyone) and Profile; `closes_at` → rose "Company <din> ko band hogi" | `home.tsx`, `profile.tsx`, `src/pipeline.ts` |
| 5.4 §6 `POST /sign-out` | D-51: Sign out sends it first (8 s), then forgets code + phone; offline / refused stays silent; link-code phones keep Unlink | `app/(shell)/profile.tsx`, `src/account/close.ts` |
| 5.4 §6 `/account/close` (+ `/cancel`, `/requests`, `/approve`, `/decline`) | D-52: Settings → Account band karo; staff ask + Cancel; Owner warning + company code (W-36) + PIN + reason, open line + Cancel; Staff ki maang Approve / Decline with PIN; 403 lines as sent; website's own words | `app/(shell)/account.tsx`, `src/account/*` |
| 5.4 §7 Wallet ledger Rejected rows | D-53: credit / debit `null` drawn as the app's empty mark "—" (no app logic). The row's `_note` ("Rejected: ₹… cash wapas") is not a column and is not drawn (no guide rule for `_note`) | `src/report/Rows.tsx` |
| 5.4 §7 `/alive` 401 | D-54: the existing 60 s `/alive` → 401 → Darshan (verified live after sign-out and after a closed account) | `app/(shell)/_layout.tsx` |
| 5.5 §1 `naye.groups[].box` ("Naye reports" / "Aur kaam ki reports") | D-57a: Home Naye draws a new heading where `box` changes (the first box is the section's own title); groups without `box` draw as before | `src/home/Naye.tsx`, `src/content.ts` (`nayeOf`) |
| 5.5 §1 / §5 the 30 in "All reports" | D-57c: All Reports adds the `naye` groups after home + more (a report already listed is not listed twice), so local search finds 75 + 30 | `app/(shell)/all-reports.tsx` |
| 5.5 §3 direct file `409` "Tareekh ya site chhoti karke dobara" (Audit Trail > 10,000 lines) | D-57b: the line is shown under the button; only 413 / 504 / too slow go the background route | `src/report/fileRuns.ts` |
| 5.5 §3 Party Transactions `either` | D-48 as built, now with the real report; F-57-4: the panel opens after the screen's first commit (a real tap from Home / a story had closed it at once) | `src/report/ReportScreen.tsx` |
| D-33 / REQ-570 a report address the catalog does not list | F-57-1: "Yeh report abhi aapki list me nahi hai" (nothing asked); F-57-2: while the catalog is on its way the report waits (skeleton) instead of asking bare | `src/report/ReportScreen.tsx` |
| 01-PIPELINE §3 `_open` = `report` + `params` or `entry` + `path` | F-57-3: an `_open` with a website page path only (Category Kharch, W-44) is not a phone level; the row stays plain | `src/report/Rows.tsx` |
