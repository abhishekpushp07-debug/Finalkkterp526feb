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
