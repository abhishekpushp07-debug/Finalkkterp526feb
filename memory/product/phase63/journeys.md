# Phase 63 journeys — Create foundation

- id: JRN-900
  steps: Owner (ST7301) taps "+".
  expected: Entry rows listed from GET /create (names exactly as website, e.g. "Daily Kharch", "Payment", "Individual Bill") above masters rows; masters rows still open as before.
- id: JRN-901
  steps: Person whose GET /create types[] is empty taps "+".
  expected: No entry rows; masters rows (if any) unchanged.
- id: JRN-902
  steps: Owner opens Daily Kharch.
  expected: Boxes in website order: Kiske wallet se, Naam, Site, Kharch category, Rakam, Tareekh, Remarks; wallet list from options/wallets; Save disabled.
- id: JRN-903
  steps: Daily Kharch: leave Remarks empty, tap Jaanch.
  expected: Website error text shown; Save stays disabled; nothing saved on website.
- id: JRN-904
  steps: Daily Kharch filled fully on ST7301, Jaanch, then Save.
  expected: Jaanch preview shows website figures unchanged; Save shows website message + entry number; the entry exists once on website, Unchecked in Checking, history "App se".
- id: JRN-905
  steps: After Jaanch ok, change Rakam.
  expected: Save disabled again until Jaanch re-run.
- id: JRN-906
  steps: Double-tap Save; and separately force network drop on first Save then retry.
  expected: Exactly one entry on website in each case (same Idempotency-Key reused).
- id: JRN-907
  steps: Payment: choose payment type.
  expected: Party type filled from the option's party_type; boxes appear/hide per `when` (e.g. lender → Loan + Principal; payment_kind payment_tds → Paid to party, TDS, challan no).
- id: JRN-908
  steps: Payment saved on WA2606 (party payment from bank, small amount).
  expected: One entry, website number shown, Unchecked on website; hidden boxes not sent.
- id: JRN-909
  steps: Individual Bill: choose bill type, site, party, add 2 lines (item from options/items with party_id+site_id), Jaanch.
  expected: Party type follows bill type; lines editable/removable; preview totals are website's; Retention/TDS boxes only for labour/labour_contractor/subcontractor.
- id: JRN-910
  steps: Bill whose supplier invoice no matches an existing one → Jaanch.
  expected: Warning message + matches shown; "Phir bhi save" re-runs Jaanch with confirm_duplicate true, then Save allowed.
- id: JRN-911
  steps: Save succeeds, then open "+" → same type again.
  expected: Fresh empty form with a new save key (a second save creates a second, separate entry).
- id: JRN-912
  steps: Checker / Supervisor (ST7301) opens "+".
  expected: Only types the website lists for that person; a refused create call shows the website's line.
- id: JRN-913
  steps: Fill some boxes, press Back.
  expected: "Form chhod dein?" asked; Cancel keeps values; confirm leaves. (interpreted)
- id: JRN-914
  steps: Regression: Home, reports, Checking, pins, masters "+" rows.
  expected: All unchanged from phase 62.
