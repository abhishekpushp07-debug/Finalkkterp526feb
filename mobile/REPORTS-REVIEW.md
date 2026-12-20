# REPORTS-REVIEW

One section per review phase (70 Finance; 71–73 follow). Website owns every number; the app never fixes one.

## Finance (Phase 70)

Recorded answers (ST7301 owner, guide 5.6.0, website asleep), pictures light + dark 360×740 in `reports-check/review70/`. **Hero** = the first figure on the page (website headline, else the first tile, website order). **Card hero** = the figure each table line shows (rule: first money column, website order; the website sends no hero hint for columns). ✗ = the rule's pick is not what an owner reads first → listed in WEBSITE-FINAL “needs hero hint”, PRIORITY; the app keeps its rule (no business choice).

| # | Report | Hero shown | Why | Owner reads it first? | Card hero per table | Fixed (shared renderer) |
|---|---|---|---|---|---|---|
| 1 | `current-status` | tile “Recognised Income” | first tile in website order | partly: first tile is Recognised Income; the website's own headline Net Status comes after the Grand Total heading | All cards side by side → `status_value` ✓ | “N cards open aage” left (was centred); tile row figures one size |
| 2 | `total-party-dues` | tile “Total Dues · 630 parties” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Party types → `bill` ✗ wants `dues` | long title on 2 lines (was cut); tile labels up to 3 lines (were cut); tile row figures one size |
| 3 | `company-insights` | tile “Gross Govt Receipt” | first tile in website order | partly: a 67-card dashboard in the website's section order; Net Profit / Total Expense sit in later sections | — | tile labels up to 3 lines (were cut); tile row figures one size |
| 4 | `universal-report` | tile “Books” | first tile in website order | n/a: book maker: counts only, no money figure | Books → `chapters` ✓<br>Chapters → `—` ✓<br>Monthly books (kept) → `—` ✓ | tile row figures one size |
| 5 | `dues-advance-book` | tile “Kul Dues · humein dena hai” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Type-wise → `billed` ✗ wants `dues` | long fact under its label (was squeezed right); tile row figures one size |
| 6 | `bank-book` | tile “Closing balance” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Bank book — every entry with running b → `credit` ✗ wants `balance (or the amount moved: credit / debit)`<br>By bank (1) → `opening` ✗ wants `closing`<br>By entry type (12) → `credit` ✓ | tile row figures one size |
| 7 | `loan-interest` | tile “Interest earned (cost)” | first tile in website order | yes: the report is about interest: Interest earned first; Closing principal 3rd | Loans on this page (25) → `opening_principal` ✗ wants `closing_due` | long title on 2 lines (was cut); tile row figures one size |
| 8 | `register.loans` (view) | tile “Principal outstanding” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Loans as of the end date (30) → `approved_principal` ✗ wants `principal_outstanding`<br>Repayments in the period (minus rows = → `allocation_principal` ✗ wants `amount_total`<br>Drawdowns in the period (minus rows =  → `amount` ✓<br>Interest schedule (earned per period)  → `interest_due_final` ✓<br>Dated loan openings (9) → `amount` ✓ | tile labels up to 3 lines (were cut); tile row figures one size |
| 9 | `cash-day-book` | tile “Cash aaya” | first tile in website order | partly: a day book: Cash aaya first; Closing (wallets) is the 7th tile | Wallet-wise hisaab → `opening` ✗ wants `closing` | tile row figures one size |
| 10 | `audit-book` | tile “Money paid (in Audit)” | first tile in website order | yes: CA view: Money paid / received in Audit | In Audit → `total` ✓<br>Left out → `total` ✓ | tile row figures one size |
| 11 | `ledger` | — | no tiles / headline | yes: balance / closing / due / profit / total, as the website puts it first | — | long fact under its label (was squeezed right) |
| 12 | `lender-statements` | tile “Loans” | first tile in website order | no: the statement-status fact and the Loans count come before Closing owed | Loans → `opening` ✗ wants `closing` | long title on 2 lines (was cut); long fact under its label (was squeezed right); tile row figures one size |
| 13 | `register.fd-bg` | tile “FD principal (funded)” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Fixed deposits (128) → `recorded_principal` ✗ wants `funded_principal_remaining`<br>Bank guarantees (90) → `recorded_amount` ✗ wants `active_exposure`<br>FD releases / closures in the period ( → `principal_released` ✓<br>BG charges in the period (20) → `charge_amount` ✓ | tile row figures one size |
| 14 | `fdbg.fd-summary` | tile “FD principal (funded)” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Positions as of the end date (128) → `recorded_principal` ✗ wants `funded_principal_remaining`<br>FD releases / closures in the period ( → `principal_released` ✓ | period line fits (was cut); tile row figures one size |
| 15 | `fdbg.fd-ledger` (view) | tile “FD principal (funded)” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | FD releases / closures in the period ( → `principal_released` ✓<br>Positions as of the end date (128) → `recorded_principal` ✗ wants `funded_principal_remaining` | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 16 | `fdbg.fd-bg-linked` (view) | tile “Active BG exposure” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Which FD backs which BG (71) → `recorded_amount` ✗ wants `active_exposure` | period line fits (was cut); tile row figures one size |
| 17 | `fdbg.fd-maturity` | tile “FD principal (funded)” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Open FDs by maturity date (72) → `recorded_principal` ✗ wants `funded_principal_remaining`<br>FD releases / closures in the period ( → `principal_released` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 18 | `fdbg.bg-summary` | tile “Active BG exposure” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Positions as of the end date (90) → `recorded_amount` ✗ wants `active_exposure`<br>BG charges in the period (20) → `charge_amount` ✓ | period line fits (was cut); tile row figures one size |
| 19 | `fdbg.bg-charges` (view) | tile “Active BG exposure” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | BG charges in the period (20) → `charge_amount` ✓<br>Positions as of the end date (90) → `recorded_amount` ✗ wants `active_exposure` | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 20 | `full.financial.profitability` | tile “Net profit” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | By original site (company-only items a → `recognised_revenue` ✗ wants `net_profit`<br>By month (5) → `recognised_revenue` ✗ wants `net_profit`<br>Cost by type (8) → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 21 | `full.financial.bank-reconciliation` | tile “Closing balance (all banks)” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Bank-wise reconciliation (opening + in → `opening` ✗ wants `balance`<br>Entries by source (31) → `credit` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 22 | `quick.company.money-summary` | tile “Bank + cash” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Money blocks at the end date (each its → `amount` ✓<br>Every bank and cash wallet (opening +  → `opening` ✗ wants `closing`<br>You owe (797) → `amount` ✓<br>Owed to you (141) → `amount` ✓<br>Retention claims not yet earned (12) → `amount` ✓<br>Fixed deposits (128) → `funded_principal_remaining` ✓<br>Bank guarantees (90) → `active_exposure` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 23 | `quick.company.gross-profit` | tile “Gross profit” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | By original site (company-only items a → `recognised_revenue` ✗ wants `gross_profit`<br>Cost by type (7) → `amount` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 24 | `quick.company.net-profit` | tile “Net profit” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Revenue to net profit (11) → `amount` ✓<br>By original site (company-only items a → `recognised_revenue` ✗ wants `net_profit`<br>Cost by type (8) → `amount` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 25 | `quick.company.where-money-went` | tile “Money out” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Money out by purpose (15) → `bank` ✗ wants `amount`<br>Every entry (minus rows = reversals /  → `amount` ✓<br>Every bank and cash wallet (opening +  → `opening` ✗ wants `closing` | tile row figures one size |
| 26 | `quick.company.cashflow` | tile “Closing (bank + cash)” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Every bank and cash wallet (opening +  → `opening` ✗ wants `closing`<br>Money in by purpose (7) → `bank` ✗ wants `amount`<br>Money out by purpose (15) → `bank` ✗ wants `amount`<br>Every entry (minus rows = reversals /  → `amount` ✓<br>Wallet transfers (custody moves, not s → `amount` ✓ | tile row figures one size |
| 27 | `full.financial.cash-flow` (view) | tile “Closing (bank + cash)” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Cash flow by group and purpose (21) → `money_in` ✗ wants `net`<br>By month (4) → `money_in` ✗ wants `net`<br>Every bank and cash wallet (opening +  → `opening` ✗ wants `closing`<br>Every entry (minus rows = reversals /  → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 28 | `quick.company.detailed-analysis` | tile “Insights net profit” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | Insights vs source profit, line by lin → `insights` ✓<br>Company Insights cards (67) → `—` ✓<br>Insights site summary (profit = revenu → `revenue` ✗ wants `status_value` | long title on 2 lines (was cut); tile row figures one size |
| 29 | `outstanding.payables` | tile “Total pending” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | By type (8) → `pending` ✓<br>Parties (166) → `total_billed` ✗ wants `pending` | tile row figures one size |
| 30 | `outstanding.receivables` (view) | tile “Total pending” | first tile in website order | yes: balance / closing / due / profit / total, as the website puts it first | By type (2) → `pending` ✓<br>Receivables (52) → `expected` ✗ wants `pending`<br>Govt bills (RA) (36) → `expected` ✗ wants `pending` | long title on 2 lines (was cut); tile row figures one size |

Shared-renderer fixes made in this review (no per-report code):
- Tile rows: the two cards of a row draw their figures at one size, the size the longer one needs (`src/report/tileFit.ts`). Before, `-₹78,97,335.68` sat small next to a big `₹0.00`.
- Tile labels up to 3 lines (were cut at 2, e.g. "Advance with them · 46 (not netted)").
- Long screen titles wrap to 2 lines at 16 / 19 (`src/ui/HeadTitle.tsx`; were cut, e.g. "Company Money Su…"); the period line shrinks a little to fit instead of being cut.
- Files pill: icon only on phones under 400 wide (label "Files" kept for screen readers), so the title has room.
- Facts: a long sentence (over 28 letters) sits under its label, left (was squeezed to the right and broke "2026-11-\n30").
- "N cards open aage" is left-aligned when there is no ⓘ row (Current Status; it was centred).
- Dark: no issue found in the 31 dark pictures; tones unchanged.
Probe at 360×740, light + dark, 31 screens: 0 hero figures cut, 0 elements past the right edge, 0 titles cut.

## Finance sense checks (Phase 70)

Test-side only (`scripts/p70/sense70.py`, `cross70.py`; never in the app), read-only, on the recorded answers. Each report's default answer; choice-first reports on every recorded choice (2 banks, 4 ledgers). Failures are in WEBSITE-FINAL “numbers to check” (NC-1…NC-6); nothing on screen changed.

| Report | Totals + opening/closing checks | Result |
|---|---|---|
| `current-status` | 0 | no total row, no opening/closing set (nothing to add up) |
| `total-party-dues` | 1 | pass 1 |
| `company-insights` | 0 | no total row, no opening/closing set (nothing to add up) |
| `universal-report` | 0 | no total row, no opening/closing set (nothing to add up) |
| `dues-advance-book` | 1 | pass 1 |
| `bank-book` | 5 | pass 4, skip 1 |
| `loan-interest` | 1 | pass 1 |
| `register.loans` | 6 | fail 1, pass 5 |
| `cash-day-book` | 2 | pass 2 |
| `audit-book` | 0 | no total row, no opening/closing set (nothing to add up) |
| `ledger` | 8 | fail 1, pass 7 |
| `lender-statements` | 2 | pass 2 |
| `register.fd-bg` | 5 | fail 1, pass 4 |
| `fdbg.fd-summary` | 3 | fail 1, pass 2 |
| `fdbg.fd-ledger` | 3 | fail 1, pass 2 |
| `fdbg.fd-bg-linked` | 1 | pass 1 |
| `fdbg.fd-maturity` | 3 | fail 1, pass 2 |
| `fdbg.bg-summary` | 2 | pass 2 |
| `fdbg.bg-charges` | 2 | pass 2 |
| `full.financial.profitability` | 3 | pass 3 |
| `full.financial.bank-reconciliation` | 4 | pass 4 |
| `quick.company.money-summary` | 7 | pass 6, skip 1 |
| `quick.company.gross-profit` | 2 | pass 2 |
| `quick.company.net-profit` | 2 | pass 2 |
| `quick.company.where-money-went` | 4 | pass 3, skip 1 |
| `quick.company.cashflow` | 7 | pass 6, skip 1 |
| `full.financial.cash-flow` | 5 | pass 4, skip 1 |
| `quick.company.detailed-analysis` | 2 | pass 2 |
| `outstanding.payables` | 2 | pass 2 |
| `outstanding.receivables` | 3 | pass 3 |

Cross-report (same thing, same figure): fail 5, info 1, n/a 1, pass 27. All: fail 11, info 1, n/a 1, pass 102, skip 5.

## Bills / Payments / Parties (Phase 71)

Same method as Finance (Phase 70): recorded answers (ST7301 owner, website asleep), pictures light + dark 360×740 in `reports-check/review71/`. Hero = first figure on the page (website headline, else first tile); card hero = first money column (the website sends no hint). ✗ = weak → WEBSITE-FINAL “needs hero hint” PRIORITY.

| # | Report | Hero shown | Why | Owner reads it first? | Card hero per table | Fixed (shared renderer) |
|---|---|---|---|---|---|---|
| 1 | `subcontract.report` | tile “Subcontract ki kimat” | first tile in website order | partly: Subcontract ki kimat first; Payable now / Subcontractor balance are in the 2nd tile block | 1 subcontractor → `billed` ✗ wants `payable (or balance)` | tile row figures one size |
| 2 | `subcontract.cards` (view) | tile “Works” | first tile in website order | n/a: a list of works (counts), no money figure | Works → `plan` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 3 | `quick.people.labour-subcontract` (view) | tile “population” | first tile in website order | no: first tiles are the population / basis text or the opening figures; payable now / net position come much later | TABLE (113) → `opening_supplier_liability` ✗ wants `net_position (or payable_now)`<br>INVOICE POSITIONS (183) → `invoice_amount` ✗ wants `outstanding_amount (or payable_now)`<br>PAYMENT SOURCES (270) → `cash_amount` ✓<br>SETTLEMENT EVENTS (15) → `amount` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size; sentence tiles on their own full-width row, wrapped whole (were cut) |
| 4 | `checking` | headline “Unchecked” | website headline | yes: the total / value / due as the website puts it first | Type-wise → `count` ✓<br>3360 entries · sabse purani pehle → `amount` ✓ | tile row figures one size |
| 5 | `register.bills` | tile “Count” | first tile in website order | partly: Count first; Total Amount 2nd, Outstanding in the 2nd block | Bills Register (568) → `amount` ✓ | tile row figures one size |
| 6 | `register.payments` | tile “Count” | first tile in website order | partly: Count first; Total Amount (net paid) 2nd | Payments Register (1476) → `amount` ✓<br>Bank-wise → `paid_amount` ✗ wants `amount (net paid; paid_amount is before reversals)` | long title on 2 lines (was cut); tile row figures one size |
| 7 | `register.challans` | tile “Count” | first tile in website order | partly: Count first; To bill in the 2nd block | Supplier Challan Register (377) → `amount` ✓ | long title on 2 lines (was cut); tile labels up to 3 lines (were cut); tile row figures one size |
| 8 | `full.operations.mismatch-report` (view) | tile “Still to bill” | first tile in website order | yes: the total / value / due as the website puts it first | Mismatched challan ↔ bill pairs (0) → `amount` ✗ wants `difference_amount`<br>Part billed (still to invoice) (0) → `amount` ✗ wants `remaining_amount`<br>Not billed yet (138) → `amount` ✗ wants `remaining_amount`<br>Matched pairs (172) → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 9 | `register.other-income` | tile “Other income” | first tile in website order | yes: the total / value / due as the website puts it first | Other income entries (60) → `cash_amount` ✗ wants `amount`<br>By income source (7) → `cash_amount` ✗ wants `amount`<br>By site (4) → `cash_amount` ✗ wants `amount`<br>Cash / bank received (3) → `amount` ✓<br>Monthly (2) → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 10 | `full.financial.bills-analysis` | tile “Invoice value” | first tile in website order | yes: the total / value / due as the website puts it first | By Type (8) → `amount` ✓<br>By Party (149) → `amount` ✓<br>By Site (5) → `amount` ✓<br>By Payment Status (1) → `amount` ✓<br>Monthly Trend (6) → `amount` ✓<br>Top Bills (10) → `taxable_amount` ✗ wants `amount (invoice)`<br>Bills (568) → `taxable_amount` ✗ wants `amount (invoice)` | tile row figures one size |
| 11 | `full.financial.payments-analysis` | tile “Net paid” | first tile in website order | yes: the total / value / due as the website puts it first | By Payment Type (6) → `paid_amount` ✗ wants `amount (net paid; paid_amount is before reversals)`<br>By Mode (2) → `paid_amount` ✗ wants `amount (net paid; paid_amount is before reversals)`<br>By Party (263) → `paid_amount` ✗ wants `amount (net paid; paid_amount is before reversals)`<br>By Site (4) → `paid_amount` ✗ wants `amount (net paid; paid_amount is before reversals)`<br>Monthly Trend (4) → `amount` ✓<br>Payments (minus rows = reversals / ref → `amount` ✓ | tile row figures one size |
| 12 | `quick.payments.summary` (view) | tile “Net paid” | first tile in website order | yes: the total / value / due as the website puts it first | Payments (minus rows = reversals / ref → `amount` ✓<br>By Mode (2) → `paid_amount` ✗ wants `amount (net paid; paid_amount is before reversals)`<br>By Party Type (9) → `paid_amount` ✗ wants `amount (net paid; paid_amount is before reversals)`<br>By Site (4) → `paid_amount` ✗ wants `amount (net paid; paid_amount is before reversals)` | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 13 | `quick.payments.by-bank` (view) | tile “Net paid” | first tile in website order | yes: the total / value / due as the website puts it first | By Bank Account (14) → `paid_amount` ✗ wants `amount (net paid; paid_amount is before reversals)`<br>Payments (minus rows = reversals / ref → `amount` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 14 | `quick.payments.by-party-type` (view) | tile “Net paid” | first tile in website order | yes: the total / value / due as the website puts it first | By Party Type (9) → `paid_amount` ✗ wants `amount (net paid; paid_amount is before reversals)`<br>By Party (263) → `paid_amount` ✗ wants `amount (net paid; paid_amount is before reversals)`<br>Payments (minus rows = reversals / ref → `amount` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 15 | `quick.payments.due-vs-paid` (view) | tile “population” | first tile in website order | no: first tiles are the population / basis text or the opening figures; payable now / net position come much later | TABLE (252) → `opening_supplier_liability` ✗ wants `net_position (or payable_now)`<br>INVOICE POSITIONS (582) → `invoice_amount` ✗ wants `outstanding_amount (or payable_now)`<br>PAYMENT SOURCES (992) → `cash_amount` ✓<br>SETTLEMENT EVENTS (53) → `amount` ✓ | period line fits (was cut); tile row figures one size; sentence tiles on their own full-width row, wrapped whole (were cut) |
| 16 | `quick.payments.recent` (view) | tile “Net paid” | first tile in website order | yes: the total / value / due as the website puts it first | Payments (minus rows = reversals / ref → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 17 | `full.parties.payment-history` (view) | tile “Net paid” | first tile in website order | yes: the total / value / due as the website puts it first | Monthly Trend (4) → `amount` ✓<br>By Bank Account (14) → `paid_amount` ✗ wants `amount (net paid; paid_amount is before reversals)`<br>By Party (263) → `paid_amount` ✗ wants `amount (net paid; paid_amount is before reversals)`<br>Payments (minus rows = reversals / ref → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 18 | `full.parties.supplier-analysis` | tile “opening supplier liability” | first tile in website order | no: first tiles are the population / basis text or the opening figures; payable now / net position come much later | BY SUPPLIER SITE (252) → `opening_supplier_liability` ✗ wants `net_position (or payable_now)`<br>INVOICE POSITIONS (582) → `invoice_amount` ✗ wants `outstanding_amount (or payable_now)`<br>PAYMENT SOURCES (992) → `cash_amount` ✓<br>SETTLEMENT EVENTS (53) → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size; sentence tiles on their own full-width row, wrapped whole (were cut) |
| 19 | `full.parties.subcontractor-analysis` | tile “opening supplier liability” | first tile in website order | no: first tiles are the population / basis text or the opening figures; payable now / net position come much later | BY SUPPLIER SITE (1) → `opening_supplier_liability` ✗ wants `net_position (or payable_now)`<br>INVOICE POSITIONS (1) → `invoice_amount` ✗ wants `outstanding_amount (or payable_now)`<br>PAYMENT SOURCES (141) → `cash_amount` ✓ | long title on 2 lines (was cut); tile row figures one size; sentence tiles on their own full-width row, wrapped whole (were cut) |
| 20 | `full.parties.labour-contractor-analysis` | tile “opening supplier liability” | first tile in website order | no: first tiles are the population / basis text or the opening figures; payable now / net position come much later | BY SUPPLIER SITE (112) → `opening_supplier_liability` ✗ wants `net_position (or payable_now)`<br>INVOICE POSITIONS (182) → `invoice_amount` ✗ wants `outstanding_amount (or payable_now)`<br>PAYMENT SOURCES (129) → `cash_amount` ✓<br>SETTLEMENT EVENTS (15) → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size; sentence tiles on their own full-width row, wrapped whole (were cut) |
| 21 | `full.parties.credit-analysis` | tile “They owe us” | first tile in website order | partly: They owe us first; We owe (the larger, payable side) 2nd | Per party on the date — biggest exposu → `we_owe` ✓<br>By position type (13) → `amount` ✓<br>Source entries behind these figures ·  → `amount` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 22 | `full.parties.rate-comparison` | tile “items compared” | first tile in website order | partly: items compared (a count) first; paid above best rate 4th | Comparisons (106) → `suppliers_compared` ✗ wants `spread_pct`<br>Supplier Rates (155) → `verified_line_value` ✗ wants `paid_above_best`<br>Fees And Charges (113) → `verified_line_value` ✗ wants `paid_above_best` | long title on 2 lines (was cut); tile row figures one size |
| 23 | `full.operations.checking-status` | tile “Checked” | first tile in website order | partly: Checked % first; the unchecked count / value later | By entry type (41) → `amount` ✗ wants `pending_amount`<br>By site (9) → `amount` ✗ wants `pending_amount`<br>Checkers — decisions and time spent (4 → `decisions` ✓<br>Month by month (8) → `amount` ✗ wants `pending_amount`<br>Latest checking decisions — tap to ope → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 24 | `full.operations.approval-workflow` | tile “Waiting for a decision” | first tile in website order | yes: the total / value / due as the website puts it first | Where things are stuck (7) → `amount` ✓<br>Waiting for a decision — oldest first, → `amount` ✓ | tile row figures one size |
| 25 | `full.operations.document-aging` (view) | tile “Waiting for checker” | first tile in website order | yes: the total / value / due as the website puts it first | How long entries have waited (6) → `amount` ✓<br>Waiting for the checker — oldest first → `amount` ✓<br>By entry type (40) → `amount` ✓<br>By site (9) → `amount` ✓ | period line fits (was cut); tile row figures one size |
| 26 | `full.operations.exception-report` (view) | tile “Exceptions” | first tile in website order | yes: the total / value / due as the website puts it first | By rule (an entry can hit two rules) ( → `amount` ✓<br>Every exception — tap a row to open th → `amount` ✓<br>By entry type (40) → `amount` ✓<br>By site (9) → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 27 | `full.operations.user-activity` | tile “Users” | first tile in website order | n/a: counts only (logins, changes) | Per user — logins, entries and checkin → `logins` ✓<br>Day by day (27) → `changes` ✓ | tile row figures one size |
| 28 | `quick.suppliers.due-summary` | tile “population” | first tile in website order | no: first tiles are the population / basis text or the opening figures; payable now / net position come much later | TABLE (252) → `opening_supplier_liability` ✗ wants `net_position (or payable_now)`<br>INVOICE POSITIONS (582) → `invoice_amount` ✗ wants `outstanding_amount (or payable_now)`<br>PAYMENT SOURCES (992) → `cash_amount` ✓<br>SETTLEMENT EVENTS (53) → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size; sentence tiles on their own full-width row, wrapped whole (were cut) |
| 29 | `quick.suppliers.unchecked` (view) | tile “Not passed (value)” | first tile in website order | yes: the total / value / due as the website puts it first | Not passed by the checker yet — tap a  → `amount` ✓<br>By supplier (201) → `amount` ✓<br>By entry type (3) → `amount` ✓<br>By site (6) → `amount` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 30 | `quick.suppliers.transactions` (view) | tile “opening supplier liability” | first tile in website order | no: opening figures (0.00) first; the closing liability later | Transactions (1673) → `liability_delta` ✗ wants `supplier_liability (or payable_now)` | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 31 | `quick.suppliers.item-spend` | tile “verified selected line value” | first tile in website order | yes: the total / value / due as the website puts it first | By Supplier Item (268) → `verified_line_value` ✓<br>Billed Line Sources (727) → `line` ✓<br>Invoice Header Bridge (568) → `invoice_face` ✓<br>Unbilled Receipt Lines (195) → `line` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 32 | `quick.suppliers.rate-compare` | tile “verified selected line value” | first tile in website order | yes: the total / value / due as the website puts it first | By Supplier Item (268) → `verified_line_value` ✓<br>Billed Line Sources (727) → `line` ✓<br>Invoice Header Bridge (568) → `invoice_face` ✓<br>Unbilled Receipt Lines (195) → `line` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 33 | `quick.people.party-summary` | tile “missing history count” | first tile in website order | no: “missing history count” (0) first; gross payables 2nd | Payables (797) → `amount` ✓<br>Receivables (141) → `amount` ✓<br>By Family (5) → `amount` ✓<br>Deferred Claims (12) → `amount` ✓ | period line fits (was cut); tile labels up to 3 lines (were cut); tile row figures one size |
| 34 | `quick.people.transactions` | tile “opening balance” | first tile in website order | partly: opening balance (0.00) first; closing balance 4th | Parties (87) → `opening_balance` ✗ wants `closing_balance`<br>Transactions (1343) → `debit` ✗ wants `party_balance` | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 35 | `owner-alerts` | tile “Naye red alert” | first tile in website order | yes: the total / value / due as the website puts it first | Alerts (10) → `amount_old` ✗ wants `amount_new (what the entry says now)` | tile row figures one size |
| 36 | `full.operations.kpi-dashboard` (view) | tile “Net profit” | first tile in website order | yes: the total / value / due as the website puts it first | Month by month (8) → `total_income` ✗ wants `net_profit`<br>By site (8) → `total_income` ✗ wants `net_profit` | tile row figures one size |
| 37 | `audit-trail` | tile “Lines” | first tile in website order | n/a: a line count only | Audit Trail (51861) → `—` ✓ | none needed |
| 38 | `full.operations.audit-trail` (view) | tile “Changes” | first tile in website order | n/a: counts only | Every saved change, newest first — tap → `amount` ✓<br>By person (8) → `actions` ✓<br>By action (9) → `count` ✓<br>By record type (58) → `count` ✓ | tile row figures one size |

Shared-renderer fixes made in this review:
- A tile whose value is a website sentence (kind `text`, over 24 letters, e.g. “population”, “date basis”) gets its own full-width row and wraps whole. Before, it shrank to the 0.45 floor and was still cut (`tileFit.ts` `tileRows`). Seen in 6 reports.
- Title width estimate made safer (0.6 em per letter): “Recent Payments”, “Payment Summary” and “Rate Comparison” were 2–4 px too wide for one line and were cut.
- Probe at 360×740, light + dark, 38 screens: 0 hero figures cut, 0 elements past the right edge, 0 titles cut.

## Bills / Payments / Parties sense checks (Phase 71)

Test-side only (`scripts/p71/sense71.py`, `cross71.py`; never in the app), read-only, on recordings. Failures are in WEBSITE-FINAL “numbers to check” NC-7…NC-10, with possible by-design notes quoted from the website.

| Report | Checks (totals, opening/closing, bill − paid − TDS / retention = due) | Result |
|---|---|---|
| `subcontract.report` | 5 | fail 2, pass 3 |
| `subcontract.cards` | 0 | no total row / due columns (counts or lists only) |
| `quick.people.labour-subcontract` | 2 | pass 2 |
| `checking` | 0 | no total row / due columns (counts or lists only) |
| `register.bills` | 2 | pass 2 |
| `register.payments` | 3 | pass 3 |
| `register.challans` | 1 | pass 1 |
| `full.operations.mismatch-report` | 4 | pass 4 |
| `register.other-income` | 5 | pass 5 |
| `full.financial.bills-analysis` | 14 | fail 4, pass 10 |
| `full.financial.payments-analysis` | 12 | pass 11, skip 1 |
| `quick.payments.summary` | 9 | pass 8, skip 1 |
| `quick.payments.by-bank` | 5 | pass 4, skip 1 |
| `quick.payments.by-party-type` | 7 | pass 6, skip 1 |
| `quick.payments.due-vs-paid` | 2 | pass 2 |
| `quick.payments.recent` | 3 | pass 3 |
| `full.parties.payment-history` | 8 | pass 7, skip 1 |
| `full.parties.supplier-analysis` | 2 | pass 2 |
| `full.parties.subcontractor-analysis` | 2 | pass 2 |
| `full.parties.labour-contractor-analysis` | 2 | pass 2 |
| `full.parties.credit-analysis` | 4 | pass 4 |
| `full.parties.rate-comparison` | 2 | pass 2 |
| `full.operations.checking-status` | 4 | pass 4 |
| `full.operations.approval-workflow` | 2 | pass 1, skip 1 |
| `full.operations.document-aging` | 4 | pass 3, skip 1 |
| `full.operations.exception-report` | 2 | pass 2 |
| `full.operations.user-activity` | 2 | pass 2 |
| `quick.suppliers.due-summary` | 2 | pass 2 |
| `quick.suppliers.unchecked` | 4 | pass 3, skip 1 |
| `quick.suppliers.transactions` | 1 | skip 1 |
| `quick.suppliers.item-spend` | 4 | pass 3, skip 1 |
| `quick.suppliers.rate-compare` | 4 | pass 3, skip 1 |
| `quick.people.party-summary` | 4 | pass 3, skip 1 |
| `quick.people.transactions` | 4 | pass 3, skip 1 |
| `owner-alerts` | 0 | no total row / due columns (counts or lists only) |
| `full.operations.kpi-dashboard` | 2 | pass 2 |
| `audit-trail` | 0 | no total row / due columns (counts or lists only) |
| `full.operations.audit-trail` | 3 | pass 3 |

Cross-report (payments, bills, payables, per bank, per party): fail 4, info 6, pass 31. All: fail 10, info 6, pass 148, skip 13.

## Sites / Projects / Stock (Phase 72)

Same method as Phases 70–71: recorded answers (ST7301 owner, website asleep), pictures light + dark 360×740 in `reports-check/review72/`. Hero = first figure on the page (website headline, else first tile); card hero = first money column (the website sends no hint). ✗ = weak → WEBSITE-FINAL “needs hero hint” PRIORITY.

| # | Report | Hero shown | Why | Owner reads it first? | Card hero per table | Fixed (shared renderer) |
|---|---|---|---|---|---|---|
| 1 | `site-cost` | tile “External bill purchase cost” | first tile in website order | partly: External bill purchase cost first; the site's whole cost is in its sections | — | long title on 2 lines (was cut); tile row figures one size |
| 2 | `real-stock-status` | tile “Stock value” | first tile in website order | yes: the value / total as the website puts it first | Stock (100) → `total_value` ✓<br>Site-wise stock (123) → `value` ✓<br>Stock movement (100) → `inward_value` ✓ | tile row figures one size |
| 3 | `inventory.valuation` (view) | tile “total positions” | first tile in website order | no: “total positions” (a count) first; the report's own figure (low / dead stock, issued value, received value …) comes 5th or later | Breakdown (128) → `value` ✓<br>Sources (577) → `value` ✓<br>Reconciliation (257) → `—` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 4 | `work-programme` | tile “Stages” | first tile in website order | partly: a count first; Gap 7th | Stages (1) → `seq` ✗ wants `gap` | tile row figures one size |
| 5 | `register.site-transfers` | tile “Transfers” | first tile in website order | partly: a count first; In transit 5th | Every transfer (60) → `period_dispatched` ✓<br>Items in the transfers (60) → `dispatched_value` ✓ | long title on 2 lines (was cut); tile row figures one size; long table name on its own line |
| 6 | `stock-ledger` | tile “Items” | first tile in website order | partly: a count first; Value 5th | Item-wise: aaya, gaya, bacha (100) → `opening` ✗ wants `closing`<br>Ledger (577) → `rate` ✗ wants `balance` | tile row figures one size; long table name on its own line |
| 7 | `register.inventory-transactions` | tile “Count” | first tile in website order | partly: a count first; Total Amount 2nd | Inventory Transactions Register (665) → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size; long table name on its own line |
| 8 | `inventory.movement` | tile “total positions” | first tile in website order | no: “total positions” (a count) first; the report's own figure (low / dead stock, issued value, received value …) comes 5th or later | Breakdown (576) → `total` ✓<br>Sources (577) → `value` ✓<br>Reconciliation (257) → `—` ✓ | period line fits (was cut); tile row figures one size |
| 9 | `full.inventory.movement-summary` (view) | tile “total transactions” | first tile in website order | partly: a count first; closing value 8th | By Type (9) → `value` ✓<br>By Item (100) → `inward_value` ✗ wants `net_value`<br>Monthly Trend (3) → `inward_value` ✓<br>Transactions (576) → `total` ✓ | tile row figures one size |
| 10 | `inventory.low-stock` | tile “total positions” | first tile in website order | no: “total positions” (a count) first; the report's own figure (low / dead stock, issued value, received value …) comes 5th or later | Breakdown (2) → `value` ✓<br>Sources (577) → `value` ✓<br>Reconciliation (257) → `—` ✓ | period line fits (was cut); tile row figures one size |
| 11 | `inventory.by-site` | tile “total positions” | first tile in website order | no: “total positions” (a count) first; the report's own figure (low / dead stock, issued value, received value …) comes 5th or later | Breakdown (6) → `known_value` ✗ wants `value`<br>Sources (577) → `value` ✓<br>Reconciliation (257) → `—` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 12 | `inventory.rate-history` | tile “total positions” | first tile in website order | no: “total positions” (a count) first; the report's own figure (low / dead stock, issued value, received value …) comes 5th or later | Breakdown (22) → `received_value` ✓<br>Sources (316) → `value` ✓<br>Reconciliation (257) → `—` ✓ | period line fits (was cut); tile row figures one size |
| 13 | `inventory.consumption` | tile “total positions” | first tile in website order | no: “total positions” (a count) first; the report's own figure (low / dead stock, issued value, received value …) comes 5th or later | Breakdown (2) → `issued_value` ✗ wants `net_value (or value)`<br>Sources (19) → `value` ✓<br>Reconciliation (257) → `—` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 14 | `full.inventory.consumption-analysis` (view) | tile “issue transactions” | first tile in website order | partly: a count first; net consumed value 5th | By Site (1) → `issued_value` ✗ wants `net_value`<br>By Item (2) → `issued_value` ✗ wants `net_value`<br>Monthly Trend (1) → `net_consumed_value` ✓<br>Lines (2) → `issued_value` ✗ wants `net_value` | long title on 2 lines (was cut); tile row figures one size |
| 15 | `inventory.dead-stock` | tile “total positions” | first tile in website order | no: “total positions” (a count) first; the report's own figure (low / dead stock, issued value, received value …) comes 5th or later | Breakdown (1) → `value` ✓<br>Sources (577) → `value` ✓<br>Reconciliation (257) → `—` ✓ | period line fits (was cut); tile row figures one size |
| 16 | `full.inventory.dead-stock` (view) | tile “as of” | first tile in website order | no: “as of” date text first; dead stock value 6th | By Site (1) → `stock_value` ✓<br>Dead Items (1) → `value` ✓ | tile row figures one size |
| 17 | `transfer.in-transit` | tile “total transfers” | first tile in website order | partly: a count first; in transit value 5th | Breakdown (0) → `—` ✓<br>Positions (0) → `—` ✓<br>Item Lines (0) → `—` ✓<br>Sources (0) → `—` ✓<br>Reconciliation (1) → `opening` ✗ wants `closing` | period line fits (was cut); tile row figures one size |
| 18 | `transfer.delayed-receipts` | tile “total transfers” | first tile in website order | partly: a count first; in transit value 5th | Breakdown (0) → `—` ✓<br>Positions (0) → `—` ✓<br>Item Lines (0) → `—` ✓<br>Sources (0) → `—` ✓<br>Reconciliation (1) → `opening` ✗ wants `closing` | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 19 | `full.projects.site-performance` | tile “total sites” | first tile in website order | no: “total sites” and “best site” only; no company profit tile; per-site profit only on the cards | BY SITE (7) → `revenue` ✗ wants `net_profit` | long title on 2 lines (was cut); tile row figures one size |
| 20 | `full.projects.overview` (view) | tile “total projects” | first tile in website order | partly: a count first; total spent 4th | PROJECTS (3) → `work_order` ✗ wants `spent` | long title on 2 lines (was cut); tile row figures one size |
| 21 | `full.projects.cost-analysis` | tile “total bills” | first tile in website order | partly: total bills first; total cost 3rd | BY BILL TYPE (1) → `amount` ✓<br>BY COST KIND (7) → `amount` ✓<br>BY SITE (7) → `material` ✗ wants `total` | tile row figures one size |
| 22 | `full.projects.progress-tracking` | tile “Govt billed to date” | first tile in website order | yes: the value / total as the website puts it first | Work done (WP) beside govt billing — h → `work_order` ✓<br>Stages as of the month (0) → `—` ✓<br>Project work order and billing (0) → `work_order` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size; long table name on its own line |
| 23 | `full.projects.material-consumption-vs-budget` | tile “WP executed value” | first tile in website order | yes: the value / total as the website puts it first | Site: budget (target) vs WP executed v → `target_value` ✗ wants `variance_value`<br>Item totals (0) → `target_amt` ✗ wants `var_amt` | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size; long table name on its own line |
| 24 | `full.projects.daily-progress` | tile “Profit effect (income − kharcha)” | first tile in website order | yes: the value / total as the website puts it first | The day at a glance (0) → `amount` ✓<br>Every kharcha entry of the day (0) → `amount` ✓<br>Material used (0) → `value` ✓ | tile row figures one size; long table name on its own line |
| 25 | `quick.sites.money-snapshot` | tile “site count” | first tile in website order | partly: a count first; total cost 2nd | Sites (8) → `bill_cost` ✗ wants `total_cost`<br>Money Sources (2227) → `amount` ✓<br>Cost Sources (1963) → `amount` ✓<br>Payables (797) → `amount` ✓<br>Receivables (141) → `amount` ✓<br>Deferred Claims (12) → `amount` ✓ | tile row figures one size |
| 26 | `quick.sites.cost-split` | tile “material” | first tile in website order | partly: material first; total last (8th) | Sites (7) → `material` ✗ wants `total`<br>Other Cost Breakdown (5) → `amount` ✓<br>Cost Sources (1963) → `amount` ✓ | period line fits (was cut); tile row figures one size |
| 27 | `quick.sites.material-summary` | tile “positions” | first tile in website order | partly: a count first; closing site value 4th | Positions (128) → `opening_value` ✗ wants `closing_value`<br>In Transit (0) → `—` ✓<br>Reconciliation (256) → `—` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size; long table name on its own line |
| 28 | `quick.sites.due-snapshot` | tile “population” | first tile in website order | no: basis sentences first; total due after the table | TABLE (6) → `suppliers_due` ✗ wants `total_due`<br>INVOICE POSITIONS (582) → `invoice_amount` ✗ wants `outstanding_amount (or payable_now)`<br>SETTLEMENT EVENTS (53) → `amount` ✓<br>PAYMENT SOURCES (992) → `cash_amount` ✓ | tile row figures one size |
| 29 | `quick.sites.unchecked-control` | tile “unchecked challans count” | first tile in website order | partly: the table comes before the tiles; the total count is the last tile | TABLE (7) → `bills` ✗ wants `total` | long title on 2 lines (was cut); tile row figures one size |
| 30 | `wp.S2-upcoming-need` | tile “Items” | first tile in website order | yes: a shortage list: Items / Short in 30 days | Planned need in the next 30 / 60 / 90  → `—` ✓ | long title on 2 lines (was cut); tile row figures one size; long table name on its own line |
| 31 | `market-rates` | — | no tiles / headline | n/a: a rate list (search first), no money total | Items (220) → `rate` ✓ | long title on 2 lines (was cut) |

Shared-renderer fix made in this review:
- Table head: a table name over 22 letters takes the whole line, with “N of M lines” and the pills under it (`TableParts.tsx`). Before, e.g. “Item-wise: aaya, gaya, bacha (100)” wrapped into 3 narrow lines next to the pills.
- Probe at 360×740, light + dark, 31 screens: 0 hero figures cut, 0 elements past the right edge, 0 titles cut.

## Sites / Projects / Stock sense checks (Phase 72)

Test-side only (`scripts/p72/sense72.py`, `cross72.py`; never in the app), read-only, on recordings. Failures are in WEBSITE-FINAL “numbers to check” NC-11…NC-14 (all likely by design, with the website's text quoted); the implausible margins are listed there as info.

| Report | Checks (totals, flows, website sums, margin) | Result |
|---|---|---|
| `site-cost` | 0 | no totals / flows (counts or a search list) |
| `real-stock-status` | 5 | pass 5 |
| `inventory.valuation` | 4 | pass 4 |
| `work-programme` | 0 | no totals / flows (counts or a search list) |
| `register.site-transfers` | 4 | pass 4 |
| `stock-ledger` | 2 | pass 2 |
| `register.inventory-transactions` | 0 | no totals / flows (counts or a search list) |
| `inventory.movement` | 4 | pass 4 |
| `full.inventory.movement-summary` | 8 | pass 8 |
| `inventory.low-stock` | 4 | pass 4 |
| `inventory.by-site` | 4 | pass 4 |
| `inventory.rate-history` | 4 | pass 4 |
| `inventory.consumption` | 5 | pass 5 |
| `full.inventory.consumption-analysis` | 8 | pass 8 |
| `inventory.dead-stock` | 4 | pass 4 |
| `full.inventory.dead-stock` | 2 | pass 2 |
| `transfer.in-transit` | 4 | pass 4 |
| `transfer.delayed-receipts` | 4 | pass 4 |
| `full.projects.site-performance` | 4 | info 1, pass 3 |
| `full.projects.overview` | 0 | no totals / flows (counts or a search list) |
| `full.projects.cost-analysis` | 3 | pass 3 |
| `full.projects.progress-tracking` | 2 | pass 2 |
| `full.projects.material-consumption-vs-budget` | 3 | pass 3 |
| `full.projects.daily-progress` | 4 | pass 4 |
| `quick.sites.money-snapshot` | 9 | pass 6, skip 3 |
| `quick.sites.cost-split` | 5 | pass 4, skip 1 |
| `quick.sites.material-summary` | 5 | pass 5 |
| `quick.sites.due-snapshot` | 2 | fail 1, pass 1 |
| `quick.sites.unchecked-control` | 2 | pass 2 |
| `wp.S2-upcoming-need` | 1 | pass 1 |
| `market-rates` | 0 | no totals / flows (counts or a search list) |

Cross-report (stock value, in / out / purchased / consumed, total cost and parts, per site expense and closing stock): fail 7, info 1, pass 33. All: fail 8, info 2, pass 133, skip 4.

## Labour / Salary / Wallet / Kharch / P2 / Govt (Phase 73)

Same method as Phases 70–72: recorded answers (ST7301 owner, website asleep), pictures light + dark 360×740 in `reports-check/review73/`. Hero = first figure on the page (website headline, else first tile); card hero = first money column (the website sends no hint). ✗ = weak → WEBSITE-FINAL “needs hero hint” PRIORITY.

| # | Report | Hero shown | Why | Owner reads it first? | Card hero per table | Fixed (shared renderer) |
|---|---|---|---|---|---|---|
| 1 | `p2.deal-summary` | tile “Total Deals” | first tile in website order | partly: a count first; Pending 6th | 80 records · totals cover the full fil → `bill_amount` ✗ wants `pending` | tile row figures one size |
| 2 | `p2.pending` | tile “Open Deals” | first tile in website order | partly: a count first; Total Pending 2nd | 50 records · totals cover the full fil → `bill_amount` ✗ wants `pending` | tile row figures one size |
| 3 | `p2.receipts` | tile “Total Received” | first tile in website order | yes: the total / due / balance as the website puts it first | 130 records · totals cover the full fi → `amount` ✓ | tile row figures one size |
| 4 | `p2.commission-cost` | tile “Commission Period” | first tile in website order | yes: the total / due / balance as the website puts it first | 108 records · totals cover the full fi → `commission_amount` ✓ | tile row figures one size |
| 5 | `p2.party-statement` | — | no tiles / headline | n/a: choice-first (a party); no recorded answer with a party | — | none needed |
| 6 | `pc.register` | tile “PC total” | first tile in website order | yes: the total / due / balance as the website puts it first | — | tile row figures one size |
| 7 | `pc.site-wise` | tile “PC total” | first tile in website order | yes: the total / due / balance as the website puts it first | — | tile row figures one size |
| 8 | `pc.officer-wise` (view) | tile “PC total” | first tile in website order | yes: the total / due / balance as the website puts it first | — | long title on 2 lines (was cut); tile row figures one size |
| 9 | `pc.summary` (view) | tile “PC total” | first tile in website order | yes: the total / due / balance as the website puts it first | Sabse zyada rakam wale officers → `total` ✓<br>Cash vs Cash nahi → `total` ✓<br>Given by ke hisaab se → `total` ✓<br>Checked vs Unchecked → `total` ✓ | tile row figures one size |
| 10 | `tds-register` | tile “Individual TDS cut” | first tile in website order | partly: a count first; to deposit 3rd | All individuals (295) → `credited` ✗ wants `to_deposit` | tile row figures one size |
| 11 | `salary-tds-pending` | tile “Salary TDS to deposit” | first tile in website order | yes: the total / due / balance as the website puts it first | 159 slips → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 12 | `tax-summary` | tile “GST on purchases” | first tile in website order | yes: the total / due / balance as the website puts it first | GST on purchase bills (568) → `document_subtotal` ✗ wants `document_tax`<br>Party withholding / remittance / reten → `amount` ✓<br>Govt receipt deductions & settlements  → `gross` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 13 | `register.govt-receipts` | tile “Cash received (period)” | first tile in website order | yes: the total / due / balance as the website puts it first | Receipt positions as of the end date ( → `recorded_gross` ✗ wants `recorded_net`<br>Receipts, settlements & reversals in t → `gross` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 14 | `register.daily-kharch` | tile “Daily kharch” | first tile in website order | yes: the total / due / balance as the website puts it first | Every Daily Kharch entry (minus rows = → `amount` ✓<br>By site (original site) (0) → `daily_kharch` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 15 | `register.salary` | tile “Payslips” | first tile in website order | partly: a count first; Net payable 9th | Every payslip (575) → `gross` ✗ wants `residual_due (or net_payable)`<br>Salary payments (352) → `amount` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 16 | `register.labour` | tile “Kul kaam ki rakam” | first tile in website order | yes: the total / due / balance as the website puts it first | Labour Register (605) → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 17 | `register.fee` | tile “Entries” | first tile in website order | partly: a count first; Kul (dena hai) 4th | Fee Register (20) → `fees` ✗ wants `amount` | tile row figures one size |
| 18 | `register.kiraya` | tile “Istemal” | first tile in website order | partly: a count first; Bill baaki 3rd | Kiraya Register (63) → `cut` ✗ wants `amount` | long title on 2 lines (was cut); tile row figures one size |
| 19 | `register.trip` | tile “Trip” | first tile in website order | partly: a count first; Bill baaki 3rd | Trip Register (128) → `cut` ✗ wants `amount` | tile row figures one size |
| 20 | `register.other-expenses` | tile “Total cost” | first tile in website order | yes: the total / due / balance as the website puts it first | Every cost entry (minus rows = reversa → `amount` ✓<br>By cost type (8) → `corrections` ✗ wants `amount`<br>By site (original site) (7) → `supplier_bills` ✗ wants `total` | long title on 2 lines (was cut); tile row figures one size |
| 21 | `register.roznamcha` | tile “Count” | first tile in website order | partly: a count first; Total Amount 2nd | Roznamcha Register (66) → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 22 | `register.p2-deals` | tile “Count” | first tile in website order | partly: a count first; Total Amount 2nd | P2 Deals Register (80) → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 23 | `expense.summary` | tile “Total cost” | first tile in website order | yes: the total / due / balance as the website puts it first | By cost type (8) → `corrections` ✗ wants `amount`<br>By site (original site) (7) → `supplier_bills` ✗ wants `total`<br>Every cost entry (minus rows = reversa → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 24 | `expense.by-site` (view) | tile “Total cost” | first tile in website order | yes: the total / due / balance as the website puts it first | By site (original site) (7) → `supplier_bills` ✗ wants `total`<br>By cost type (8) → `corrections` ✗ wants `amount`<br>Every cost entry (minus rows = reversa → `amount` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 25 | `expense.by-category` (view) | tile “Total cost” | first tile in website order | yes: the total / due / balance as the website puts it first | By category (418) → `amount` ✓<br>By cost type (8) → `corrections` ✗ wants `amount`<br>Every cost entry (minus rows = reversa → `amount` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 26 | `expense.monthly-trend` (view) | tile “Total cost” | first tile in website order | yes: the total / due / balance as the website puts it first | By month (5) → `supplier_bills` ✗ wants `total`<br>By cost type (8) → `corrections` ✗ wants `amount`<br>Every cost entry (minus rows = reversa → `amount` ✓ | period line fits (was cut); tile row figures one size |
| 27 | `expense.cash-vs-accrual` (view) | tile “Total cost (accrual)” | first tile in website order | yes: the total / due / balance as the website puts it first | Cost vs money out, type by type (9) → `cost` ✓<br>Money out that is not cost (3) → `amount` ✓<br>Every money-out entry (bank + cash) (2 → `amount` ✓<br>Every cost entry (minus rows = reversa → `amount` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 28 | `expense.top-expenses` (view) | tile “Total cost” | first tile in website order | yes: the total / due / balance as the website puts it first | Largest cost entries (30) → `amount` ✓<br>By cost type (8) → `corrections` ✗ wants `amount` | period line fits (was cut); tile row figures one size |
| 29 | `expense.by-party` (view) | tile “Total cost” | first tile in website order | yes: the total / due / balance as the website puts it first | By party (unlinked = no party on the e → `supplier_bills` ✗ wants `total`<br>By cost type (8) → `corrections` ✗ wants `amount`<br>Every cost entry (minus rows = reversa → `amount` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 30 | `expense.checking-status` (view) | tile “Total cost” | first tile in website order | yes: the total / due / balance as the website puts it first | By checking status (3) → `amount` ✓<br>Every cost entry (minus rows = reversa → `amount` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 31 | `expense.daily` (view) | tile “Total cost” | first tile in website order | yes: the total / due / balance as the website puts it first | By day (monthly salary / interest sit  → `supplier_bills` ✗ wants `total`<br>Every cost entry (minus rows = reversa → `amount` ✓ | period line fits (was cut); tile row figures one size |
| 32 | `roznamcha.wallet-balances` | tile “total wallets” | first tile in website order | partly: a count first; total balance 2nd | Breakdown (48) → `opening_balance` ✗ wants `current_balance`<br>Sources (257) → `amount` ✓<br>Reconciliation (49) → `opening` ✗ wants `closing` | tile row figures one size |
| 33 | `roznamcha.transfers-summary` (view) | tile “total wallets” | first tile in website order | partly: a count first; total balance 2nd | Breakdown (45) → `transfer_amount` ✓<br>Sources (257) → `amount` ✓<br>Reconciliation (49) → `opening` ✗ wants `closing` | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 34 | `roznamcha.site-expenses` | tile “expense count” | first tile in website order | partly: a count first; net spent 4th | Sites (3) → `gross_spent` ✗ wants `net_spent`<br>Expenses (66) → `amount` ✓ | tile row figures one size |
| 35 | `roznamcha.staff-expenses` (view) | tile “expense count” | first tile in website order | partly: a count first; net spent 4th | Staff (0) → `—` ✓<br>Expenses (0) → `—` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 36 | `roznamcha.pending-expenses` (view) | tile “expense count” | first tile in website order | partly: a count first; unchecked amount 8th | Sites (3) → `gross_spent` ✗ wants `net_spent`<br>Expenses (66) → `amount` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 37 | `full.financial.receipts-analysis` | tile “Cash received (period)” | first tile in website order | yes: the total / due / balance as the website puts it first | Receipt positions as of the end date ( → `recorded_gross` ✗ wants `recorded_net`<br>Receipts, settlements & reversals in t → `gross` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 38 | `salary.site-cost-summary` | tile “Sites” | first tile in website order | partly: a count first; Due 6th | Sites (2) → `gross_salary_cost` ✗ wants `salary_due` | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 39 | `salary.staff-ledger-summary` | tile “Staff” | first tile in website order | partly: a count first; Closing due 4th | Staff (485) → `opening_salary_balance` ✗ wants `balance`<br>Source entries behind these figures ·  → `entitlement_after_dated_recovery` ✓<br>Source entries behind these figures ·  → `issued` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 40 | `salary.payment-status` | tile “Payslips” | first tile in website order | partly: a count first; Arrears due 6th (no money tile before it) | Salary Slips (575) → `net_salary` ✗ wants `balance`<br>Opening Arrears (7) → `net_salary` ✗ wants `balance` | period line fits (was cut); tile row figures one size |
| 41 | `register.salary-payments` (view) | tile “Count” | first tile in website order | partly: a count first; Total Amount 2nd | Salary Payments Register (352) → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 42 | `salary.ctc-site-wise` | tile “Gross salary” | first tile in website order | yes: the total / due / balance as the website puts it first | Breakdown (2) → `gross` ✓<br>Source entries behind these figures ·  → `gross` ✓ | period line fits (was cut); tile row figures one size |
| 43 | `salary.ctc-month-wise` (view) | tile “Gross salary” | first tile in website order | yes: the total / due / balance as the website puts it first | Breakdown (7) → `gross` ✓<br>Source entries behind these figures ·  → `gross` ✓ | period line fits (was cut); tile row figures one size |
| 44 | `salary.ctc-period-wise` (view) | tile “Gross salary” | first tile in website order | yes: the total / due / balance as the website puts it first | Breakdown (461) → `gross` ✓<br>Source entries behind these figures ·  → `gross` ✓ | long title on 2 lines (was cut); period line fits (was cut); tile row figures one size |
| 45 | `quick.people.staff-advance` | tile “staff count” | first tile in website order | no: the 481-line table comes before the tiles; total salary due is a late tile | TABLE (481) → `salary_earned` ✗ wants `salary_due (or combined_net)`<br>SOURCES (621) → `—` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 46 | `category-kharch` | tile “Kharch total” | first tile in website order | yes: the total / due / balance as the website puts it first | Categories (0) → `daily_kharch` ✗ wants `total`<br>Har entry (0) → `amount` ✓<br>Payment (wallet se individual ko; tota → `amount` ✓ | long title on 2 lines (was cut); tile row figures one size |
| 47 | `wallet-ledger` | tile “Opening” | first tile in website order | partly: Opening first; Closing balance 5th | Entries (203) → `credit` ✗ wants `balance` | long title on 2 lines (was cut); tile row figures one size |
| 48 | `staff-ledger` | tile “Salary entitled” | first tile in website order | partly: Salary entitled first; Closing balance 5th (Status DUE 6th) | Entries (6) → `debit` ✗ wants `balance` | long title on 2 lines (was cut); tile row figures one size |

Shared renderer: no new presentation issue in this group. The Phase 70–72 fixes cover it: long titles on 2 lines, tile labels up to 3 lines, sentence tiles full width, long table names on their own line, and one figure size per tile row. Probe at 360×740, light + dark, 48 screens: 0 hero figures cut, 0 elements past the right edge, 0 titles cut.

## Labour / Salary / Wallet / Kharch / P2 / Govt sense checks (Phase 73)

Test-side only (`scripts/p73/sense73.py`, `cross73.py`; never in the app), read-only, on recordings. Failures are in WEBSITE-FINAL “numbers to check” NC-15…NC-22, with the website's text quoted where it explains.

| Report | Checks (totals, flows, salary / advance / TDS / wallet / kharcha / P2 sums) | Result |
|---|---|---|
| `p2.deal-summary` | 3 | fail 3 |
| `p2.pending` | 3 | fail 1, pass 2 |
| `p2.receipts` | 0 | no totals / ledger figures (empty PC period, choice-first party statement) |
| `p2.commission-cost` | 0 | no totals / ledger figures (empty PC period, choice-first party statement) |
| `p2.party-statement` | 0 | no totals / ledger figures (empty PC period, choice-first party statement) |
| `pc.register` | 1 | pass 1 |
| `pc.site-wise` | 1 | pass 1 |
| `pc.officer-wise` | 1 | pass 1 |
| `pc.summary` | 1 | pass 1 |
| `tds-register` | 4 | fail 1, pass 3 |
| `salary-tds-pending` | 1 | skip 1 |
| `tax-summary` | 4 | pass 4 |
| `register.govt-receipts` | 2 | pass 2 |
| `register.daily-kharch` | 2 | pass 2 |
| `register.salary` | 7 | pass 7 |
| `register.labour` | 1 | pass 1 |
| `register.fee` | 2 | pass 2 |
| `register.kiraya` | 1 | pass 1 |
| `register.trip` | 1 | pass 1 |
| `register.other-expenses` | 5 | fail 2, pass 2, skip 1 |
| `register.roznamcha` | 0 | no totals / ledger figures (empty PC period, choice-first party statement) |
| `register.p2-deals` | 0 | no totals / ledger figures (empty PC period, choice-first party statement) |
| `expense.summary` | 5 | fail 2, pass 2, skip 1 |
| `expense.by-site` | 5 | fail 2, pass 2, skip 1 |
| `expense.by-category` | 4 | fail 1, pass 2, skip 1 |
| `expense.monthly-trend` | 5 | fail 2, pass 2, skip 1 |
| `expense.cash-vs-accrual` | 7 | pass 5, skip 2 |
| `expense.top-expenses` | 3 | pass 3 |
| `expense.by-party` | 5 | fail 2, pass 2, skip 1 |
| `expense.checking-status` | 3 | pass 2, skip 1 |
| `expense.daily` | 4 | fail 2, pass 1, skip 1 |
| `roznamcha.wallet-balances` | 5 | pass 5 |
| `roznamcha.transfers-summary` | 4 | pass 4 |
| `roznamcha.site-expenses` | 5 | pass 5 |
| `roznamcha.staff-expenses` | 2 | pass 2 |
| `roznamcha.pending-expenses` | 5 | pass 5 |
| `full.financial.receipts-analysis` | 2 | pass 2 |
| `salary.site-cost-summary` | 3 | pass 3 |
| `salary.staff-ledger-summary` | 6 | fail 1, pass 5 |
| `salary.payment-status` | 4 | pass 4 |
| `register.salary-payments` | 1 | pass 1 |
| `salary.ctc-site-wise` | 5 | pass 5 |
| `salary.ctc-month-wise` | 5 | pass 5 |
| `salary.ctc-period-wise` | 5 | pass 5 |
| `quick.people.staff-advance` | 4 | pass 4 |
| `category-kharch` | 5 | pass 5 |
| `wallet-ledger` | 1 | pass 1 |
| `staff-ledger` | 3 | pass 3 |

Cross-report (salary due / paid / gross / CTC / advance / TDS, total cost, P2, govt, wallets, per staff, per wallet): fail 5, info 4, pass 40. All: fail 24, info 4, pass 156, skip 11.

## Live re-run (Phase 73, website awake 19 Dec 2026)

Snapshot refreshed read-only (`record.py` owner-core + owner-deep + summary-dashboard + the 8 choice-first reports with a valid choice). The Phase 70–73 sense checks were re-run on it.
- All of NC-1…NC-22 still hold, with the same figures. NC-15 is now 65,403.00, because total cost went +3.00.
- One new item, NC-23: challans still to bill, 35,490.82 vs 34,447.62, now on the same end date.
- Results: 70: 101 pass / 10 fail · 71: 148 / 13 · 72: 133 / 8 · 73: 155 / 26.
- See WEBSITE-FINAL "numbers to check — live status".
