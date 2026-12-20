# Website reply to WEBSITE-FINAL (20 Dec 2026) — verbatim summary from owner

Preview website only (production needs website deploy). Guide 5.6.0, all new fields optional. Full per-item answer: guide ZIP file `20-JAWAB-5.6.md` (GET /api/owner-app-links/guide). No company entries changed; only names, notes, columns, phone markers. Writes/tests only ST7301, WA2606; FU1750, JO2026, LO2600 read-only.

1) New answer fields
- as_of: top of every report answer, IST e.g. "2026-12-20T14:05:09+05:30" → show "Abhi ka · <time>".
- hero: true → tables `columns[i].hero`, tiles `items[i].hero`. 148 of 149 (194 markers). Not: Site Performance "company net profit" tile (doesn't exist). No hero → app keeps own rule.
- open: 60/60. Tile `items[i].open`; whole table `block.open` (every line opens same report, no line filter). Shape {report, title, params}; params date_from/date_to only ISO dates; site/sites only if target takes them. No open if site-filtered and target can't take site, or person lacks right. Never open: null.

2) NC answers
- NC-1/2 both right; new column "Opening added" (period_opening_introduced) in Loans & FD positions: Opening + Opening added + Drawn − Repaid = Outstanding per line.
- NC-3 Closing = amount + side ("Cr — They Owe"), unchanged.
- NC-4/10 both right, different basis: Total Party Dues = per-party net (own advance deducted) + challans received but unbilled; Party Summary/Credit Analysis = gross bill-wise payable, advance separate, no unbilled challans. S1 Supplier 33,299.62 = bill 5,172.80 + challan 28,626.82 − paid 500.
- NC-5 Loan Register right; Loan & Interest tiles = this page's loans only; tile names end "· this page".
- NC-6 Register = funded principal; Company Insights = recorded principal incl. record-only FDs; label "Active Fixed Deposits (N FDs) · recorded principal".
- NC-7 Baaki = value − gross billed to date; labels "Baaki (kimat − ab tak gross bill)", contractor page "Baaki (kimat − gross bill)".
- NC-9 Register = withheld on this period's bills; Credit Analysis = all-history closing.
- NC-12 tile "Entries value (in + out)" = movement sum, not stock value.
- NC-13/14 right; NC-14 columns exclude TDS, "total due" includes.
- NC-15 cost tiles added "Staff advance (diya − wapsi)", "Site transfer kharcha", "PC"; tiles sum = Total cost.
- NC-16/22 ₹400 salary went to opening arrears; arrears 2,100 − 400 = 1,700; Site Cost Summary tiles "Paid (payslips)", "Due (payslips; arrears not here)".
- NC-17 ₹1,200 = 5 Individuals' advance not in Salary; new tile "Advance (Individuals not in Salary)".
- NC-18 fixed: arrears counted once; opening + arrears + entitlement − paid = closing per line and Total.
- NC-19 3 salary staff linked to one Individual; each due 18,000 right; party view sums 54,000. Future links need name+phone match.
- NC-20 Pending 1,90,190 − excess 300 = 1,89,890; show Pending and Excess together.
- NC-23 right; label "Value to bill (bill-correction wale alag)".

3) Supplier advance — owner rule (20 Dec): never an expense; not in Total cost. expense.summary new tile "Supplier advance (total me nahi)" (ST7301 ₹1,90,453); new table "Supplier advance — total me nahi (bill aane par kharcha banega)" columns Date, Ref/doc no., Party, Site, Advance baaki, Din se pending (age_days), Checking; oldest first; website shows >30 days red; no sum of days. Tile "Supplier advance 30+ din purana" (hidden when 0). App shows it like its own separate tab/section marked "total me nahi".

4) P items — done: P-3 (warnings[] light, warning = stop + "phir bhi save"), P-16 "Biggest 5% (entries)", P-19 as_of, P-23 *_count is count not ₹, P-25 margin null when revenue 0, P-26 hero. Confirmed: P-7 {"master":{key,id}}, {"checking":{module,id}}; P-12 empty footer ok; P-18 _note last line of facts sheet; P-22 period once in header. Next (website): P-2, P-4, P-6, P-8, P-13 (page.total). Not now: P-1, P-5, P-9, P-10, P-11, P-14, P-15, P-17, P-20, P-21, P-24.

5) Request to app: on ST7301 and WA2606 re-run Check everything and cross-report comparison with new labels/columns; use hero/open where present else own rule; send any new difference as an NC list.

Still open: 602.
