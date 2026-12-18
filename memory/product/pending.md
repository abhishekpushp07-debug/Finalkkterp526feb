# Pending for the owner / website team (app agent never edits the website)

## Owner decisions taken by the CTO (confirm any time)
- D-1 Grid tile "order reports" read as **Audit Reports** (audit-book).
- D-2 "+" bubble in this release = masters quick-add; the 13 entry forms join after the owner Accepts Guide Phase 0 + 1.
- D-3 Checking decisions (Check / Flag / Reject) are in the app per guide README §148 + 05-APP-RULES rule 9 + 01-PIPELINE §13; page 035's "sirf website par" read as the read-only Checking report.
- D-4 Checking Dashboard "All Pending" = status=unchecked (3,306); Home strip + tab badge = /checking?limit=1 total (4,323).
- D-5 Checking filter "Purani: check nahi hui" (legacy) left out of the app panel: `checking.waiting` ignores it, so a toggle would change nothing.
- D-6 No website copy runs in this project (owner rule 2026-12-13); live checks wait for the owner's preview.

## Website findings (from app testing on the preview test website, 2026-12-13)
- W-1 `/version` has no company name; non-owners see only their own name on Home.
- W-2 register.bills / challans / payments / other-income / outstanding.payables: `page.search` is present but `q` is refused (400 "Unknown filter for this report: q"); the app hides their table search box.
- W-3 quick.people.transactions answers 400 "Select a party type or up to 200 parties…" but its filter is not marked `required` in /catalog.
- W-4 current-status.entries rows have no `_open`, so the Entry level is unreachable from Company Report.
- W-5 Company Report → Site → "Bill Value" tile `open` has no site param → next level shows the company-wide figure.
- W-6 Salary payment / other income Checking facts come as text → raw timestamps / unformatted amounts on screen (kind missing).
- W-7 Checking search does not match entry numbers (search=OI00071 returned 1,652).
- W-8 Some Checking type lists look capped (Bill 500 vs chip 542; several types stop at exactly 200).
- W-9 Salary slip Checking cards have `amount: null` → "—".
- W-10 The preview test website sleeps when its tab is closed; live checks only run while it is open.
- W-11 Checking `types` chip counts ignore site / date filters.
- W-12 Checking entry facts Created at / Updated at / Last opened at come as raw ISO text.
- W-13 The Checker gets 403 on `/lists/sites` and `/reports/checking`, so his Checking filter has only From / To (no Sites row).
- W-14 P2 Deal Summary answer `title` is the party name ("TEST P9 P2 Supplier") — app shows `title` as given; confirm the server intends it.
- D-7 Story report cards show the catalog `about` line (catalog has no `tagline`).
- D-8 After Darshan, sign-in always lands on Home (never restores a deep screen) — security first.
- W-15 Book compare refusal arrives as "This report could not be read: Comparison needs a From and a To date" (server wording).
- W-16 Tile label "Total expense excl suppl" arrives already cut short from the server.
- D-9 Book chapter order uses up / down arrows (≥ 44 px), not drag — reliable on cheap Android.
- D-13 Master `*_id` fields map to the global list / master holding those rows (sites, parties, party types, item categories, Units, Projects, HSN, parent = same master) — see /app/mobile/MAPPING.md; party bank add form uses the website PartyBank fields.
- W-17 Site Supervisor lacks `masters.site_party_mapping.view` on ST7301 → "only his sites" for Site ↔ Party links not provable until the website gives that right.
- W-18 Empty-name master refusal is just "Field required" (no field name).
- W-19 Unit type and Relationship have no choices in /masters → typed by hand.
- T-1 Test rows left on ST7301 (website gives no delete): Items "TEST APP 0747", "TEST APP 0747b" (Band), "TEST APP 0744" (Chalu); bank account "TEST APP 0752" on party "TEST A1 2391ce".
- D-10 Package name com.dharm.darshan (permanent on Play Store).
- T-2 Tester rows on ST7301: Item "TEST E2E 0802" (and one bank account) — website gives no delete for them.
- W-20 Category Kharch entry row opens `/roznamcha/ledger/<id>` → 404.
- W-21 Wallet ledger and Staff ledger answer 400 on their own defaults (`/check` ok=false); the Checker gets 400 instead of 403 there.
- S-1 Store screenshots in /app/mobile/store show "Step One Test Co" — retake on a demo company before any public listing.
- S-2 Play policy: a listing must describe the app truthfully (hidden features can be refused). Recommended: release on Internal / Closed testing (invite-only) for the owner's people.
- W-22 Salary slip photos link answers 400 (app hides the strip there).
- D-14 Checking counts: Home strip 4,322 (= /checking total, incl. flagged) vs Dashboard All Pending 3,303 (unchecked). Phase 10 shows both on the dashboard header so the difference is clear.
- T-3 (closed 14:35 UTC 2026-12-13) One ST7301 Owner phone linked ~13:03 UTC was left linked while the preview slept; unlinked on wake (phones: []).
- H-1 Real-phone checks for the owner: recents shows Darshan; key in Keystore; blur on Android 12+; cold start < 1.5 s; Android Back on Home → background; share box + no leftover files; smooth scroll on a mid phone.
- D-15..D-23 Phase 26 "Sign in like the website" approved by owner 2026-12-13 (Darshan stays; quick PIN; remembered code + phone in Keystore; Sign out; brand file).
- W-23 Google Play rule: apps that create accounts must offer account deletion — website needs a delete-account request address (needed before any public ContractPe listing).
- V-1 Owner vision: (1) personal धर्म app + website with all features; (2) startup ERP "ContractPe" on Play Store + website, sign-up both ways; (3) ContractPe opens directly, no Darshan, own name. Plan: finish धर्म here; ContractPe in a NEW E3 project importing this GitHub repo + guide, switching src/brand.ts (separate package / signing key / listing).
- W-23 (Phase 11) Checker's /catalog on ST7301 has the level `current-status.fdbg` (200 for him) but not its parent `current-status` (403) — so nothing in the app (or website card) leads him there. Right set to decide on the website.
- W-24 (Phase 11) Guide gap: answers carry block fields 01-PIPELINE.md's block table does not list — tiles block `open` / `role` / `note` (Current Status FD / BG block; the app now draws them, fix F-1), table `heat` (always [] so far) and tile / headline `was` (always null so far). Please document what `heat` and `was` mean before any report fills them.
- W-25 (Phase 11) While other testers write on ST7301, reads sometimes answer 409 "Company data changed during this read. Retry for a consistent result." and 423 on paged tables; figures move between two reads (seen in Report check lines). The app follows the guide: 423 is waited and asked again; the 409 read line (not in the guide's 409 list) is shown as the website wrote it with Try again. Please add this read-409 to 01-PIPELINE.md §errors (or retry it inside the pipeline). Noted also so number drift between two reads is not taken as an app fault.
- W-26 (Phase 26) Google Play rule for apps that create accounts: the धर्म app now offers "New company" and "Join company" sign-up, so before any public listing the website must give an in-app account deletion request (an address the app can call or open, plus a web page). Until then the app has no delete-account entry. (Same need as the earlier ContractPe W-23 line.)
- W-27 (Phase 19, app check on the recorded answers) `quick.people.transactions` (Party Transactions): the catalog marks no filter required, but the default ask answers **400** "This report could not be read: Select a party type or up to 200 parties for one register". So the app opens it, and the first thing the owner sees is that line (the app shows it as sent, correct by the rules). Website: either mark the need in the catalog (for example `required` on Party Type, or a "one of party_types / parties" rule), so the app shows its "choose first" gate, or answer the default with a choice prompt instead of a 400.
- W-28 (5.1.0, info) None of the 28 दिखाओ views lists `files` (all `files: []`); e.g. Supplier Challan Register has Excel / PDF, its view Challan-Bill Mismatch has none, so the files row goes away when that view is chosen (the app follows the view, D-32). Confirm this is intended. Seen 2026-12-16 (Phase 37).
- W-29 (5.1.0, info) With only the first 50 sent, the ST7301 Checker's catalog went from 31 to 7 reports and the Site Supervisor's from 4 to 0 (`GET /check` → `nothing_to_check: true`; the app shows "Aapke liye abhi koi report nahi"). Confirm the Supervisor really should see no report. Seen 2026-12-16 (Phase 37).
- W-30 (5.2.0, info) No live `naye` line carries `form_of` for the ST7301 Owner or Checker (Supervisor has no `naye`), so a view shown alone could only be proved with an intercepted catalog (JRN-384). A test person with a `form_of` line (e.g. Labour Register staff, 15-CHANGES-5.2 §3) would let it run live. Seen 2026-12-16 (Phase 38).
- W-29 update (5.2.0): the Checker now has 15 reports (was 7 under 5.1.0); the Site Supervisor still has 0 (no `naye`, `nothing_to_check`).

## W-31 (Phase 22, 2026-12-16, info): Checker's Salary Register has no "Salary payments" table
- Live: `GET /reports/register.salary` as ST7301 Step Checker answers 200 with tiles and payslips, but without the "Salary payments (352)" table (ref, date, party, site, type, amount, checking) that the Owner gets for the same ask. The report is in the Checker's catalog.
- The app draws what is sent, so this is not an app issue. Please confirm this is the intended right; if so, a `note` on the block would tell the Checker why the table is missing.
- Also open: WA2606 "WK Checker" has no PIN listed for app testing (test_credentials, धर्म section), so the WA2606 roles pocket (Phase 22 pocket 15) stays live pending. No PIN was guessed.

## W-32 (Phase 23, 2026-12-16): numbers that differ on the website between a report and what it opens
Live ST7301 Owner, default period 01 Apr–16 Dec 2026. The website now answers guide 5.3.0; the app accepts it under D-41 (newer minor). The app draws each figure exactly as sent, so none of these are app issues.
- Company Insights tiles against the report each one opens:
  - "Concurrent Supplier Report (133 suppliers)" opens `company-insights.suppliers`, which lists **87 suppliers**.
  - "Total Supplier Bills (excl. Transfer)" is ₹77,90,016.09, but the opened supplier report's Bill Value is **₹77,93,931.09** (₹3,915.00 more).
  - "Concurrent Party (Except Suppliers) (824 parties)" opens a report with 10 party types and "605 individuals". Please confirm 824 is the right count.
  - "Active Loans (30 Loans)" is ₹49,000.00, but the opened Loan Aggregate shows Outstanding **₹33,600.00**. The 30 loans match. The ask also carries `no=44`.
- Same label, different split across report views: `quick.company.cashflow` shows Opening ₹46,300 + Opening added ₹4,200, while `full.financial.cash-flow` shows Opening ₹0 + Opening added ₹50,500. Both add up to ₹50,500. Please confirm the two labels are meant to differ.
- Money values arrive unrounded, for example 6265929.030000002 (Outstanding Payables "Total pending") and 16833944.510000005 (Concurrent Party "Bill Value"). The app shows 2 decimals (REQ-66), so the screens are correct. Please round at source.
- For reference, the website's own `/check` found 0 failures: ST7301 Owner 1,389 checks, Checker 40, WA2606 1,357, TE3200 732.

## W-33 (Phase 55, 2026-12-16, recorded answers): `other_income` Checking facts are all `kind: "text"`
- `GET /checking/other_income/{id}`: every fact comes with `kind: "text"`, including dates ("Income date" 2026-12-13), amounts ("Cash amount" 150) and timestamps ("Created at" 2026-12-13T18:32:11.979555+00:00).
- Bills send `date` / `money2` / `datetime` for the same kinds of fact.
- The app shows each fact exactly as sent, so the Other income sheet reads raw. Please send the real kinds for this module.

## W-34 (Phase 56, 2026-12-16, info): no phone report carries `either`; Party Transactions is not in the phone catalog
- 17-CHANGES-5.4 §3 names Party Transactions (`quick.people.transactions`) with `either: ["party_types", "parties"]`. In the live 5.4.x `/catalog` (ST7301 Owner) every entry has `either: []` and `quick.people.transactions` is not listed (02-REPORTS marks it "phone: baad me").
- `GET /reports/quick.people.transactions` answers 400 "Party Type ya Parties: choose first (…)" without a party and 200 with one, so the rule itself is live.
- The app's `either` gate (D-48) is built and checked on a labelled fixture; JRN-564 stays **live pending** until a phone report carries `either`.

## W-35 (Phase 56, 2026-12-16, seen once): first Check everything job stalled at 9 / 109, then `failed`
- The first `POST /jobs/check` of the window (ST7301 Owner, from the app) stayed at `done` 9 of 109 for about a minute and then answered `failed` with "Server beech me ruk gaya, kaam poora nahi hua. Dobara shuru kijiye." The app drew that line with Try again (as it should).
- Every later run (app and curl) finished `done` 109 / 109 in about 27 s. Worth a look at what stops the first job after a quiet period.

## W-36 (Phase 56, 2026-12-16): Owner company close needs `company_code`, not in the guide
- 17-CHANGES-5.4 §6 documents `POST /account/close` as `{"pin", "reason"}`. For an Owner the website refuses that body: "Company code galat hai. Pakka karne ke liye apni company ka code likhiye." Its own Settings → Account page sends `company_code` too (typed by the Owner, must equal the company code).
- The app now does the same (a "Pakka karne ke liye company code likhiye" box on the Owner form). Please add `company_code` to the guide.

## W-37 (Phase 56, 2026-12-16, info): website answers guide 5.4.1 with no 5.4.1 notes
- From about 20:45 UTC the website answers `guide_version` 5.4.1; the downloaded guide is 5.4.0 (no 18-CHANGES or CHANGELOG line for 5.4.1). The app treats it as a same-major newer patch (works; Settings info dot). Please send the 5.4.1 notes if anything changed for the phone.

## W-38 (Phase 25, 2026-12-17, live): Salary Register's second table pages back to offset 0
- `GET /reports/register.salary` has two tables. "Every payslip (575)" carries `page.table: "salary_slips"` and pages fine. "Salary payments (352)" has a `page` **without `table`** (`offset 0, limit 100, more: true`).
- The only ask that page allows, `?offset=100`, answers the whole report again with both tables at offset 0. So rows 101–352 of Salary payments cannot be reached on the phone. Before the fix the app repeated the same 100 rows 20 times while scrolling.
- App fix F-25-1: a page that does not move forward is not appended; the table stops and says "Website ne aage ki rows nahi bheji: 100 of 352 dikh rahi hain." Please send `page.table` (for example `salary_payments`) for the second table, like the first.

## W-39 (Phase 25, 2026-12-17, live): Checking "All Pending" per type stops at 500
- `GET /checking?type=bills&status=unchecked` answers `total: 500` and page 21 is empty, while the chip count (`types[].count`) and `?type=bills` say **547** (0 flagged). Payments: 1,473 by count, 500 unchecked + 4 flagged by status. Bills 501–547 cannot be reached with the type chip on.
- Info: `page=0` and `limit=500` now answer 200; the guide (08-CHANGES-4.1) says 400. The app only sends page ≥ 1 and limit 25, so nothing changes for the phone.

## W-40 (Phase 25, 2026-12-17, live, info): Salary slip / Salary TDS deposit entries give a photos address that refuses
- `GET /checking/salary_slips/{id}` and `/checking/salary_tds_deposits/{id}` send `photos: "/checking/…/photos"`, which answers 400 "Photos cannot be attached to this kind of entry". The app hides the photo strip on that answer (calm). Please send `photos: null` for kinds that cannot have photos.

## W-32 update (Phase 25, 2026-12-17, live): 3 Company Insights cards still differ from the report they open
- Still open under 5.4.1: "Concurrent Supplier Report (133 suppliers)" opens a report of 87 suppliers; "Concurrent Party (Except Suppliers) (824 parties)" opens 605 individuals; "Total Supplier Bills (excl. Transfer)" ₹77,90,016.09 does not appear in the report it opens. The other 21 drill tiles match. 185 shared view labels: 165 equal, 20 different scopes as before.

## W-35 update (Phase 25, 2026-12-17, live): Check everything ×3, no stall
- Three app runs: each ended done 109 / 109 in 41–47 s. The first run had 10 s in the background with no poll while away.

## W-41 (Phase 25, 2026-12-17, info): the preview went to sleep at about 07:44 UTC during the live window
- `/api/owner-app/v1/version` answered the plain "404 page not found" (preview asleep), although the window was meant to stay awake. What was not finished live is marked `live pending` in SIGN-OFF.md.

## W-42 (Phase 25, 2026-12-17, live, seen once): a file job stayed `running` 0 / 0, then `failed` after 3 minutes
- `POST /jobs/files/register.payments/pdf` at 08:33:18 UTC stayed `running` (done 0, total 0, `seen_at` not moving) and ended `failed` with "Server beech me ruk gaya, kaam poora nahi hua. Dobara shuru kijiye." The app kept polling every 3 s and would show that line.
- The same job finished in about 3 s before and after (158,624-byte PDF). Like W-35, worth a look at what stops a job now and then.
- Info: every `job` answer also carries `reach` with the person's full permission key list (270 keys for the Owner). The app does not use it; please leave it out of the phone answer.

## W-43 (Phase 25, 2026-12-17, info): answers switch between guide 5.4.1 and 5.4.2
- Between 08:41 and 08:44 UTC, 26 Owner answers (and 3 of Checker / Supervisor) carried `guide_version: "5.4.2"`, while `/version` and the other answers kept saying 5.4.1 (08:47). Two website builds seem to be answering at once. The app takes both as same-major newer patches (it works; Settings shows the small dot). Please send the 5.4.1 / 5.4.2 notes if anything changed for the phone.

## W-44 (Phase 57, 2026-12-17, live, guide 5.5.0): Category Kharch rows open a website page, not a phone level
- `GET /reports/category-kharch`, table "Payment (wallet se individual ko; total me nahi)" (66 rows): every row has `_open: {"path": "/roznamcha/ledger/<wallet>?entry=<id>&date=…", "title": "RZ00267/2026-27"}`, with no `entry` and no `report`. On the phone pipeline that path answers 404.
- 01-PIPELINE §3 knows two opens: `report` + `params` (a level) or `entry` + `path` (an entry card). App fix F-57-3: such a row stays a plain row (no tap into an error). Please send `entry: {module, id}` with the phone's `/entries/…` path, or no `_open`.

## W-45 (Phase 57, 2026-12-17, info): the 30 come in the website's own order, not website-batch-30.md's
- `naye.groups` (box "Aur kaam ki reports") puts Inventory Transactions Register (#7 in the list) in the Stock group (#97), so Staff Salary Ledger / Staff Salary & Advance move up by one. The app follows `naye.groups` as sent. Nothing to fix unless the list order was wanted.

## W-46 (Phase 57, 2026-12-17, live, check): what matched in the 5.5.0 release
- Catalog 125 entries with 105 top reports; all 30 + 8 दिखाओ roop answer 200 (Party Transactions after `party_types` / `parties`, 400 before, as documented).
- `/check`: 33 OK and 5 with nothing to compare (pc.site-wise, pc.officer-wise, pc.summary, Progress Tracking, Daily Progress) = 18-CHANGES-5.5 §4. Files: 74 / 76 made; Audit Trail Excel / PDF = 409 by design.
- Checker: 4 in his catalog (Staff Salary Ledger, Site-wise CTC + its 2 roop), 200; 34 others 403. Site Supervisor: empty catalog, 38 × 403.
- Check everything: 147 / 147 (109 + 38), 43–50 s, 3 runs. W-20 (Category Kharch 404) is fixed.

## W-47 (Phase 57, 2026-12-17, live, guide 5.5.0): four new दिखाओ roop have the same name as their report
- Stock Movement → `full.inventory.movement-summary` "Stock Movement"; Consumption Analysis → `full.inventory.consumption-analysis` "Consumption Analysis"; Dead Stock → `full.inventory.dead-stock` "Dead Stock"; Audit Trail → `full.operations.audit-trail` "Audit Trail".
- The दिखाओ row then shows two equal chips (screenshot `reports-check/inventory.dead-stock.png`). The app takes names from the website only. Please give the roop its own name (for example "Dead Stock (Full)" / "Audit Trail · Full Reports").

## W-48 (Phase 61, 2026-12-18, live, guide 5.5.1): what matched in 5.5.1 (W-44 and W-47 fixed)
- `GET /version` → `guide_version: "5.5.1"` for Owner, Checker and Site Supervisor. Catalog: same 125 entries; only changes = the 4 roop names (W-47 fixed), `form_of` on all 42 roop, and the 13 Full Reports' filters exactly as 18-CHANGES-5.5 §6.4 (8 lose boxes, 5 were already right). No report added or removed.
- Category Kharch (W-44 fixed): ST7301 has only Wallet Spend lines (66, all `report: wallet-ledger` + `wallet`, `date_from` = `date_to` = the line's day); WA2606 (Apr 2020 → today) has 42 Daily Kharch lines with `entry: {module: "expenses", id}` + `/entries/expenses/{id}` and 77 Wallet Spend lines. No website-page-only `_open` left. A reversal line (REV00040) opens the original entry (EXP00039), as the website.
- Check everything (ST7301 Owner): 147 / 147 in 32 s, `ok: true`; the lines with `ok: false` are all `nothing_to_compare` (no data), every check line inside them `ok`.

## W-49 (Phase 61, 2026-12-18, live, guide 5.5.1, small): a day's wallet ledger does not say which day
- `GET /reports/wallet-ledger?wallet=…&date_from=2026-12-08&date_to=2026-12-08` (the open of a Category Kharch Wallet Spend line) answers only that day's rows (30, all 2026-12-08) but `applied.period` is `null` and `applied.filters` lists only Wallet. The phone therefore shows "Wallet ledger · WK Staff Wallet" with no date line, and the person cannot see that this is one day, not the whole ledger. Please echo the range in `applied.period` (like other dated reports: `{"kind": "range", "from", "to", "text"}`), or add the dates to `applied.filters`.


## W-50 (Phase 61, 2026-12-18, live, guide 5.5.1, small): a reversal line's open carries the reversal's title
- WA2606 Category Kharch, Har entry: `REV00040/2026-27` (−₹7) has `_open: {entry: {module: "expenses", id: a67e23f3…}, path: "/entries/expenses/a67e23f3…", title: "REV00040/2026-27"}`. That entry is the original, **EXP00039/2026-27** (its facts say "Entry no EXP00039/2026-27"; it carries the `reversal_date` edit). The phone shows the title it is given, so the screen reads "REV00040/2026-27" above an entry whose number is EXP00039. Opening the original is right (as the website); please send the original's number as `title` (or "EXP00039/2026-27 · REV00040") so the two match. Screenshot `reports-check/p61-kharch-reversal.png`.

## W-51 (Phase 61, 2026-12-18) — the preview moved to guide 5.6.0 during the live window
- Asleep ~06:05–06:15 UTC, then (seen 07:35) `/version`, `/owner-app-links` answer `guide_version: "5.6.0"`. The app is on 5.5.1 (Phase 61), so Settings shows the "newer guide" line by design. Harness/live-check results after 06:15 may have been on 5.6.0; nothing differed. Needs: the 5.6.0 guide ZIP and a Phase 62 to adapt.
- Seen transiently in the same window: one 500 on `/reports/full.parties.credit-analysis?table=parties&offset=500` (200 on re-ask) and one 404 on `/check/full.parties.credit-analysis` (200 on re-ask).

## W-52 (Phase 61b, 2026-12-18): the website says "Version 5.5.1 hi rakha hai", but the live preview answers 5.6.0
- `/version` at 07:36 and 08:07 UTC, for Owner, Checker and Supervisor: `guide_version: "5.6.0"`. The guide ZIP was 503 at 07:36 ("missing guide-5/DHARM-GUIDE-5.6.pdf") and 200 at 07:54, as `dharm-app-guide-5.6.0`. That ZIP's `18-CHANGES-5.5.md §6` carries the corrected Site/From/Period text, and the live catalog matches it (22 Full Reports have all four boxes; payment-history also has Party; 7 have Site + To; Project Overview has only Site).
- The 5.6.0 app checklist (`19-CHANGES-5.6.md §5`) is waiting for the owner's decision. The app constant stays 5.5.1.
- Transient: one 502 on `/reports/full.financial.bank-reconciliation` (both with and without Site); 200 when asked again.

## W-53 (Phase 62, 2026-12-18, guide 5.6.0) — notes from building the 5.6 app items (live)
- Pins refusals: the website answers **400** for both the 8-limit ("Zyada se zyada 8 reports pin ho sakti hain.") and a report the person may not pin ("Yeh report pin nahi ho sakti (phone par nahi hai ya aapka haq nahi): <id>"). No 403 came back. The app shows whichever line the website sends (400 or 403).
- `GET /pins` and the `PUT /pins` answer are the bare `{most, reports}`; `catalog.pinned` has the same shape. Fine, as the guide says.
- Multi-site: `?site=a,b` and `?site=a%2Cb` get the same answer (Site Performance: total sites 2, text "S1 Site, Lock Test Site"). The app sends the plain comma.
- Full Reports have no row opens with one site, so the one-site drill-down was checked on Current Status (`sites`). Unchanged.
- Not tested: a site the person has no right to (the guide says 403). The Supervisor has no Full Reports, and the Owner has every site.

## Status 2026-12-18 (after website reply; website calls our W-49 "W-48")
- W-49 FIXED by website: single-day wallet ledger sends applied.period.text ("08 Dec 2026 (Tuesday)"); app shows it (iteration_21 passed).
- W-50 superseded by 5.6: reversal opens itself + "Asli entry" pill (iteration_20 passed).
- W-51 / W-52 closed: website confirms 5.6.0 is intended.
- W-53 open small: 8-limit and not-allowed pin both 400 (guide says 403 for not-allowed?); site without right (403) untested; transient 500/502 on credit-analysis / bank-reconciliation.
## W-54 (iteration_21, 2026-12-18): POST /api/auth/logout answered 404 from tester; website sessions used by tests were not ended server-side. Please confirm the correct sign-out path in the guide.

## Owner decisions 2026-12-18
- 602: leave as is (owner: "rhne do").
- Category Kharch Daily Kharch visibility: keep as is (no "sirf apne").
- Owner: no more back-and-forth; app collects ALL remaining website asks into one final list (WEBSITE-FINAL.md) sent once at the end.
