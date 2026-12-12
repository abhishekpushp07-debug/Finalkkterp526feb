# Inventory Reports (10)

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Inventory Reports · `/reports/inventory` · website par: /reports/inventory → Stock Valuation

## 2. Mission
Website ki 'Inventory Reports (10)' screen ki har report phone par, wahi figures ke saath.

## 3. Intention
Website ki Stock Valuation phone par: wahi tiles, wahi tables, wahi jod.

## 4. Screenshots
![website laptop](../shots/family-inventory-laptop.jpg)
![website phone](../shots/family-inventory-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/family-inventory.jpg)

## 5. Definitions
- **Ek screen, kai reports** — App ek hi report screen banata hai; upar report chuno (id `inventory.*`), phir wahi tiles / tables / footers draw karo jo pipeline bhejta hai. Har report ke apne filters neeche table me.
- **Kaise padhein** — Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
- **total positions** — Screen ka figure · ST7301: 128
- **known value** — Screen ka figure · ST7301: ₹78,19,965.03
- **total value** — Screen ka figure · ST7301: ₹78,19,965.03
- **missing history count** — Screen ka figure · ST7301: 0
- **Table: Breakdown (128)** — Columns: item, site, unit, quantity, value, known value, avg rate, reorder level, min stock, last movement, source count
- **Table: Sources (568)** — Columns: item, site, txn no, date, txn type, source type, unit, quantity, value, direction, is opening, remarks, checked status
- **Table: Reconciliation (257)** — Columns: label, unit, opening, opening introduced, increases, decreases, closing, calculated closing, difference, status
- **Filter: Sites** — Khaali = har site.
- **Filter: From** — Khaali = website ka apna shuru.
- **Filter: To** — Khaali = aaj.
- **Filter: Item / Keyword** — Website ka 'Search item...' dabba.

## 6. Example
> Test company ST7301 · period All recorded history → 2026-12-13
> 10 reports · Report check OK 10
> Owner Home → 'Inventory Reports (10)' kholta hai (pipeline `GET /api/owner-app/v1/reports/inventory.valuation`).
> Screen par: total positions = 128 · known value = ₹78,19,965.03 · total value = ₹78,19,965.03 · missing history count = 0
> Table 'Breakdown (128)' ki pehli line: item TEST P10 Cement, site TEST P14 Archive Site, unit bag, quantity 239 bag, value ₹5,900.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Breakdown (128)** (ST7301, pehli 5 of 100 rows)

| item | site | unit | quantity | value | known value |
|---|---|---|---|---|---|
| TEST P10 Cement | TEST P14 Archive Site | bag | 239 bag | ₹5,900.00 | ₹5,900.00 |
| TEST P10 Cement | TEST P14 Screen Site | bag | 1 bag | ₹100.00 | ₹100.00 |
| S1 Cement 53 230741 | S1 Site 230741 | bag230741 | 74 bag230741 | ₹3,324.59 | ₹3,324.59 |
| S1 Cement 53 230741 | S1 Site 230741 | bag230741 | 2 bag230741 | ₹200.00 | ₹200.00 |
| S1 Cement 53 230741 | S1 Site 230741 | bag230741 | 1 bag230741 | ₹100.00 | ₹100.00 |

**Is family ki 10 reports** (ST7301, pehli 10 of 10 rows)

| App report id | Report | Section | Apne filters | ST7301 |
|---|---|---|---|---|
| inventory.valuation | Stock Valuation | — | sites, items, parties, date_from, date_to, amount_min, amount_max, keyword | OK |
| inventory.movement | Stock Movement | — | sites, items, parties, date_from, date_to, amount_min, amount_max, keyword | OK |
| inventory.low-stock | Low Stock Alert | — | sites, items, parties, date_from, date_to, amount_min, amount_max, keyword | OK |
| inventory.by-item | Item-wise Summary | — | sites, items, parties, date_from, date_to, amount_min, amount_max, keyword | OK |
| inventory.by-site | Site-wise Distribution | — | sites, items, parties, date_from, date_to, amount_min, amount_max, keyword | OK |
| inventory.rate-history | Rate History | — | sites, items, parties, date_from, date_to, amount_min, amount_max, keyword | OK |
| inventory.supplier-purchase | Supplier Purchase | — | sites, items, parties, date_from, date_to, amount_min, amount_max, keyword | OK |
| inventory.consumption | Consumption Analysis | — | sites, items, parties, date_from, date_to, amount_min, amount_max, keyword | OK |
| inventory.dead-stock | Dead Stock | — | sites, items, parties, date_from, date_to, amount_min, amount_max, keyword | OK |
| inventory.transfers | Transfer Summary | — | sites, items, parties, date_from, date_to, amount_min, amount_max, keyword | OK |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Khaali = har site. |
| Items | `items` | multi | items | — | — | — |  |
| Suppliers | `parties` | multi | parties | — | — | — |  |
| From | `date_from` | date | — | — | — | — | Khaali = website ka apna shuru. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Closing Value Min | `amount_min` | number | — | — | — | — |  |
| Closing Value Max | `amount_max` | number | — | — | — | — |  |
| Item / Keyword | `keyword` | text | — | — | — | — | Website ka 'Search item...' dabba. |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Report → Tables (100 rows per page)

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.inventory_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori).

### Pipeline
- `GET /api/owner-app/v1/reports/inventory.<report>`
- `GET /api/owner-app/v1/check/inventory.<report>`

## 8. Checklist
- [ ] Home / Aur reports par 'Inventory Reports (10)' sahi jagah (#76) aur sahi naam se.
- [ ] Report chunne ki list me 10 reports, website ke kram me; har ek website jaise figures ke saath khulti hai.
- [ ] Default filters se khulta hai; period line 'All recorded history → 2026-12-13' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Items' (`items`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Suppliers' (`parties`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Closing Value Min' (`amount_min`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Closing Value Max' (`amount_max`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Item / Keyword' (`keyword`) website jaisa: same choices, same default, same result.
- [ ] Level 'Report' tap se khulta hai.
- [ ] Level 'Tables (100 rows per page)' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
