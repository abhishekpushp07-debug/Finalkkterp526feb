# Dues & Advance Book — milaan with the old screens (done once while building, 2026-11-28, preview data)

Plan rule: the book follows each individual's own ledger. Any difference from "Total Party Dues" (Company Insights card) and the Outstanding pages is shown to the owner with its reason. **No old screen or number was changed.**

Checked read-only on every preview company, "Shuru se 28 Nov 2026 tak". Script (read-only): `/app/backend/tests/tools/dues_book_milaan.py` (book vs `/api/simple-reports/company/total-party-dues` vs `/api/outstanding/payables`).

## Result

| Company | Book: Kul Dues / Kul Advance | Total Party Dues card (net) | Individuals equal / differ |
|---|---|---|---|
| ST7301 | 3,06,719.40 / 0 | −3,06,719.40 | 74 / 0 |
| NI0901 | 8,100 / 0 | −8,100 | 13 / 0 |
| FU1750 | 1,97,688.78 / 0 | −1,10,038.42 | 1 / 5 |
| JO2026 | 2,40,142.46 / 0 | −65,800 | 0 / 3 |
| WA2606 | 52,918.28 / 2,620 | −25,283 | 5 / 11 |

- **Supplier, Subcontractor, Labour contractor: book = card = Outstanding Payables, to the rupee, in every company.**
- Every book figure = that individual's ledger closing (tested per individual and per site).

## Why the card differs (only these three cases)

1. **Lender.** The card adds only the money we paid to the lender; it does not count the loan taken (mool) or the byaaj. So the card shows a lender as ADVANCE. The ledger and the book show what we still owe.
   Example FU1750 "B1StaffLender Lender": card +8,550 ADVANCE; ledger and book 75,423.03 DUES.
2. **Staff.** The card shows a staff member twice: under "staff" (only payments, so ADVANCE) and again under "staff (salary)" (slip salary − salary paid). The book shows one line from the staff ledger.
   Example JO2026 "Pooja": card "staff" +49,000 ADVANCE and "staff (salary)" −98,000 DUE; book 98,000 DUES.
3. **Opening baaki.** The card does not count a party's opening balance.
   Example FU1750 "Hhhh": opening dues 555; card 0; book 555 DUES.

4. **TDS cut on a bill** — FIXED 2026-11-30 (owner: "card me bill TDS ko sahi tarah ginwao"): card, its popup and the "Dues — type" popups now take bill TDS off (Status = Paid − (Bill − Bill TDS)); ST7301 trade parties equal to the ledger 125/125. Old note: (found in pocket 10, 2026-11-28; at the time of the table above no preview bill had TDS). The card is bills − payments: it does not take the TDS off. The ledger, the book and Outstanding Payables do.
   Example ST7301 "TEST P10 TDS Supplier": bill 10,000 with TDS 200 → card +10,000 DUE; ledger, book and Outstanding Payables 9,800. After the party is paid his 9,800 the card would still show 200 DUE, although that 200 goes to the Govt (TDS deposit), not to the party.
   So the line above ("Supplier, Subcontractor, Labour contractor: book = card") holds only for parties without TDS on a bill.

## Other things seen (not changed)

- The card's type → party → site figures do not use its date filter (the bills / payments sums have no date match); they are always whole-life.
- Outstanding Payables lists only parties with pending > 0 and also rows named "BG Charges - …" (unpaid BG charges; ST7301 ₹14,160). Those are not individuals, so they are not in the book.
- Outstanding Payables has no lender or staff salary rows.

## For the owner to decide (nothing done)

- Should the "Total Party Dues" card follow the ledger for Lender / Staff / opening baaki (its numbers would change: before / after would be shown first)?


## 2026-11-30 (later) — ALL FIXED: the Total Party Dues card now IS the ledger
Owner: "Lender, Staff aur opening baaki me bhi ledger jaisa gino" + choices: lender = full ledger baaki (principal + interest shown apart);
card total = Dues & Advance Book way (Kul Dues; advance apart, never netted). New `backend/party_dues_card.py` (positions engine, from the
beginning to today) feeds the Insights "Dues — type" cards, "Total Dues", the Total Party Dues popup and the "Dues — type" popups.
Every party of every company = Dues & Advance Book (tests/test_party_dues_ledger_iter340.py).
