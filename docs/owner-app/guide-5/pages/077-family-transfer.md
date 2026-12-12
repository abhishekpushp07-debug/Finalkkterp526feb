# Site to Site Reports (10)

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Site Transfer Reports · `/reports/site-transfers` · website par: /reports/site-transfers → Transfer Summary

## 2. Mission
Website ki 'Site to Site Reports (10)' screen ki har report phone par, wahi figures ke saath.

## 3. Intention
Website ki Transfer Summary phone par: wahi tiles, wahi tables, wahi jod.

## 4. Screenshots
![website laptop](../shots/family-transfer-laptop.jpg)
![website phone](../shots/family-transfer-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/family-transfer.jpg)

## 5. Definitions
- **Ek screen, kai reports** — App ek hi report screen banata hai; upar report chuno (id `transfer.*`), phir wahi tiles / tables / footers draw karo jo pipeline bhejta hai. Har report ke apne filters neeche table me.
- **Kaise padhein** — Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
- **total transfers** — Screen ka figure · ST7301: 60
- **known dispatched value** — Screen ka figure · ST7301: ₹24,236.34
- **period dispatched value** — Screen ka figure · ST7301: ₹24,236.34
- **known in transit value** — Screen ka figure · ST7301: ₹0.00
- **in transit value** — Screen ka figure · ST7301: ₹0.00
- **period received value** — Screen ka figure · ST7301: ₹17,581.46
- **period returned value** — Screen ka figure · ST7301: ₹6,654.88
- **company profit impact** — Screen ka figure · ST7301: ₹0.00
- **missing history count** — Screen ka figure · ST7301: 0
- **Table: Breakdown (60)** — Columns: date, source type, transfer no, from, to, status, recorded status, dispatched value, in transit, received value, returned value, in transit value, value, days in transit, company profit impact, period dispatched, period received, period returned, source count
- **Table: Positions (60)** — Columns: date, source type, transfer no, from, to, status, recorded status, dispatched value, in transit, received value, returned value, in transit value, value, days in transit, company profit impact, period dispatched, period received, period returned, source count
- **Table: Item Lines (60)** — Columns: item, source type, unit, dispatched quantity, received quantity, returned quantity, in transit quantity, dispatched value
- **Table: Sources (117)** — Columns: item, date, source type, kind, unit, quantity, value
- **Filter: From** — Khaali = website ka apna shuru.
- **Filter: To** — Khaali = aaj.
- **Filter: Sites** — Khaali = har site.
- **Filter: Keyword** — Transfer no ya site.

## 6. Example
> Test company ST7301 · period All recorded history → 2026-12-13
> 10 reports · Report check OK 10
> Owner Home → 'Site to Site Reports (10)' kholta hai (pipeline `GET /api/owner-app/v1/reports/transfer.summary`).
> Screen par: total transfers = 60 · known dispatched value = ₹24,236.34 · period dispatched value = ₹24,236.34 · known in transit value = ₹0.00 · in transit value = ₹0.00 · period received value = ₹17,581.46
> Table 'Breakdown (60)' ki pehli line: date 2026-12-12, source type Transfer, transfer no ST00067/2026-27, from S1 Site, to S1 Site 230741
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Breakdown (60)** (ST7301, pehli 5 of 60 rows)

| date | source type | transfer no | from | to | status |
|---|---|---|---|---|---|
| 2026-12-12 | Transfer | ST00067/2026-27 | S1 Site | S1 Site 230741 | Requested |
| 2026-12-12 | Transfer | ST00066/2026-27 | S1 Site | S1 Site 230741 | Requested |
| 2026-12-12 | Transfer | ST00065/2026-27 | S1 Site | S1 Site 230741 | Requested |
| 2026-12-08 | Transfer | ST00064/2026-27 | S1 Site | S1 Site 230741 | Received |
| 2026-12-08 | Transfer | ST00063/2026-27 | S1 Site | S1 Site 230741 | Received |

**Is family ki 10 reports** (ST7301, pehli 10 of 10 rows)

| App report id | Report | Section | Apne filters | ST7301 |
|---|---|---|---|---|
| transfer.summary | Transfer Summary | — | date_from, date_to, sites, checked_status, keyword | OK |
| transfer.in-transit | In Transit | — | date_from, date_to, sites, checked_status, keyword | OK |
| transfer.by-source | By Source Site | — | date_from, date_to, sites, checked_status, keyword | OK |
| transfer.by-destination | By Destination Site | — | date_from, date_to, sites, checked_status, keyword | OK |
| transfer.by-item | Item-wise Transfers | — | date_from, date_to, sites, checked_status, keyword | OK |
| transfer.register | Transfer Register | — | date_from, date_to, sites, checked_status, keyword | OK |
| transfer.value-impact | Value Impact | — | date_from, date_to, sites, checked_status, keyword | OK |
| transfer.warehouse-movement | Warehouse Movement | — | date_from, date_to, sites, checked_status, keyword | OK |
| transfer.delayed-receipts | Delayed Receipts | — | date_from, date_to, sites, checked_status, keyword | OK |
| transfer.exceptions | Exceptions | — | date_from, date_to, sites, checked_status, keyword | OK |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| From | `date_from` | date | — | — | — | — | Khaali = website ka apna shuru. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Sites | `sites` | multi | sites | — | — | — | Khaali = har site. |
| Status | `checked_status` | choice | — | Requested / Approved, In Transit, Received, Cancelled | — | — |  |
| Keyword | `keyword` | text | — | — | — | — | Transfer no ya site. |

Drill-only (app khud bhejta hai): `source_sites`, `dest_sites`, `table`, `offset`, `limit`

### Levels
Report → Tables (100 rows per page)

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.site_transfer_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori).

### Pipeline
- `GET /api/owner-app/v1/reports/transfer.<report>`
- `GET /api/owner-app/v1/check/transfer.<report>`

## 8. Checklist
- [ ] Home / Aur reports par 'Site to Site Reports (10)' sahi jagah (#77) aur sahi naam se.
- [ ] Report chunne ki list me 10 reports, website ke kram me; har ek website jaise figures ke saath khulti hai.
- [ ] Default filters se khulta hai; period line 'All recorded history → 2026-12-13' dikhti hai.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Status' (`checked_status`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Keyword' (`keyword`) website jaisa: same choices, same default, same result.
- [ ] Level 'Report' tap se khulta hai.
- [ ] Level 'Tables (100 rows per page)' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
