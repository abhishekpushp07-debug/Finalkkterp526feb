# Low Stock Alert

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Insight → Low Stock Alert · `/insights/low-stock`

## 2. Mission
Low Stock Alert: Website ka Insight page isi report ka jawab dikhata hai. Uska 'Est. order cost' browser me banta hai: phone par nahi (phone khud paisa nahi ginta).

## 3. Intention
Website ki Low Stock Alert phone par: wahi tiles, wahi tables, wahi jod.

## 4. Screenshots
![website laptop](../shots/insights.low-stock-laptop.jpg)
![website phone](../shots/insights.low-stock-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/insights.low-stock.jpg)

## 5. Definitions
- **Kaise padhein** — Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
- **total positions** — Screen ka figure · ST7301: 128
- **known value** — Screen ka figure · ST7301: ₹78,19,965.03
- **total value** — Screen ka figure · ST7301: ₹78,19,965.03
- **missing history count** — Screen ka figure · ST7301: 0
- **low stock** — Screen ka figure · ST7301: 0
- **zero stock** — Screen ka figure · ST7301: 2
- **negative stock** — Screen ka figure · ST7301: 0
- **normal** — Screen ka figure · ST7301: 126
- **Table: Breakdown (2)** — Columns: item, site, unit, quantity, value, known value, avg rate, reorder level, min stock, last movement, source count, deficit
- **Table: Sources (568)** — Columns: item, site, txn no, date, txn type, source type, unit, quantity, value, direction, is opening, remarks, checked status
- **Table: Reconciliation (257)** — Columns: label, unit, opening, opening introduced, increases, decreases, closing, calculated closing, difference, status
- **Filter: Sites** — Khaali = har site.
- **Filter: From** — Khaali = website ka apna shuru.
- **Filter: To** — Khaali = aaj.
- **Filter: Item / Keyword** — Website ka 'Search item...' dabba.

## 6. Example
> Test company ST7301 · period All recorded history → 2026-12-13
> Owner Home → 'Low Stock Alert' kholta hai (pipeline `GET /api/owner-app/v1/reports/insights.low-stock`).
> Screen par: total positions = 128 · known value = ₹78,19,965.03 · total value = ₹78,19,965.03 · missing history count = 0 · low stock = 0 · zero stock = 2
> Table 'Breakdown (2)' ki pehli line: item TEST P10 Cement, site S1 Site 230741, unit bag, quantity 0 bag, value ₹0.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Breakdown (2)** (ST7301, pehli 2 of 2 rows)

| item | site | unit | quantity | value | known value |
|---|---|---|---|---|---|
| TEST P10 Cement | S1 Site 230741 | bag | 0 bag | ₹0.00 | ₹0.00 |
| S1 Cement 53 | S1 Site 230741 | bag | 0 bag | ₹0.00 | ₹0.00 |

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
- `GET /api/owner-app/v1/reports/insights.low-stock`
- `GET /api/owner-app/v1/check/insights.low-stock`

## 8. Checklist
- [ ] Home / Aur reports par 'Low Stock Alert' sahi jagah (#65) aur sahi naam se.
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
