# Phase 2 journeys — one drawing code for every report

Setup as Phase 1 (`phase1/journeys.md` header). ST7301 Owner unless said. Figures are random test data: compare screen vs pipeline JSON, never "is the amount sensible".

superseded: [JRN-13] — tiles now open the real report (see JRN-33). JRN-9 stays as written (now fully met).

- id: JRN-32
  steps: Open Home.
  expected: Order top → bottom: header (धर्म, "Step1 Owner", "Step One Test Co", date, profile bubble) → stories row → light-glass Checking strip (Light theme) → 2×3 grid → All reports → Books with chapters as small chips.
- id: JRN-33
  steps: Tap the grid tile "Company Report".
  expected: Report "Company Report (Current Status)" (pipeline name) opens: applied-filter chip "Site Filter: All Sites", the period line (e.g. "01 Apr 2026 to 13 Dec 2026"), a headline card, tiles in tone colours, the "All cards side by side" lines as cards, "Report check" at the bottom — same parts and order as guide-5/looks/current-status.jpg.
- id: JRN-34
  steps: In that report, compare 5 values on screen with GET /api/owner-app/v1/reports/current-status JSON.
  expected: Each on-screen value equals the JSON value formatted by its kind (e.g. -9564686.7 money2 → "-₹95,64,686.70"); null shows "—"; no extra total or label the JSON does not have.
- id: JRN-35
  steps: Tap a site line in "All cards side by side", then a tab tile on that site, then an entry; press Back three times.
  expected: Each tap opens the next level (Company → Site → Tab (entries) → Entry) with the breadcrumb highlighting the current level; the request uses exactly the `_open`/`open` params; Back returns level by level to the same scroll spot.
- id: JRN-36
  steps: Open the Bill tab.
  expected: Liquid tabs Bills · Supplier Challans · Kiraya · Trip · Fee · Outstanding Payables with Bills open showing the Bills Register; the bubble (faint red hint) slides when another tab is tapped and that register opens.
- id: JRN-37
  steps: In Bills Register scroll to the end of the first 100 rows; type a party name in the search box.
  expected: The next 100 rows load (offset=100) with only visible rows mounted; search reloads with q=…; totals at the top do not change while paging.
- id: JRN-38
  steps: In Bills Register tap "Recent First" twice.
  expected: The loaded rows reverse order on screen, then back; top numbers and the request do not change.
- id: JRN-39
  steps: In Bills Register tap Excel, then PDF.
  expected: "Ban raha hai..." then the share box with the file (name from Content-Disposition); after closing the share box the file is gone from the cache.
- id: JRN-40
  steps: Open the Payment tab, then its "Bank Book" sub-tab.
  expected: Liquid tabs Payments · Bank Book · Govt Receipts · Other Income · Outstanding Receivables; Bank Book first shows "Select Bank" (required) — picking a bank from the searchable list opens the Bank Book for it.
- id: JRN-41
  steps: In the required-filter picker type 2 letters, then tap "Show more".
  expected: The list reloads from /lists/{list}?search=… (50 at a time); "Show more" appends the next 50 (after=next); picking closes the picker.
- id: JRN-42
  steps: Open Bank Book (multi-table), page one of its tables.
  expected: The request carries table=<name>&offset=100 and only that table grows.
- id: JRN-43
  steps: Open Global history (from All reports) and scroll to the end twice.
  expected: More rows load using before_time + before_id from the previous page; no duplicates.
- id: JRN-44
  steps: On Company Report tap "Report check"; on a report whose check has nothing_to_compare (e.g. Loan Aggregate Report) tap it too.
  expected: First shows "OK" or each check line with both numbers; the empty one shows "Milane ko kuch nahi" in grey, never "OK".
- id: JRN-45
  steps: Intercept a report call with 403 {"detail":"This report is not in your access."}, then 400 {"detail":"Bad filter"}, then 502.
  expected: 403 → that line, no button; 400 → "Bad filter"; 502 → "This report could not be read" + "Try again" which retries.
- id: JRN-46
  steps: Intercept a report answer adding an unknown block {"type":"sparkle"} between known blocks.
  expected: Known blocks render; the unknown one is skipped; no error.
- id: JRN-47
  steps: Open a tile marked lock:true (if present) and a role:"info" tile (e.g. "Advance to Supplier (sirf jaankari)").
  expected: Lock tile shows a small lock and does nothing on tap; info tile is muted.
- id: JRN-48
  steps: Sign in as the Site Supervisor (9111107302) on a second linked phone; open Bill and Payment tabs and the grid.
  expected: Only reports available to him appear (company-wide ones like Company Insights absent); sub-tabs not available are left out; a forced call to a hidden report shows its 403 line.
- id: JRN-49
  steps: Open every report in /catalog with default filters (pick the first value for required ones).
  expected: Every one renders or shows the pipeline's own line; 0 crashes, 0 blank screens.
- id: JRN-50
  steps: Open a report, go to background > 2 min (or 451), come back and sign in again.
  expected: Darshan first; after sign-in the report data is not shown from memory (fresh call); no exported file remains in the cache.
- id: JRN-51
  steps: Look at Home, Bills Register, Company Report, Bank Book, Settings and "+" sheet in Light and Dark at 390×844.
  expected: Polish list applied (light Checking strip, livelier grid tiles, visible-but-faint red hint, 2-line story labels, chapter chips, 2-column "+" sheet, calm Unlink in Dark); report lines read like the guide's App look cards; nothing clipped. (human)
- id: JRN-52
  steps: Run `git status` in /app.
  expected: Only /app/mobile, /app/memory/product, /app/memory/test_credentials.md, /app/.emergent and untracked test reports differ from HEAD; the boot-changed website files are restored.
