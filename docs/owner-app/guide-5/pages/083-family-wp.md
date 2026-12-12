# WP Reports (13)

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Work Programme → WP Reports · `/work-programme/reports` · website par: /work-programme/reports → Stock vs Work Programme → Stock vs Planned Requirement

## 2. Mission
Website ki 'WP Reports (13)' screen ki har report phone par, wahi figures ke saath.

## 3. Intention
Website ki Stock vs Planned Requirement phone par: wahi tiles, wahi tables, wahi jod.

## 4. Screenshots
![website laptop](../shots/family-wp-laptop.jpg)
![website phone](../shots/family-wp-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/family-wp.jpg)

## 5. Definitions
- **Ek screen, kai reports** — App ek hi report screen banata hai; upar report chuno (id `wp.*`), phir wahi tiles / tables / footers draw karo jo pipeline bhejta hai. Har report ke apne filters neeche table me.
- **Kaise padhein** — Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
- **Items** — Screen ka figure · ST7301: 0
- **Short now** — Screen ka figure · ST7301: 0
- **Rows where WP ≠ stock** — Screen ka figure · ST7301: 0
- **Table: Item: remaining need vs usable stock (minus gap = short; highlighted = WP ≠ stock used) (0)** — Columns: Site, Item, Unit, Planned, Target, WP executed, Stock used, WP − stock, Remaining need, On hand now, Gap (on hand − remaining), On hand − full target, Status
- **Filter: Sites** — Khaali = aapki saari sites jinka programme hai.
- **Filter: As of** — Khaali = aaj (website jaisa).

## 6. Example
> Test company ST7301 · period All recorded history → 2026-12-13
> 13 reports · Report check OK 0 · test data nahi 13
> Owner Home → 'WP Reports (13)' kholta hai (pipeline `GET /api/owner-app/v1/reports/wp.S1-stock-vs-planned`).
> Screen par: Items = 0 · Short now = 0 · Rows where WP ≠ stock = 0
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Is family ki 13 reports** (ST7301, pehli 13 of 13 rows)

| App report id | Report | Section | Apne filters | ST7301 |
|---|---|---|---|---|
| wp.S1-stock-vs-planned | Stock vs Planned Requirement | Stock vs Work Programme | sites, as_of | data nahi |
| wp.S2-upcoming-need | Next 30/60/90 Day Need vs Stock | Stock vs Work Programme | sites, start | data nahi |
| wp.S3-availability-risk | Stage-wise Material Availability Risk | Stock vs Work Programme | sites, as_of | data nahi |
| wp.S4-movement-variance | Stock Movement vs Plan Variance (Monthly) | Stock vs Work Programme | sites, date_from, date_to | data nahi |
| wp.S5-excess-stock | Excess / Dead Stock vs Plan | Stock vs Work Programme | sites, as_of | data nahi |
| wp.T1-planned-vs-achieved | Planned% vs Achieved% (Stage-Month) | Timely Execution | sites, as_of | data nahi |
| wp.T2-slippage | Slippage & Critical Stages | Timely Execution | sites, as_of | data nahi |
| wp.M1-target-vs-executed | Stage-wise Target vs Executed | Material Consumption | sites, as_of | data nahi |
| wp.M2-material-by-stage | Material-wise Consumption by Stage (Pivot) | Material Consumption | sites, as_of | data nahi |
| wp.M3-monthly-trend | Monthly Consumption Trend vs Target | Material Consumption | sites, date_from, date_to | data nahi |
| wp.R1-stage-stock-summary | Stage-wise Stock Summary | Stage-wise Inventory | sites | data nahi |
| wp.R2-stage-material-inflow | Stage-wise Material Inflow | Stage-wise Inventory | sites | data nahi |
| wp.R3-stage-consumption-vs-target | Stage-wise Consumption vs WP Target | Stage-wise Inventory | sites | data nahi |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Khaali = aapki saari sites jinka programme hai. |
| As of | `as_of` | date | — | — | — | — | Khaali = aaj (website jaisa). |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Report → Tables (100 rows per page)

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.wp_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori).

### Pipeline
- `GET /api/owner-app/v1/reports/wp.<report>`
- `GET /api/owner-app/v1/check/wp.<report>`

## 8. Checklist
- [ ] Home / Aur reports par 'WP Reports (13)' sahi jagah (#83) aur sahi naam se.
- [ ] Report chunne ki list me 13 reports, website ke kram me; har ek website jaise figures ke saath khulti hai.
- [ ] Default filters se khulta hai; period line 'All recorded history → 2026-12-13' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'As of' (`as_of`) website jaisa: same choices, same default, same result.
- [ ] Level 'Report' tap se khulta hai.
- [ ] Level 'Tables (100 rows per page)' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
