# "TDS deposited" — jaanch with a real entry (pocket 10, 2026-11-28, preview, throwaway company ST7301)

Plan section 9: one TEST supplier bill with TDS, then a deposit of that TDS by the app's own route; the amount must be the same in Audit (CA), the supplier ledger, the Bank Book and the CA's Excel / Tally file.

## The route on screen (it exists; no new screen was made)

1. Bill form (`/bills/:id/edit`) → box **"Tax withheld (TDS)"** (`bill-withholding-amount`). The party is then owed bill − TDS.
2. The checker passes the bill.
3. Bill page (`/bills/:id`) → **"Deposit TDS"** (`bill-remit-withholding`, needs the payment right; API `POST /api/supplier-settlements/bills/{id}/withholding-remittances`): date, amount, bank, challan reference, reason.
4. The bill goes back to Checking; the person who deposited cannot pass it.

## Result: journey `backend/tests/tools/p10_tds_deposit_journey.py` = 51 / 51 (journal `test_reports/pocket10/journey_022111.json`)

Bill 10,000 with TDS 200, deposits 120 + 80:

| Where | After the bill | After deposit 120 | After deposit 80 |
|---|---|---|---|
| Bank Book ("TDS deposited" debit lines, challan reference, linked to the bill) | no bank money | −120 | −80 |
| Audit (CA) → "FD placed and TDS deposited" | — | +120 | +80 |
| CA Master Book → "TDS with Govt": cut / deposited / still to deposit | 200 / 0 / 200 | 200 / 120 / 80 | 200 / 200 / 0 |
| Supplier ledger: party owed / TDS to deposit | 9,800 / 200 | 9,800 / 80 | 9,800 / 0 |
| Supplier report + Tax report | same as ledger | same | same |
| Total Expense | +10,000 | no change (a deposit is not a new cost) | no change |
| CA Excel | — | both deposits in "TDS with Govt" and "Entries · FD placed and TDS deposited" | |
| Tally file (balanced every time) | Purchase: party 9,800 + TDS Payable 200 | Payment: TDS Payable 120 = bank 120 | Payment: TDS Payable 80 = bank 80 |

14 refusals tried, each wrote nothing: before the bill is checked; checker and site supervisor (no right, 403); more than the TDS; dated before the bill; no reference; no reason; unknown bank; zero; the depositor passing his own bill; a second deposit while the bill waits in Checking; same reference twice on the same bank; above what is left; when nothing is left.

Small tests: `backend/tests/test_tds_audit_switch_iter301.py` (3). Independent test: iteration_296, 0 defects (`backend/tests/test_p10_iter296.py`).

## What was wrong and is now fixed

1. **Bill edit threw away the Audit switch.** The form sent it, the server did not save it. Now saved (`routers/transactions.py` update_bill); a save that does not send the switch keeps what the bill has.
2. **A challan's Audit switch was lost on its bill** (`receipt_invoicing.py`). Now it stays ON on the bill.
3. **A bill with TDS but no GST was silently missing from the CA's TDS sheet** (the sheet counts only In Audit bills), while its deposit was in the Bank Book and in Audit. Now:
   - typing TDS on the bill form turns the Audit switch ON and says why (`bill-tds-audit-note`); switching it OFF again shows an amber warning;
   - the TDS sheet says "Not counted above: N bill(s) with TDS … not In Audit; TDS deposited on them …" and the CA book's "To put right" list names it (`ca_book/reports.py`).
4. **Editing a bill made from a challan failed on screen** ("linked invoice terms cannot be rewritten"): the form quietly put the default stage on the lines. The form no longer touches the lines of a challan / Labour Register bill (`BillFormPage.js` linkedLines).
5. Words: "Tax withheld (TDS)", "Deposit TDS", "TDS deposited", "TDS still to deposit" (bill page, ledger). Refusals in plain words: "TDS deposit date cannot be before the bill date", "TDS deposit is more than the TDS still to deposit on this bill", "This bill is waiting in Checking. Get it checked, then deposit its TDS", "This reference is already used for a TDS deposit from this bank account".

## Seen, NOT changed (owner to decide)

- **Total Party Dues card** (Company Insights) does not take TDS off: bill 10,000 with TDS 200 shows the party 10,000 DUE; ledger / Dues Book / Outstanding Payables show 9,800. Written in `DUES_BOOK_MILAAN.md` case 4. Card left as is (owner's rule).
- **CA Master Book "Bank Book check" line is missing in ST7301**: Audit's bank total = Bank Book (matches), but the CA book lists bank money received as Govt receipts + other money received only. P2 money received by bank / UPI (ST7301: 88,000) is kept out of Audit by the earlier P2 rule, so the CA book does not print its "totals match the Bank Book" line there. Nothing wrong is printed; the line is simply absent. Was so before pocket 10.
- **A TDS deposit can be dated after today** (read from code, not tried): the server checks only "not before the bill date". Ordinary supplier payments have the same freedom. P2 cancels got a "not after today" rule in pocket 9.
- **A deposit cannot be undone on screen**: there is no cancel / reverse for a TDS deposit (retention release has one). A wrong deposit can only be balanced by depositing less later.
- A non-audit bill's deposit still shows in Audit → "FD placed and TDS deposited" and in Tally (it is bank money); only the TDS sheet leaves it out, and now says so.

## Left in ST7301 (TEST P10 TDS Supplier; nothing deleted)

- BILL00127: 10,000, TDS 200, deposited 180 (P10-UI-CHLN-1 150, tester P10-IT296-… 20, screen P10-SCREEN-0001 10), **20 still to deposit**, checked: ready for a screen test of "Deposit TDS".
- BILL00137: 2,000, TDS 25 typed on the bill form on screen, In Audit, nothing deposited.
- BILL00128–00133: three runs of the journey (10,000 / TDS 200 and 5,000 / TDS 50 each), all TDS deposited, all checked.
- BILL00134–00136: small 1,000 bills of the switch tests, checked.
- Bank S4T19358 is 930 lower in all (TDS deposits of the runs).
