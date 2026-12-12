# Salary Register

_App Phase 0 · Gold (reports & books) · Saare Register_

## 1. Kahan hai
Home → Saare Register · `/salary/reports` · website par: /salary → Reports → S01 Salary Register (+ /reports/detailed → Salary Payments)

## 2. Mission
Har payslip: kamaai, katauti, Salary TDS, net payable, paid, due; aur har salary payment (payout / reversal).

## 3. Intention
Har payslip: kamaai, katauti, Salary TDS, net payable, paid, due; aur har salary payment (payout / reversal).

## 4. Screenshots
![website laptop](../shots/register.salary-laptop.jpg)
![website phone](../shots/register.salary-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.salary.jpg)

## 5. Definitions
- **Kaise padhein** — Net payable − Paid = Due. Employer PF / ESI CTC me judte hain, staff ko milne wale me nahi. Payment list Detailed Reports ke haq se.
- **Payslips** — Screen ka figure · ST7301: 546
- **Staff** — Screen ka figure · ST7301: 432
- **Gross** — Screen ka figure · ST7301: ₹1,33,28,207.61
- **Employee deductions** — Screen ka figure · ST7301: ₹2,45,772.70
- **Salary TDS cut** — Screen ka figure · ST7301: ₹1,43,150.20
- **Salary TDS deposited** — Screen ka figure · ST7301: ₹26,730.00
- **Salary TDS to deposit** — Screen ka figure · ST7301: ₹1,16,420.20
- **Advance recovered** — Screen ka figure · ST7301: ₹25,503.36
- **Net payable** — Screen ka figure · ST7301: ₹1,30,56,931.55
- **Paid** — Screen ka figure · ST7301: ₹11,41,826.08
- **Due** — Screen ka figure · ST7301: ₹1,19,15,105.47
- **CTC** — Screen ka figure · ST7301: ₹1,34,27,071.74
- **Count** — Screen ka figure · ST7301: 340
- **Total Amount** — Screen ka figure · ST7301: ₹11,42,226.08
- **Payouts** — Screen ka figure · ST7301: ₹12,13,028.58
- **Reversals** — Screen ka figure · ST7301: −₹70,802.50
- **Table: Every payslip (546)** — Columns: Month, Staff, Designation, Sites, Earnings, Deductions, Gross, Employee deductions, Salary TDS, Salary TDS deposit, Entitlement, Advance recovered, Net payable, Paid, Due, Status, Employer PF, Employer ESI, CTC
- **Table: Salary payments (340)** — Columns: Number, Date, Party, Site, Type, Amount, Checking
- **Filter: Salary month** — YYYY-MM. Khaali = sab mahine.
- **Filter: From** — Khaali = shuru se (website jaisa).
- **Filter: To** — Khaali = aaj.
- **Filter: Site** — Khaali = aapki sab sites.
- **Filter: Search** — Website ka search box (staff ka naam).

## 6. Example
> Test company ST7301 · period All recorded history to 13 Dec 2026 · Site: Sab; Payment status: Sab
> Owner Home → 'Salary Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.salary`).
> Screen par: Payslips = 546 · Staff = 432 · Gross = ₹1,33,28,207.61 · Employee deductions = ₹2,45,772.70 · Salary TDS cut = ₹1,43,150.20 · Salary TDS deposited = ₹26,730.00
> Table 'Every payslip (546)' ki pehli line: Month 2026-05, Staff TEST PR UI 82ef, Designation Helper, Sites S1 Site 100%, Earnings Basic ₹12,000.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Every payslip (546)** (ST7301, pehli 5 of 100 rows)

| Month | Staff | Designation | Sites | Earnings | Deductions |
|---|---|---|---|---|---|
| 2026-05 | TEST PR UI 82ef | Helper | S1 Site 100% | Basic ₹12,000.00 | — |
| 2026-06 | TEST PR UI 82ef | Helper | S1 Site 100% | Basic ₹12,000.00, Bonus / Incentive ₹750.00 | — |
| 2026-07 | TEST CY Daily 2bd59 | Helper | S1 Site 100% | Basic ₹3,150.00, Bonus / Incentive ₹500.00, Mobile ₹300.00 | Penalty / Fine ₹200.00, Canteen ₹100.00 |
| 2026-07 | TEST CY Daily 4afa1 | Helper | S1 Site 100% | Basic ₹3,150.00, Bonus / Incentive ₹500.00, Mobile ₹300.00 | Penalty / Fine ₹200.00, Canteen ₹100.00 |
| 2026-07 | TEST CY Daily 5ff52 | Helper | S1 Site 100% | Basic ₹3,150.00, Bonus / Incentive ₹500.00, Mobile ₹300.00 | Penalty / Fine ₹200.00, Canteen ₹100.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Salary month | `month` | text | — | — | — | — | YYYY-MM. Khaali = sab mahine. |
| From | `date_from` | date | — | — | — | — | Khaali = shuru se (website jaisa). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Site | `site` | one | sites | — | — | — | Khaali = aapki sab sites. |
| Designation | `designation` | text | — | — | — | — |  |
| Payment status | `payment_status` | choice | — | Paid, Partial, Unpaid | — | — |  |
| Search | `search` | text | — | — | — | — | Website ka search box (staff ka naam). |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Company (tiles) → Payslip → Payout

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `finance.salary.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Report check: tiles = website; slips = website; footer = website ka jod; Net payable − Paid = Due; payouts ka jod = website.

### Pipeline
- `GET /api/owner-app/v1/reports/register.salary`
- `GET /api/owner-app/v1/check/register.salary`

## 8. Checklist
- [ ] Home / Aur reports par 'Salary Register' sahi jagah (#18) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'All recorded history to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Salary month' (`month`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Site' (`site`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Designation' (`designation`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Payment status' (`payment_status`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`search`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Payslip' tap se khulta hai.
- [ ] Level 'Payout' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
