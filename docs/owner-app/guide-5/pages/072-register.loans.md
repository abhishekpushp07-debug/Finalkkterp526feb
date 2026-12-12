# Loans Register

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Detailed Reports · `/reports/detailed` · website par: /reports/detailed → Loans

## 2. Mission
Website ki Detailed Reports → Loans: wahi entries, wahi jod.

## 3. Intention
Website ki Detailed Reports → Loans: wahi entries, wahi jod.

## 4. Screenshots
![website laptop](../shots/register.loans-laptop.jpg)
![website phone](../shots/register.loans-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.loans.jpg)

## 5. Definitions
- **Kaise padhein** — Card wale tab: har entry ek line (nayi upar). Report-screen wale tab (Loans, FD / BG, Other Expenses): website ke tiles aur tables.
- **Principal outstanding** — Screen ka figure · ST7301: ₹9,200.00
- **Drawn in period** — Screen ka figure · ST7301: ₹1,990.00
- **Principal repaid** — Screen ka figure · ST7301: ₹1,390.00
- **Interest bana (sirf jaankari)** — Screen ka figure · ST7301: ₹0.00
- **Interest paid (byaaj diya = kharcha)** — Screen ka figure · ST7301: ₹928.00
- **Cash paid to lenders** — Screen ka figure · ST7301: ₹2,318.00
- **Interest unpaid** — Screen ka figure · ST7301: ₹1,000.00
- **Interest due now** — Screen ka figure · ST7301: ₹1,000.00
- **Accrued, not yet due** — Screen ka figure · ST7301: ₹0.00
- **Prepaid interest** — Screen ka figure · ST7301: ₹918.00
- **Opening principal** — Screen ka figure · ST7301: ₹0.00
- **Opening principal added** — Screen ka figure · ST7301: ₹8,600.00
- **Table: Loans as of the end date (30)** — Columns: Loan no., Loan, Lender, Site, Start, Approved, Opening principal, Drawn, Principal repaid, Principal outstanding, Interest earned, Interest paid, Interest unpaid, Interest due, Prepaid, Status
- **Table: Repayments in the period (minus rows = reversals / refunds) (102)** — Columns: Date, Loan no., Lender, Type, Principal, Interest, Cash, Entry
- **Table: Drawdowns in the period (minus rows = reversals) (20)** — Columns: Date, Loan no., Lender, Site, Amount, Entry
- **Table: Interest schedule (earned per period) (31)** — Columns: Loan no., From, To, Interest for period, Earned so far, Covered by cash, Unpaid, Status
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = is financial year ki 1 April (website ka 'This FY').
- **Filter: To** — Khaali = aaj.
- **Filter: Checking** — Khaali = sab (website ka 'all').
- **Filter: Show** — Khaali = Loan Master.
- **Filter: Status** — Khaali = sab.
- **Filter: Search** — Website ka apna search box (number, party, remarks).

## 6. Example
> Test company ST7301 · period 2026-04-01 → 2026-12-13
> Owner Home → 'Loans Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.loans`).
> Screen par: Principal outstanding = ₹9,200.00 · Drawn in period = ₹1,990.00 · Principal repaid = ₹1,390.00 · Interest bana (sirf jaankari) = ₹0.00 · Interest paid (byaaj diya = kharcha) = ₹928.00 · Cash paid to lenders = ₹2,318.00
> Table 'Loans as of the end date (30)' ki pehli line: Loan no. LOAN00030/2026-27, Loan TEST T39614C4F Loan, Lender TEST T39614C4F Lender, Site S1 Site, Start 2026-12-08
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Loans as of the end date (30)** (ST7301, pehli 5 of 30 rows)

| Loan no. | Loan | Lender | Site | Start | Approved |
|---|---|---|---|---|---|
| LOAN00030/2026-27 | TEST T39614C4F Loan | TEST T39614C4F Lender | S1 Site | 2026-12-08 | ₹1,000.00 |
| LOAN00029/2026-27 | TEST T3968A69C Rate Loan | TEST T3968A69C RateLender | S1 Site | 2026-12-08 | ₹1,000.00 |
| LOAN00028/2026-27 | TEST T396FD6B5 Rate Loan | TEST T396FD6B5 RateLender | S1 Site | 2026-12-08 | ₹1,000.00 |
| LOAN00027/2026-27 | TEST T396AA7B1 Rate Loan | TEST T396AA7B1 RateLender | S1 Site | 2026-12-08 | ₹1,000.00 |
| LOAN00026/2026-27 | TEST T39646900 Rate Loan | TEST T39646900 RateLender | S1 Site | 2026-12-08 | ₹1,000.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = aapki sab sites (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali = is financial year ki 1 April (website ka 'This FY'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Checking | `checked` | choice | — | Checked, Unchecked | — | — | Khaali = sab (website ka 'all'). |
| Show | `view` | choice | — | Loan Master, Disbursements, Repayments, Interest Schedule | — | — | Khaali = Loan Master. |
| Status | `statuses` | multi | — | Active, Closed | — | — | Khaali = sab. |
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
- `GET /api/owner-app/v1/reports/register.loans`
- `GET /api/owner-app/v1/check/register.loans`

## 8. Checklist
- [ ] Home / Aur reports par 'Loans Register' sahi jagah (#72) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '2026-04-01 → 2026-12-13' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Checking' (`checked`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Show' (`view`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Status' (`statuses`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`keyword`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount from' (`amount_min`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount up to' (`amount_max`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
