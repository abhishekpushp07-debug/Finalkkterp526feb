# Supplier Challan Register

_App Phase 0 · Gold (reports & books) · Saare Register_

## 1. Kahan hai
Menu → Detailed Reports · `/reports/detailed` · website par: /reports/detailed → Challans

## 2. Mission
Supplier ka har challan: kitne ka bill bana, kitna bill banna baaki.

## 3. Intention
Supplier ka har challan: kitne ka bill bana, kitna bill banna baaki.

## 4. Screenshots
![website laptop](../shots/register.challans-laptop.jpg)
![website phone](../shots/register.challans-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.challans.jpg)

## 5. Definitions
- **Kaise padhein** — Total Amount = Challan value. Internal transfer challan list me hai, total me nahi.
- **Count** — Screen ka figure · ST7301: 368
- **Total Amount** — Screen ka figure · ST7301: ₹77,82,563.02
- **Unchecked** — Screen ka figure · ST7301: 262
- **Challan value** — Screen ka figure · ST7301: ₹77,82,563.02
- **Billed** — Screen ka figure · ST7301: ₹77,51,882.07
- **To bill** — Screen ka figure · ST7301: ₹30,680.95
- **Challans** — Screen ka figure · ST7301: 301
- **Fully billed** — Screen ka figure · ST7301: 171
- **Part billed** — Screen ka figure · ST7301: 0
- **Unbilled** — Screen ka figure · ST7301: 130
- **Internal transfer challans (total me nahi)** — Screen ka figure · ST7301: 67
- **Table: Supplier Challan Register (368)** — Columns: Number, Date, Party, Site, Type, Amount, Checking
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = is financial year ki 1 April (website ka 'This FY').
- **Filter: To** — Khaali = aaj.
- **Filter: Checking** — Khaali = sab (website ka 'all').
- **Filter: Individuals** — Khaali = sab.
- **Filter: Challan status** — Khaali = sab.
- **Filter: Search** — Website ka apna search box (number, party, remarks).

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Sites: Sab; Checking: Sab; Individuals: Sab; Challan status: Sab
> Owner Home → 'Supplier Challan Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.challans`).
> Screen par: Count = 368 · Total Amount = ₹77,82,563.02 · Unchecked = 262 · Challan value = ₹77,82,563.02 · Billed = ₹77,51,882.07 · To bill = ₹30,680.95
> Table 'Supplier Challan Register (368)' ki pehli line: Number CH00377/2026-27, Date 2026-12-08, Party Internal transfer, Site S1 Site 230741, Type —
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Supplier Challan Register (368)** (ST7301, pehli 5 of 100 rows)

| Number | Date | Party | Site | Type | Amount |
|---|---|---|---|---|---|
| CH00377/2026-27 | 2026-12-08 | Internal transfer | S1 Site 230741 | — | ₹200.00 |
| CH00353/2026-27 | 2026-12-08 | TEST P2 Challan Supplier | TEST P14 Archive Site | — | ₹100.00 |
| CH00370/2026-27 | 2026-12-08 | Internal transfer | S1 Site 230741 | — | ₹106.71 |
| CH00359/2026-27 | 2026-12-08 | Internal transfer | S1 Site 230741 | — | ₹859.34 |
| CH00338/2026-27 | 2026-12-08 | TEST P2 Challan Supplier | TEST P14 Archive Site | — | ₹100.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = aapki sab sites (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali = is financial year ki 1 April (website ka 'This FY'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Checking | `checked` | choice | — | Checked, Unchecked | — | — | Khaali = sab (website ka 'all'). |
| Individuals | `parties` | multi | parties | — | — | — | Khaali = sab. |
| Challan status | `challan_status` | multi | — | Pending, Approved, Converted | — | — | Khaali = sab. |
| Search | `keyword` | text | — | — | — | — | Website ka apna search box (number, party, remarks). |
| Amount from | `amount_min` | number | — | — | — | — |  |
| Amount up to | `amount_max` | number | — | — | — | — |  |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Company (tiles) → Challan

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.detailed_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na ho to 'Is period aur filter me koi entry nahi.' Report check: Count aur Total Amount = website; har entry ka jod = Total Amount; Register ke tiles = website.

### Pipeline
- `GET /api/owner-app/v1/reports/register.challans`
- `GET /api/owner-app/v1/check/register.challans`

## 8. Checklist
- [ ] Home / Aur reports par 'Supplier Challan Register' sahi jagah (#16) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Checking' (`checked`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Individuals' (`parties`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Challan status' (`challan_status`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`keyword`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount from' (`amount_min`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount up to' (`amount_max`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Challan' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
