# Site Transfer Register

_App Phase 0 · Gold (reports & books) · Saare Register_

## 1. Kahan hai
Menu → Detailed Reports · `/reports/detailed` · website par: /reports/detailed → Site Transfers

## 2. Mission
Ek site se doosri site gaya maal: bheja, mila, wapas aaya, abhi raaste me.

## 3. Intention
Ek site se doosri site gaya maal: bheja, mila, wapas aaya, abhi raaste me.

## 4. Screenshots
![website laptop](../shots/register.site-transfers-laptop.jpg)
![website phone](../shots/register.site-transfers-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.site-transfers.jpg)

## 5. Definitions
- **Kaise padhein** — Company profit par asar 0: maal company ke andar hi ghooma (website jaisa).
- **Transfers** — Screen ka figure · ST7301: 60
- **Dispatched (period)** — Screen ka figure · ST7301: ₹24,236.34
- **Received (period)** — Screen ka figure · ST7301: ₹17,581.46
- **Returned (period)** — Screen ka figure · ST7301: ₹6,654.88
- **In transit** — Screen ka figure · ST7301: ₹0.00
- **Known dispatched value** — Screen ka figure · ST7301: ₹24,236.34
- **Known in transit** — Screen ka figure · ST7301: ₹0.00
- **Company profit impact** — Screen ka figure · ST7301: ₹0.00
- **Needs review** — Screen ka figure · ST7301: 0
- **Table: Every transfer (60)** — Columns: Transfer no., Date, From, To, Status, Dispatched, Received, Returned, In transit, Days in transit
- **Table: Items in the transfers (60)** — Columns: Item, Unit, Dispatched qty, Received qty, Returned qty, In transit qty, Dispatched value
- **Filter: Any site (from ya to)** — Khaali = sab.
- **Filter: From sites** — Khaali = sab.
- **Filter: To sites** — Khaali = sab.
- **Filter: Status** — Khaali = sab.
- **Filter: From** — Khaali = is financial year ki 1 April (website ka 'This FY').
- **Filter: To** — Khaali = aaj.
- **Filter: Search** — Website ka apna search box (number, party, remarks).

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Any site (from ya to): Sab; From sites: Sab; To sites: Sab; Status: Sab
> Owner Home → 'Site Transfer Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.site-transfers`).
> Screen par: Transfers = 60 · Dispatched (period) = ₹24,236.34 · Received (period) = ₹17,581.46 · Returned (period) = ₹6,654.88 · In transit = ₹0.00 · Known dispatched value = ₹24,236.34
> Table 'Every transfer (60)' ki pehli line: Transfer no. ST00067/2026-27, Date 2026-12-12, From S1 Site, To S1 Site 230741, Status requested
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Every transfer (60)** (ST7301, pehli 5 of 60 rows)

| Transfer no. | Date | From | To | Status | Dispatched |
|---|---|---|---|---|---|
| ST00067/2026-27 | 2026-12-12 | S1 Site | S1 Site 230741 | requested | ₹0.00 |
| ST00066/2026-27 | 2026-12-12 | S1 Site | S1 Site 230741 | requested | ₹0.00 |
| ST00065/2026-27 | 2026-12-12 | S1 Site | S1 Site 230741 | requested | ₹0.00 |
| ST00064/2026-27 | 2026-12-08 | S1 Site | S1 Site 230741 | received | ₹400.00 |
| ST00063/2026-27 | 2026-12-08 | S1 Site | S1 Site 230741 | received | ₹200.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Any site (from ya to) | `sites` | multi | sites | — | — | — | Khaali = sab. |
| From sites | `from_sites` | multi | sites | — | — | — | Khaali = sab. |
| To sites | `to_sites` | multi | sites | — | — | — | Khaali = sab. |
| Status | `statuses` | multi | — | Requested / Approved, In Transit, Received, Cancelled | — | — | Khaali = sab. |
| From | `date_from` | date | — | — | — | — | Khaali = is financial year ki 1 April (website ka 'This FY'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Search | `keyword` | text | — | — | — | — | Website ka apna search box (number, party, remarks). |
| Amount from | `amount_min` | number | — | — | — | — |  |
| Amount up to | `amount_max` | number | — | — | — | — |  |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Company (tiles) → Transfer → Item

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.detailed_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Khaali period me tiles 0 aur tables khaali. Report check: har tile = website; har table ki lines = website; footer = lines ka jod (paisa-paisa).

### Pipeline
- `GET /api/owner-app/v1/reports/register.site-transfers`
- `GET /api/owner-app/v1/check/register.site-transfers`

## 8. Checklist
- [ ] Home / Aur reports par 'Site Transfer Register' sahi jagah (#17) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Any site (from ya to)' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From sites' (`from_sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To sites' (`to_sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Status' (`statuses`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`keyword`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount from' (`amount_min`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount up to' (`amount_max`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Transfer' tap se khulta hai.
- [ ] Level 'Item' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
