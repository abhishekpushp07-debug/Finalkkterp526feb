# Govt Receipts (RA) Register

_App Phase 0 · Gold (reports & books) · Saare Register_

## 1. Kahan hai
Menu → Detailed Reports · `/reports/detailed` · website par: /reports/detailed → Govt Receipts

## 2. Mission
Har Govt receipt (RA bill): gross, katauti, net cheque, aur Govt se wapas lena (TDS / GST / other / retention).

## 3. Intention
Har Govt receipt (RA bill): gross, katauti, net cheque, aur Govt se wapas lena (TDS / GST / other / retention).

## 4. Screenshots
![website laptop](../shots/register.govt-receipts-laptop.jpg)
![website phone](../shots/register.govt-receipts-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.govt-receipts.jpg)

## 5. Definitions
- **Kaise padhein** — Positions = end date tak ka haal; movements = period ki har ghatna (minus = reversal).
- **Cash received (period)** — Screen ka figure · ST7301: ₹2,39,860.00
- **Gross certified (net of reversals)** — Screen ka figure · ST7301: ₹2,51,450.00
- **Revenue recognised** — Screen ka figure · ST7301: ₹2,47,990.00
- **Deductions expensed** — Screen ka figure · ST7301: ₹8,130.00
- **Recoverable now (= Retention due)** — Screen ka figure · ST7301: ₹0.00
- **Govt recoverable incl. opening b/f** — Screen ka figure · ST7301: ₹100.00
- **TDS to recover** — Screen ka figure · ST7301: ₹100.00
- **GST to recover** — Screen ka figure · ST7301: ₹0.00
- **Other to recover** — Screen ka figure · ST7301: ₹0.00
- **Retention due** — Screen ka figure · ST7301: ₹0.00
- **Retention deferred** — Screen ka figure · ST7301: ₹4,010.00
- **Receipts** — Screen ka figure · ST7301: 48
- **Table: Receipt positions as of the end date (48)** — Columns: Receipt no., RA bill, Date, Site, Gross, Deductions, Net cheque, Cash in period, TDS to recover, GST to recover, Other to recover, Retention due, Retention deferred, Retention date, Position, Checking
- **Table: Receipts, settlements & reversals in the period (minus rows = reversals) (99)** — Columns: Date, Receipt no., Site, Event, Part, Reference, Gross, Cash, Revenue, Expensed, Entry
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = is financial year ki 1 April (website ka 'This FY').
- **Filter: To** — Khaali = aaj.
- **Filter: Checking** — Khaali = sab (website ka 'all').
- **Filter: Search** — Website ka apna search box (number, party, remarks).

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Sites: Sab; Checking: Sab
> Owner Home → 'Govt Receipts (RA) Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.govt-receipts`).
> Screen par: Cash received (period) = ₹2,39,860.00 · Gross certified (net of reversals) = ₹2,51,450.00 · Revenue recognised = ₹2,47,990.00 · Deductions expensed = ₹8,130.00 · Recoverable now (= Retention due) = ₹0.00 · Govt recoverable incl. opening b/f = ₹100.00
> Table 'Receipt positions as of the end date (48)' ki pehli line: Receipt no. REC00040/2026-27, RA bill —, Date 2026-12-09, Site OFFICE, Gross ₹1,00,000.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Receipt positions as of the end date (48)** (ST7301, pehli 5 of 48 rows)

| Receipt no. | RA bill | Date | Site | Gross | Deductions |
|---|---|---|---|---|---|
| REC00040/2026-27 | — | 2026-12-09 | OFFICE | ₹1,00,000.00 | ₹8,000.00 |
| REC00044/2026-27 | — | 2026-12-09 | OFFICE | ₹50,000.00 | ₹4,200.00 |
| REC00046/2026-27 | — | 2026-12-09 | OFFICE | ₹20,000.00 | ₹1,900.00 |
| REC00048/2026-27 | — | 2026-12-09 | OFFICE | ₹20,000.00 | ₹1,900.00 |
| REC00050/2026-27 | — | 2026-12-09 | OFFICE | ₹20,000.00 | ₹1,900.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = aapki sab sites (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali = is financial year ki 1 April (website ka 'This FY'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Checking | `checked` | choice | — | Checked, Unchecked | — | — | Khaali = sab (website ka 'all'). |
| Search | `keyword` | text | — | — | — | — | Website ka apna search box (number, party, remarks). |
| Amount from | `amount_min` | number | — | — | — | — |  |
| Amount up to | `amount_max` | number | — | — | — | — |  |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Company (tiles) → Receipt position → Period movement

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.detailed_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Khaali period me tiles 0 aur tables khaali. Report check: har tile = website; har table ki lines = website; footer = lines ka jod (paisa-paisa).

### Pipeline
- `GET /api/owner-app/v1/reports/register.govt-receipts`
- `GET /api/owner-app/v1/check/register.govt-receipts`

## 8. Checklist
- [ ] Home / Aur reports par 'Govt Receipts (RA) Register' sahi jagah (#13) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Checking' (`checked`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`keyword`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount from' (`amount_min`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount up to' (`amount_max`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Receipt position' tap se khulta hai.
- [ ] Level 'Period movement' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
