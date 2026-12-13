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
- T-3 One ST7301 Owner phone linked ~13:03 UTC 2026-12-13 left linked when the preview slept; builder unlinks it on wake (standing order).
- H-1 Real-phone checks for the owner: recents shows Darshan; key in Keystore; blur on Android 12+; cold start < 1.5 s; Android Back on Home → background; share box + no leftover files; smooth scroll on a mid phone.
