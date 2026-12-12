# Loan Aggregate Report

_App Phase 0 · Gold (reports & books) · Company Report aur Current Insights_

## 1. Kahan hai
Menu → Dashboard · `/dashboard` · website par: Company Insights → 'Loan Aggregate Report' / 'Active Loans' card

## 2. Mission
Har chalu loan ki aaj ki sthiti: principal, outstanding, interest bana / dena baaki / diya, agli due date.

## 3. Intention
Dekhna ki kul kitna loan baaki hai aur kis loan ka interest dena hai.

## 4. Screenshots
![website laptop](../shots/company-insights.loans-laptop.jpg)
![website phone](../shots/company-insights.loans-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/company-insights.loans.jpg)

## 5. Definitions
- **Kaise padhein** — Yeh aaj ki sthiti hai, period ki nahi. Upar ke 3 tile popup ke apne jod hain. List wahi hai jo tap kiye gaye card ke saath aati hai.
- **Total Loans** — Screen ka figure · ST7301: 30
- **Outstanding** — Screen ka figure · ST7301: ₹33,600.00
- **Interest Due** — Screen ka figure · ST7301: ₹0.00
- **Table: 30 loans** — Columns: Loan No., Loan, Lender, Lender type, Start Date, Interest Rate, Frequency, Principal, Disbursed, Outstanding, Interest Accrued, Interest Due, Interest Paid, Next Due Date, Status, , Interest paid vs accrued

## 6. Example
> Test company ST7301 · period Position as on today
> Owner Home → 'Loan Aggregate Report' kholta hai (pipeline `GET /api/owner-app/v1/reports/company-insights.loans`).
> Screen par: Total Loans = 30 · Outstanding = ₹33,600.00 · Interest Due = ₹0.00
> Table '30 loans' ki pehli line: Loan No. LOAN00030/2026-27, Loan TEST T39614C4F Loan, Lender TEST T39614C4F Lender, Lender type PARTY, Start Date 2026-12-08
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**30 loans** (ST7301, pehli 5 of 30 rows)

| Loan No. | Loan | Lender | Lender type | Start Date | Interest Rate |
|---|---|---|---|---|---|
| LOAN00030/2026-27 | TEST T39614C4F Loan | TEST T39614C4F Lender | PARTY | 2026-12-08 | 0.0% p.a. |
| LOAN00029/2026-27 | TEST T3968A69C Rate Loan | TEST T3968A69C RateLender | PARTY | 2026-12-08 | 12.0% p.a. |
| LOAN00028/2026-27 | TEST T396FD6B5 Rate Loan | TEST T396FD6B5 RateLender | PARTY | 2026-12-08 | 12.0% p.a. |
| LOAN00027/2026-27 | TEST T396AA7B1 Rate Loan | TEST T396AA7B1 RateLender | PARTY | 2026-12-08 | 12.0% p.a. |
| LOAN00026/2026-27 | TEST T39646900 Rate Loan | TEST T39646900 RateLender | PARTY | 2026-12-08 | 12.0% p.a. |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Search loan or lender | `q` | text | — | — | — | — |  |

Drill-only (app khud bhejta hai): `no`, `date_from`, `date_to`, `offset`, `limit`

### Levels
Company (totals) → Loan

Report check: **Test company me data nahi (nothing_to_compare)**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.simple_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number.

### Pipeline
- `GET /api/owner-app/v1/reports/company-insights.loans`
- `GET /api/owner-app/v1/check/company-insights.loans`

## 8. Checklist
- [ ] Home / Aur reports par 'Loan Aggregate Report' sahi jagah (#9) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'Position as on today' dikhti hai.
- [ ] Filter 'Search loan or lender' (`q`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (totals)' tap se khulta hai.
- [ ] Level 'Loan' tap se khulta hai.
- [ ] Report check: Test company me data nahi (nothing_to_compare).
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
