# SitePe deep audit — 11 Dec 2026 (salary plan, Pocket 7)

Read-only audit of Preview, done after Pockets 1–6. Writes only in the test companies ST7301 / WA2606. Live was not touched.
Green = fine. Amber = works, should get better (Phase 2). Red = wrong money, data leak or data at risk (fixed now).

| Area | Rating | One line |
|---|---|---|
| Money correctness | GREEN (1 red fixed) | Current Status cards = their entries; the only unexplained change was a WP stock value that changed on every read — fixed |
| Data safety | GREEN / amber | Nothing on salary is hard-deleted; history kept; small race windows listed below |
| Who sees what | GREEN (4 routes fixed) | 485 cross-company asks, 0 leaks; 4 labour-register routes had no reviewed rule — fixed |
| Speed and load | GREEN / amber | 2,109 reads: median 5–7 ms, none slower than before; index size is large |
| Screen fit | GREEN / amber | All shared popups fit with Save in view; drill-downs open as full pages with Back |
| Code health | AMBER | New code is in small clean files; some old big files grew a little |
| Running cost | GREEN | No new paid service, no new night job, fewer repeat report calls |

## 1. Money correctness
- **Evidence:** `safety_net.py capture salary_p7` vs `post_v41` (taken before this phase), both test companies, every GET (1,479 + 630 requests).
  - ST7301: changes only where the salary tests put entries (Nov 2026 slips made by the new button, Rs 1 test payments, edits/cancels). Test company only.
  - WA2606: no money change except **WP report R1 (Stage-wise Stock Summary)**.
- **RED, fixed:** R1 valued stock at "the rate of whichever entry the database returned last", with no order, so the same report gave 2,842 one time and 24,172 another. Now oldest first, so the value always uses the latest entry's rate (`routers/work_programme_reports.py`). Two reads now give the same value.
- Current Status site trace (`/api/simple-reports/company/site-trace`): **every line matches its entries** in ST7301 and WA2606.
- Cancelled salary slips reuse the existing "rejected counts nowhere" rule (`counting()`), so they leave every total, due, ledger and export; all salary sums in reports go through it.
- Milaan (business vs Tally) shows the known rule gaps (staff advance, cash, interest); information only, nothing changed.
- **Not covered:** the 7 real companies were not re-read: signing in writes a session row there, and they are read-only for this work. Their last full check is in the earlier "all 9 companies card = rows" runs.

## 2. Data safety (backups, history, reversals)
- Salary: no slip or payment is deleted. Cancel = rejected with reason, history and audit line; Make again = a new slip, the old one stays.
- Every business write goes through the journalled database (preimage kept), so even the old hard deletes below can be recovered.
- Backup rows, command rows and audit rows were not touched.
- **Amber (Phase 2):**
  - A few old "remove" actions really delete a never-used record: staff with no slip, WP stages/material plans, roles, FD/BG drafts, a draft bill in sub-contract billing. Journalled, but "delete staff" writes no Global History line.
  - Make again / Cancel have a small double-click window: two Make again presses at the same second could make two live slips (no unique "one live slip per staff per month" index, because old data may already break it). The button is disabled while saving.
  - Preview shows "automatic backup was not made" — expected, night jobs run only on Live. Check on Live after publishing.

## 3. Who sees what (company, site, role)
- Cross-company sweep (`safety_net.py isolation salary_p7`): ST7301→WA2606 230 asks, WA2606→ST7301 255 asks, **0 leaks**.
- Route registry: 1,133 routes. **4 had no reviewed rule** (labour register: old-deals retire ×2, sub-contract deal names, deal ledgers). They failed closed (owner only), so staff with Labour Register rights got 403 in the bill and tile screens. **Fixed** in `route_policies.json` with the same rights as their sibling routes; the handlers keep their own Owner / bill-maker checks. Now 0 unreviewed.
- New salary routes (edit / cancel / make again / missing / make) have reviewed rules and check the slip's sites for site-limited users.
- Payee account: the full number, IFSC and bank only in the entry's own detail (View or Checking right); lists and the parties list show the last 4 digits; the payments list carries no payee field.

## 4. Speed and load
- 2,109 GET requests on the two test companies: median 5–7 ms server time; 3 over 1 s: phone-app check (3.1 s, it runs all 73 reports), CA Milaan (1.2 s). None slower than before this phase.
- Drill-downs now reuse figures seen in the same visit (memory only) and keep old figures while new ones load, so repeat opens send no blank screen.
- **Amber:** database indexes take 200 MB for 245 MB of data (676 indexes). Review unused indexes before many more companies join.

## 5. Screen fit (every popup and drill-down)
- Shared popup frame: 72 popups + 50 report popups + 2 confirm boxes. They fit the screen height and scroll inside; the Save / Cancel row stays in view (DialogFooter, or the popup's own last button row). Titles no longer run under the full-screen / close icons.
- 3 custom popups had no height limit (Outstanding Receivable entry, Wallet setup, WP config) — now fit and scroll.
- Drill-downs open as a full page with **‹ Back** (browser / phone Back closes only the top page): Insights + Salary KPI drill-downs (30 types), their row details, Total Dues row, position drill, Current Status summary, its field drill-down, site trace, FD/BG list, Baaki and Cumulative. One switch on each drill-down header turns its area (Insights and Salary / Current Status) back to the old popup.
- **Amber:** the legacy KPI detail popup and other report popups stay popups (they fit); Bank account form squeezes two fields side by side on a phone (old layout).

## 6. Code health (lean rules)
- All new files (salary_auto, salary_slip_edit, slip edit parts, drill-page parts, visit memory, payee card) have 0 lint findings and stay under the size rules.
- Existing big files grew a little: `routers/salary_v2.py` +102 lines (findings 49→46), `SalaryModulePage.js` +19, `CompanyReportPage.js` +10, `DrilldownShared.js` +29; no new findings in them. `party_banks.py` new functions typed (no new findings).
- **Amber:** the old big files keep many old findings (e.g. `routers/transactions.py` 156, `CompanyReportPage.js` 19). Split them when they are next touched.

## 7. Running cost
- No new paid service, no new key. Monthly slips run inside the existing 2:30 AM job (no new schedule); the morning mail line uses the existing mail.
- Visit memory cuts repeat report calls when a drill-down is reopened.

## Fix list
- Fixed now: WP R1 stock value (red); 4 unreviewed labour-register routes; 3 popups without a height limit.
- Phase 2 (amber): Global History line for deleting a never-used staff; one-live-slip-per-month guard after checking old data; index review; split the biggest files; Bank form layout on phone; legacy KPI detail popup as a full page.
