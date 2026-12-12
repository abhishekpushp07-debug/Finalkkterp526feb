# Salary Payments Register

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Detailed Reports · `/reports/detailed` · website par: /reports/detailed → Salary Payments

## 2. Mission
Website ki Detailed Reports → Salary Payments: wahi entries, wahi jod.

## 3. Intention
Website ki Detailed Reports → Salary Payments: wahi entries, wahi jod.

## 4. Screenshots
![website laptop](../shots/register.salary-payments-laptop.jpg)
![website phone](../shots/register.salary-payments-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.salary-payments.jpg)

## 5. Definitions
- **Kaise padhein** — Card wale tab: har entry ek line (nayi upar). Report-screen wale tab (Loans, FD / BG, Other Expenses): website ke tiles aur tables.
- **Count** — Screen ka figure · ST7301: 340
- **Total Amount** — Screen ka figure · ST7301: ₹11,42,226.08
- **Payouts** — Screen ka figure · ST7301: ₹12,13,028.58
- **Reversals** — Screen ka figure · ST7301: −₹70,802.50
- **Table: Salary Payments Register (340)** — Columns: Number, Date, Party, Site, Type, Amount, Checking
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = is financial year ki 1 April (website ka 'This FY').
- **Filter: To** — Khaali = aaj.
- **Filter: Checking** — Khaali = sab (website ka 'all').
- **Filter: Staff** — Website ki staff list (`/api/detailed-reports/filter-options/staff`).
- **Filter: Salary month** — YYYY-MM.
- **Filter: Payment mode** — Khaali = sab.
- **Filter: Search** — Website ka apna search box (number, party, remarks).

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026
> Owner Home → 'Salary Payments Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.salary-payments`).
> Screen par: Count = 340 · Total Amount = ₹11,42,226.08 · Payouts = ₹12,13,028.58 · Reversals = −₹70,802.50
> Table 'Salary Payments Register (340)' ki pehli line: Number SPAY00338/2026-27, Date 2026-12-12, Party TEST R21 Y 5cad7, Site S1 Site 100%, Type Payout · 2026-08
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Salary Payments Register (340)** (ST7301, pehli 5 of 100 rows)

| Number | Date | Party | Site | Type | Amount |
|---|---|---|---|---|---|
| SPAY00338/2026-27 | 2026-12-12 | TEST R21 Y 5cad7 | S1 Site 100% | Payout · 2026-08 | ₹9,000.00 |
| SPAY00323/2026-27 | 2026-12-12 | TEST BF B fc02c | S1 Site 100% | Payout · 2026-09 | ₹15,000.00 |
| SPAY00320/2026-27 | 2026-12-12 | TEST BF A 5db7a | S1 Site 100% | Payout · 2026-09 | ₹20,000.00 |
| SPAY00318/2026-27 | 2026-12-12 | TEST HZ Marked 980df | S1 Site 100% | Payout · 2026-10 | ₹100.00 |
| SPAY00337/2026-27 | 2026-12-12 | TEST BF B 3b588 | S1 Site 100% | Payout · 2026-09 | ₹15,000.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = aapki sab sites (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali = is financial year ki 1 April (website ka 'This FY'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Checking | `checked` | choice | — | Checked, Unchecked | — | — | Khaali = sab (website ka 'all'). |
| Staff | `staff` | multi | — | — | — | — | Website ki staff list (`/api/detailed-reports/filter-options/staff`). |
| Salary month | `month` | text | — | — | — | — | YYYY-MM. |
| Payment mode | `modes` | multi | — | Cash, Bank, UPI, Cheque, NEFT, RTGS | — | — | Khaali = sab. |
| Search | `keyword` | text | — | — | — | — | Website ka apna search box (number, party, remarks). |
| Amount from | `amount_min` | number | — | — | — | — |  |
| Amount up to | `amount_max` | number | — | — | — | — |  |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Company (tiles) → Entry

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.detailed_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to 'Is filter me kuch nahi.'

### Pipeline
- `GET /api/owner-app/v1/reports/register.salary-payments`
- `GET /api/owner-app/v1/check/register.salary-payments`

## 8. Checklist
- [ ] Home / Aur reports par 'Salary Payments Register' sahi jagah (#70) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Checking' (`checked`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Staff' (`staff`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Salary month' (`month`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Payment mode' (`modes`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`keyword`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount from' (`amount_min`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount up to' (`amount_max`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
