# Aggregate All Expense — jaanch ka nateeja (Pocket 7, 2026-11-28)

Read-only jaanch: FU1750, JO2026, WA2606, NI0901, ST7301. Paanch period: aaj, is mahine, pichhla saal (1 Apr 2025 – 31 Mar 2026), apni chuni tareekh (10 Jun – 20 Sep 2026), is saal.
Scripts: `backend/tests/tools/aggregate_check.py`, `aggregate_entries_check.py`, `aggregate_interest_check.py`, `aggregate_site_check.py`. Nateeje: `/app/test_reports/aggregate_*pocket7*.json`.

## 1. Jo galat nikla aur theek hua

**Popup me do head gayab the.** Total Expense me 26 Nov ke niyam se do cheezein judti hain jinka popup me koi card nahi tha:
- **2a. Advance to Supplier (Not Yet Adjusted)**: supplier ko bill + challan se zyada diya paisa.
- **2b. Site Transfer Kharcha**: chuni hui sites ke bahar ki site se aaya maal (ek site chunne par ya inactive site se aaye maal par).

Asar: jis period me supplier advance tha, popup me heads ka jod total se kam aata tha aur laal **MISMATCH** dikhta tha. Total sahi tha, sirf card gayab tha.
Saboot (ST7301, TEST supplier ko Rs 500 bina bill): pehle heads 1,09,376.35 / total 1,09,876.35 = MISMATCH; ab 10 heads, 2a = Rs 500, **MATCHES TOTAL**. FU1750 Site B akela: transfer kharcha 4,800 ab head me.
Badla: `ExpenseAggregateModal.jsx` (do optional head), `routers/reports_simple.py` (ek nayi key `supplier_advance_in_total`). Koi number nahi badla. Test: `backend/tests/test_aggregate_heads_iter297.py` (4 pass).

## 2. Har head = uski apni entries (sab barabar)

| Head | Apni entries | Nateeja |
|---|---|---|
| Bills | Supplier challan + Supplier bill − "bill ne challan ki jagah li" | barabar |
| Advance to Supplier | Advance to supplier | barabar |
| Non-supplier payments | Payment to staff / labour ... (bank, cash, wallet) | barabar |
| Staff advance | Staff advance not yet adjusted | barabar |
| PC | PC (sirf total) | barabar |
| P2 Commission | P2 commission | barabar |
| Daily Kharch / Wallet | Daily Kharch / Wallet kharch (category) | barabar |
| Salary | Salary earned (+ purana cash-basis salary) | barabar |
| BG Charges | BG charges | barabar |
| Govt Expense | Government deduction (TDS / GST / other) | barabar |
| Interest | Loan-wise interest (interest_accrued ki entries) | barabar |

Heads ka jod = popup ka Total = Company Insights ka "Total Expense" card: paanchon company, paanchon period me farq 0.

## 3. Farq ki line: Aggregate ka Total vs Current Status card ka Total Expense

**Aggregate Total = Current Status card ka Total Expense + Loan interest + FD principal loss + bina-site wale staff ki salary.**

Yeh teen company-level kharche hain (kisi site par nahi lagte), isliye Current Status ke site-jod wale card me nahi aate; wahan interest alag "Interest accrued" me dikhta hai.

| Company · period | Aggregate | Current Status card | Farq | Farq kis ka |
|---|---|---|---|---|
| FU1750 · is saal | 1,72,035.46 | 1,68,218.83 | 3,816.63 | loan interest |
| FU1750 · is mahine | 1,50,724.73 | 1,50,150.00 | 574.73 | loan interest |
| FU1750 · pichhla saal | 79.65 | 0.00 | 79.65 | interest 78.65 + FD principal loss 1.00 |
| FU1750 · chuni tareekh | 5,269.46 | 2,938.82 | 2,330.64 | loan interest |
| JO2026 · pichhla saal | 1,00,342.46 | 98,000.00 | 2,342.46 | loan interest |
| WA2606 · is mahine | 39,807.28 | 39,792.00 | 15.28 | loan interest |
| ST7301, NI0901 | barabar | barabar | 0 | |

Koi number galat nahi; dono card apne-apne niyam par sahi hain.

## 4. Owner ke dekhne layak baatein (badla nahi)

- **Aaj ka total minus ho sakta hai.** WA2606 me aaj PC −234.56 hai: purani PC entry aaj reverse hui; reversal apni tareekh par minus line hota hai. Mahine ka PC 0 hai, yaani sahi.
- **Popup ke kuch chhote shabd purane hain**, number sahi: "8. Salary Expense — Salary payments made" (asal me salary *earned* ginti hai), "5. Interest Accrued — period_end in range" (asal me din-ba-din bana interest), "4. P2 Commission — Active P2 deals" (cancel ki contra bhi ginti hai). Owner chahe to shabd badle ja sakte hain.
- Popup ke From–To aur Excel / PDF chalte hain; PDF / Excel me bhi ab 2a / 2b line aati hai. Ulta range par "From taarikh, To taarikh se pehle honi chahiye".
