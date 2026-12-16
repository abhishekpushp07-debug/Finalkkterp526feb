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
