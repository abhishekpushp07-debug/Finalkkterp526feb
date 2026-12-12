# Bills Register

_App Phase 0 · Gold (reports & books) · Saare Register_

## 1. Kahan hai
Menu → Detailed Reports · `/reports/detailed` · website par: /reports/detailed → Bills

## 2. Mission
Har bill: party, site, type, rakam, checking. Upar Detailed Reports ke figures aur Bill Register ke tiles.

## 3. Intention
Har bill: party, site, type, rakam, checking. Upar Detailed Reports ke figures aur Bill Register ke tiles.

## 4. Screenshots
![website laptop](../shots/register.bills-laptop.jpg)
![website phone](../shots/register.bills-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.bills.jpg)

## 5. Definitions
- **Kaise padhein** — Total Amount = Invoice value. Site Transfer Bill list me grey hai, total me nahi (website jaisa). Kram: nayi tareekh upar.
- **Count** — Screen ka figure · ST7301: 563
- **Total Amount** — Screen ka figure · ST7301: ₹1,10,85,122.73
- **Unchecked** — Screen ka figure · ST7301: 542
- **Invoice value** — Screen ka figure · ST7301: ₹1,10,85,122.73
- **Paid** — Screen ka figure · ST7301: ₹0.00
- **Outstanding** — Screen ka figure · ST7301: ₹1,10,82,521.73
- **Payable now** — Screen ka figure · ST7301: ₹1,10,76,082.87
- **Retention held** — Screen ka figure · ST7301: ₹6,438.86
- **Individual TDS** — Screen ka figure · ST7301: ₹2,601.00
- **GST** — Screen ka figure · ST7301: ₹3,88,339.02
- **Bills** — Screen ka figure · ST7301: 563
- **Unpaid** — Screen ka figure · ST7301: 563
- **Part paid** — Screen ka figure · ST7301: 0
- **From challans** — Screen ka figure · ST7301: 191
- **Table: Bills Register (563)** — Columns: Number, Date, Party, Site, Type, Amount, Checking
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = is financial year ki 1 April (website ka 'This FY').
- **Filter: To** — Khaali = aaj.
- **Filter: Checking** — Khaali = sab (website ka 'all').
- **Filter: Bill types** — Khaali = sab.
- **Filter: Individuals** — Khaali = sab.
- **Filter: Search** — Website ka apna search box (number, party, remarks).

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Sites: Sab; Checking: Sab; Bill types: Sab; Individuals: Sab
> Owner Home → 'Bills Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.bills`).
> Screen par: Count = 563 · Total Amount = ₹1,10,85,122.73 · Unchecked = 542 · Invoice value = ₹1,10,85,122.73 · Paid = ₹0.00 · Outstanding = ₹1,10,82,521.73
> Table 'Bills Register (563)' ki pehli line: Number BILL00581/2026-27, Date 2026-12-12, Party TEST Architect p2595290, Site S1 Site 230741, Type —
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Bills Register (563)** (ST7301, pehli 5 of 100 rows)

| Number | Date | Party | Site | Type | Amount |
|---|---|---|---|---|---|
| BILL00581/2026-27 | 2026-12-12 | TEST Architect p2595290 | S1 Site 230741 | — | ₹1,180.00 |
| BILL00579/2026-27 | 2026-12-12 | TEST Architect p2595290 | S1 Site 230741 | — | ₹1,180.00 |
| BILL00580/2026-27 | 2026-12-12 | TEST Architect p2595290 | S1 Site 230741 | — | ₹1,180.00 |
| BILL00502/2026-27 | 2026-12-08 | TEST Architect p2595290 | S1 Site | — | ₹14,160.00 |
| BILL00400/2026-27 | 2026-12-08 | Thekedar rb91262 | Lock Test Site | — | ₹600.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = aapki sab sites (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali = is financial year ki 1 April (website ka 'This FY'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Checking | `checked` | choice | — | Checked, Unchecked | — | — | Khaali = sab (website ka 'all'). |
| Bill types | `bill_types` | multi | — | Supplier Bill, Subcontractor Bill, Labour Bill, Staff Claim, Office Expense, Site Transfer Bill | — | — | Khaali = sab. |
| Individuals | `parties` | multi | parties | — | — | — | Khaali = sab. |
| Search | `keyword` | text | — | — | — | — | Website ka apna search box (number, party, remarks). |
| Amount from | `amount_min` | number | — | — | — | — |  |
| Amount up to | `amount_max` | number | — | — | — | — |  |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Company (tiles) → Bill

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.detailed_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na ho to 'Is period aur filter me koi entry nahi.' Report check: Count aur Total Amount = website; har entry ka jod = Total Amount; Register ke tiles = website.

### Pipeline
- `GET /api/owner-app/v1/reports/register.bills`
- `GET /api/owner-app/v1/check/register.bills`

## 8. Checklist
- [ ] Home / Aur reports par 'Bills Register' sahi jagah (#11) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Checking' (`checked`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Bill types' (`bill_types`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Individuals' (`parties`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`keyword`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount from' (`amount_min`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount up to' (`amount_max`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Bill' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
