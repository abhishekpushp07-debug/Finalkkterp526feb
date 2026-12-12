# Aggregate All Expense

_App Phase 0 · Gold (reports & books) · Company Report aur Current Insights_

## 1. Kahan hai
Menu → Dashboard · `/dashboard` · website par: Company Insights → 'Aggregate All Expense Report' card

## 2. Mission
Period ka har kharche ka head (Bills, payments, P2, interest, Daily Kharch, wallet, salary, Govt) jo jud kar Total Expense banta hai.

## 3. Intention
Dekhna ki paisa kis head me kitna gaya, aur total ka milaan.

## 4. Screenshots
![website laptop](../shots/company-insights.expenses-laptop.jpg)
![website phone](../shots/company-insights.expenses-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/company-insights.expenses.jpg)

## 5. Definitions
- **Kaise padhein** — 1 = 2 se 9 ka jod. 'Reconciliation Check' me MATCHES TOTAL aana chahiye. Special Expense alag hai, total me nahi. Supplier Payments sirf jaankari.
- **1. Total Expense (Sum of 2 to 9)** — Bills + Payments + P2 + Interest + Kharch + Wallet + Salary + Govt Expense · ST7301: ₹98,46,776.20
- **Total Expense + Special Expense** — Sirf dekhne ke liye · ST7301: ₹98,46,776.20
- **Supplier Payments (Info Only)** — Excluded from Total — already counted in Bills · ST7301: ₹50,26,881.00
- **Table: 10 expense heads** — Columns: No, Expense head, What is counted, Amount, % of total
- **Table: ** — Columns: Head, Amount
- **Filter: From** — Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj).
- **Filter: To** — From ke saath hi bharein: dono ya koi nahi.

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026
> Owner Home → 'Aggregate All Expense' kholta hai (pipeline `GET /api/owner-app/v1/reports/company-insights.expenses`).
> Screen par: 1. Total Expense (Sum of 2 to 9) = ₹98,46,776.20 · Total Expense + Special Expense = ₹98,46,776.20 · Supplier Payments (Info Only) = ₹50,26,881.00
> Table '10 expense heads' ki pehli line: No 2, Expense head Bills (Excl. Transfer), What is counted Site-to-site transfer bills excluded · all active sites, Amount ₹77,84,163.02, % of total 79.1%
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**10 expense heads** (ST7301, pehli 5 of 10 rows)

| No | Expense head | What is counted | Amount | % of total |
|---|---|---|---|---|
| 2 | Bills (Excl. Transfer) | Site-to-site transfer bills excluded · all active sites | ₹77,84,163.02 | 79.1% |
| 3 | Non-supplier payments | Supplier ke alawa individuals ko payment (bank, cash, wallet) · supplier ka payment kharcha nahi | ₹7,97,420.50 | 8.1% |
| 3a | Staff Advance (Diya − Wapsi) | Staff ko diya advance usi din kharcha · wapas aaya usi din minus · salary se kata hissa salary me pehle se kam | ₹65,400.00 | 0.7% |
| 4 | P2 Commission | P2 deals ka commission · cancel hui deal ka minus bhi isi me | ₹7,290.00 | 0.1% |
| 5 | Interest Paid (Byaaj Diya) | Loan payment ka byaaj hissa · reversal / lender refund minus · mool kabhi kharcha nahi | ₹928.00 | 0.0% |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| From | `date_from` | date | — | — | — | — | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
| To | `date_to` | date | — | — | — | — | From ke saath hi bharein: dono ya koi nahi. |

Drill-only (app khud bhejta hai): `no`

### Levels
Company (heads)

Report check: **Test company me data nahi (nothing_to_compare)**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.simple_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Period ka data na aaye to saaf line. Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number.

### Pipeline
- `GET /api/owner-app/v1/reports/company-insights.expenses`
- `GET /api/owner-app/v1/check/company-insights.expenses`

## 8. Checklist
- [ ] Home / Aur reports par 'Aggregate All Expense' sahi jagah (#10) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (heads)' tap se khulta hai.
- [ ] Report check: Test company me data nahi (nothing_to_compare).
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
