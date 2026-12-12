# Salary Reports (10)

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Reports · `/salary/reports` · website par: /salary/reports → Salary Register

## 2. Mission
Website ki 'Salary Reports (10)' screen ki har report phone par, wahi figures ke saath.

## 3. Intention
Website ki Salary Register phone par: wahi tiles, wahi tables, wahi jod.

## 4. Screenshots
![website laptop](../shots/family-salary-laptop.jpg)
![website phone](../shots/family-salary-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/family-salary.jpg)

## 5. Definitions
- **Ek screen, kai reports** — App ek hi report screen banata hai; upar report chuno (id `salary.*`), phir wahi tiles / tables / footers draw karo jo pipeline bhejta hai. Har report ke apne filters neeche table me.
- **Kaise padhein** — Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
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
- **Table: Salary Slips (546)** — Columns: Month, Staff, Designation, Sites, Earnings, Deductions, Gross, Employee deductions, Salary TDS, Salary TDS deposit, Entitlement, Advance recovered, Net payable, Paid, Due, Status, Employer PF, Employer ESI, CTC
- **Filter: Earning month** — YYYY-MM (website ka month box).
- **Filter: Site** — Khaali = All Sites.
- **Filter: Staff** — Website ki staff list (`/api/salary-v2/dropdown/staff`).
- **Filter: Search** — Website ka search dabba (server par).

## 6. Example
> Test company ST7301 · period All recorded history → 2026-12-13
> 10 reports · Report check OK 10
> Owner Home → 'Salary Reports (10)' kholta hai (pipeline `GET /api/owner-app/v1/reports/salary.salary-register`).
> Screen par: Payslips = 546 · Staff = 432 · Gross = ₹1,33,28,207.61 · Employee deductions = ₹2,45,772.70 · Salary TDS cut = ₹1,43,150.20 · Salary TDS deposited = ₹26,730.00
> Table 'Salary Slips (546)' ki pehli line: Month 2026-05, Staff TEST PR UI 82ef, Designation Helper, Sites S1 Site 100%, Earnings Basic 12,000.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Salary Slips (546)** (ST7301, pehli 5 of 100 rows)

| Month | Staff | Designation | Sites | Earnings | Deductions |
|---|---|---|---|---|---|
| 2026-05 | TEST PR UI 82ef | Helper | S1 Site 100% | Basic 12,000.00 | — |
| 2026-06 | TEST PR UI 82ef | Helper | S1 Site 100% | Basic 12,000.00 · Bonus / Incentive 750.00 | — |
| 2026-07 | TEST CY Daily 2bd59 | Helper | S1 Site 100% | Basic 3,150.00 · Bonus / Incentive 500.00 · Mobile 300.00 | Penalty / Fine 200.00 · Canteen 100.00 |
| 2026-07 | TEST CY Daily 4afa1 | Helper | S1 Site 100% | Basic 3,150.00 · Bonus / Incentive 500.00 · Mobile 300.00 | Penalty / Fine 200.00 · Canteen 100.00 |
| 2026-07 | TEST CY Daily 5ff52 | Helper | S1 Site 100% | Basic 3,150.00 · Bonus / Incentive 500.00 · Mobile 300.00 | Penalty / Fine 200.00 · Canteen 100.00 |

**Is family ki 10 reports** (ST7301, pehli 10 of 10 rows)

| App report id | Report | Section | Apne filters | ST7301 |
|---|---|---|---|---|
| salary.salary-register | Salary Register | — | month, date_from, date_to, site, staff, designation, payment_status, search | OK |
| salary.site-cost-summary | Site-wise Salary Cost | — | month, date_from, date_to, site, staff | OK |
| salary.staff-ledger-summary | Staff Salary Ledger | — | month, date_from, date_to, site, staff, designation | OK |
| salary.payment-status | Payment Status | — | month, date_to, site, staff, payment_status | OK |
| salary.components-breakdown | Components Breakdown | — | month, date_from, date_to, site, staff, designation | OK |
| salary.designation-summary | Designation Summary | — | month, date_from, date_to, site, staff | OK |
| salary.total-report | Total Report | — | sites, staff, date_from, date_to | OK |
| salary.ctc-site-wise | Site-wise CTC | — | month, date_from, date_to, site, staff, designation | OK |
| salary.ctc-month-wise | Month-wise CTC | — | month, date_from, date_to, site, staff, designation | OK |
| salary.ctc-period-wise | Period-wise CTC | — | month, date_from, date_to, site, staff, designation | OK |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Earning month | `month` | text | — | — | — | — | YYYY-MM (website ka month box). |
| Earned from | `date_from` | date | — | — | — | — |  |
| Up to (cash too) | `date_to` | date | — | — | — | — |  |
| Site | `site` | one | sites | — | — | — | Khaali = All Sites. |
| Staff | `staff` | multi | — | — | — | — | Website ki staff list (`/api/salary-v2/dropdown/staff`). |
| Designation | `designation` | text | — | — | — | — |  |
| Payment Status | `payment_status` | choice | — | Paid, Partial, Unpaid | — | — |  |
| Search | `search` | text | — | — | — | — | Website ka search dabba (server par). |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Report → Tables (100 rows per page)

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `finance.salary.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori).

### Pipeline
- `GET /api/owner-app/v1/reports/salary.<report>`
- `GET /api/owner-app/v1/check/salary.<report>`

## 8. Checklist
- [ ] Home / Aur reports par 'Salary Reports (10)' sahi jagah (#81) aur sahi naam se.
- [ ] Report chunne ki list me 10 reports, website ke kram me; har ek website jaise figures ke saath khulti hai.
- [ ] Default filters se khulta hai; period line 'All recorded history → 2026-12-13' dikhti hai.
- [ ] Filter 'Earning month' (`month`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Earned from' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Up to (cash too)' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Site' (`site`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Staff' (`staff`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Designation' (`designation`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Payment Status' (`payment_status`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`search`) website jaisa: same choices, same default, same result.
- [ ] Level 'Report' tap se khulta hai.
- [ ] Level 'Tables (100 rows per page)' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
