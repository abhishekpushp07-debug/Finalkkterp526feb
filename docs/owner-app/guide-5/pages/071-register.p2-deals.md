# P2 Deals Register

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Detailed Reports · `/reports/detailed` · website par: /reports/detailed → P2 Deals

## 2. Mission
Website ki Detailed Reports → P2 Deals: wahi entries, wahi jod.

## 3. Intention
Website ki Detailed Reports → P2 Deals: wahi entries, wahi jod.

## 4. Screenshots
![website laptop](../shots/register.p2-deals-laptop.jpg)
![website phone](../shots/register.p2-deals-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.p2-deals.jpg)

## 5. Definitions
- **Kaise padhein** — Card wale tab: har entry ek line (nayi upar). Report-screen wale tab (Loans, FD / BG, Other Expenses): website ke tiles aur tables.
- **Count** — Screen ka figure · ST7301: 80
- **Total Amount** — Screen ka figure · ST7301: ₹5,09,150.00
- **Commission** — Screen ka figure · ST7301: ₹7,290.00
- **Pending** — Screen ka figure · ST7301: ₹1,90,190.00
- **Table: P2 Deals Register (80)** — Columns: Number, Date, Party, Site, Type, Amount, Checking
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = is financial year ki 1 April (website ka 'This FY').
- **Filter: To** — Khaali = aaj.
- **Filter: Checking** — Khaali = sab (website ka 'all').
- **Filter: Show** — Khaali = Deals.
- **Filter: Individuals** — Khaali = sab.
- **Filter: Status** — Khaali = sab.
- **Filter: Search** — Website ka apna search box (number, party, remarks).

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026
> Owner Home → 'P2 Deals Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.p2-deals`).
> Screen par: Count = 80 · Total Amount = ₹5,09,150.00 · Commission = ₹7,290.00 · Pending = ₹1,90,190.00
> Table 'P2 Deals Register (80)' ki pehli line: Number P200046/2026-27, Date 2026-12-05, Party TEST P9 P2 Supplier, Site OFFICE, Type —
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**P2 Deals Register (80)** (ST7301, pehli 5 of 80 rows)

| Number | Date | Party | Site | Type | Amount |
|---|---|---|---|---|---|
| P200046/2026-27 | 2026-12-05 | TEST P9 P2 Supplier | OFFICE | — | ₹1,000.00 |
| P200065/2026-27 | 2026-12-05 | TEST P9 P2 Supplier | OFFICE | — | ₹2,000.00 |
| P200056/2026-27 | 2026-12-05 | TEST P9 P2 Supplier | OFFICE | — | ₹2,000.00 |
| P200050/2026-27 | 2026-12-05 | TEST P9 P2 Supplier | OFFICE | — | ₹1,000.00 |
| P200062/2026-27 | 2026-12-05 | TEST P9 P2 Supplier | OFFICE | — | ₹3,000.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = aapki sab sites (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali = is financial year ki 1 April (website ka 'This FY'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Checking | `checked` | choice | — | Checked, Unchecked | — | — | Khaali = sab (website ka 'all'). |
| Show | `view` | choice | — | Deals, Receipts (Money In), Expenses (Money Out) | — | — | Khaali = Deals. |
| Individuals | `parties` | multi | parties | — | — | — | Khaali = sab. |
| Status | `statuses` | multi | — | Open, Closed, Cancelled | — | — | Khaali = sab. |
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
- `GET /api/owner-app/v1/reports/register.p2-deals`
- `GET /api/owner-app/v1/check/register.p2-deals`

## 8. Checklist
- [ ] Home / Aur reports par 'P2 Deals Register' sahi jagah (#71) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Checking' (`checked`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Show' (`view`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Individuals' (`parties`) website jaisa: same choices, same default, same result.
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
