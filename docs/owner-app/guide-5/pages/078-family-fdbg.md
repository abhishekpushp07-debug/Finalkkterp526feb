# FD & BG Reports (6)

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
FD & BG → FD & BG Reports · `/reports/fd-bg` · website par: /reports/fd-bg → FD Summary

## 2. Mission
Website ki 'FD & BG Reports (6)' screen ki har report phone par, wahi figures ke saath.

## 3. Intention
Website ki FD Summary phone par: wahi tiles, wahi tables, wahi jod.

## 4. Screenshots
![website laptop](../shots/family-fdbg-laptop.jpg)
![website phone](../shots/family-fdbg-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/family-fdbg.jpg)

## 5. Definitions
- **Ek screen, kai reports** — App ek hi report screen banata hai; upar report chuno (id `fdbg.*`), phir wahi tiles / tables / footers draw karo jo pipeline bhejta hai. Har report ke apne filters neeche table me.
- **Kaise padhein** — Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
- **FD principal (funded)** — Screen ka figure · ST7301: ₹13,20,150.00
- **Under BG lien** — Screen ka figure · ST7301: ₹2,10,700.00
- **Free to withdraw** — Screen ka figure · ST7301: ₹11,09,750.00
- **Opening** — Screen ka figure · ST7301: ₹0.00
- **Funded in period** — Screen ka figure · ST7301: ₹13,23,550.00
- **Principal released** — Screen ka figure · ST7301: ₹4,600.00
- **Cash received** — Screen ka figure · ST7301: ₹4,662.00
- **Interest received** — Screen ka figure · ST7301: ₹62.00
- **Principal loss** — Screen ka figure · ST7301: ₹0.00
- **Record-only FDs** — Screen ka figure · ST7301: 62
- **Needs review** — Screen ka figure · ST7301: 0
- **Table: Positions as of the end date (122)** — Columns: FD no., Site, Bank, Start, Maturity, Days left, Basis, Principal, Opening, Funded, Released, Remaining, Under lien, Free, Cash back, Interest, Loss, Status
- **Table: FD releases / closures in the period (minus rows = reversals) (26)** — Columns: Date, FD no., Principal released, Interest, Loss, Cash received, Entry
- **Filter: From** — Khaali = website ka apna shuru.
- **Filter: To** — Khaali = aaj.
- **Filter: Sites** — Khaali = har site.
- **Filter: Keyword** — Website ka Keyword dabba (server par dhoondhta hai).

## 6. Example
> Test company ST7301 · period All recorded history → 2026-12-13
> 6 reports · Report check OK 6
> Owner Home → 'FD & BG Reports (6)' kholta hai (pipeline `GET /api/owner-app/v1/reports/fdbg.fd-summary`).
> Screen par: FD principal (funded) = ₹13,20,150.00 · Under BG lien = ₹2,10,700.00 · Free to withdraw = ₹11,09,750.00 · Opening = ₹0.00 · Funded in period = ₹13,23,550.00 · Principal released = ₹4,600.00
> Table 'Positions as of the end date (122)' ki pehli line: FD no. S4T19358-FD, Site S1 Site, Bank S4T19358 Bank, Start 2026-11-21, Maturity 2027-11-21
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Positions as of the end date (122)** (ST7301, pehli 5 of 100 rows)

| FD no. | Site | Bank | Start | Maturity | Days left |
|---|---|---|---|---|---|
| S4T19358-FD | S1 Site | S4T19358 Bank | 2026-11-21 | 2027-11-21 | 343 |
| S4T19478-FD | S1 Site | S4T19358 Bank | 2026-11-21 | 2027-11-21 | 343 |
| S4T47004-FD | S1 Site | S4T19358 Bank | 2026-11-22 | 2027-11-22 | 344 |
| S4T53717-FD | S1 Site | S4T19358 Bank | 2026-11-22 | 2027-11-22 | 344 |
| S4T53963-FD | S1 Site | S4T19358 Bank | 2026-11-22 | 2027-11-22 | 344 |

**Is family ki 6 reports** (ST7301, pehli 6 of 6 rows)

| App report id | Report | Section | Apne filters | ST7301 |
|---|---|---|---|---|
| fdbg.fd-summary | FD Summary | — | date_from, date_to, sites, amount_min, amount_max, keyword | OK |
| fdbg.fd-maturity | FD Maturity Calendar | — | date_from, date_to, sites, amount_min, amount_max, keyword | OK |
| fdbg.fd-ledger | FD Ledger (In/Out) | — | date_from, date_to, sites, amount_min, amount_max, keyword | OK |
| fdbg.bg-summary | BG Summary | — | date_from, date_to, sites, amount_min, amount_max, keyword, purposes | OK |
| fdbg.bg-charges | BG Charges Register | — | date_from, date_to, sites, amount_min, amount_max, keyword, purposes | OK |
| fdbg.fd-bg-linked | FD Linked to BG | — | date_from, date_to, sites, amount_min, amount_max, keyword, purposes | OK |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| From | `date_from` | date | — | — | — | — | Khaali = website ka apna shuru. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Sites | `sites` | multi | sites | — | — | — | Khaali = har site. |
| Amount Min | `amount_min` | number | — | — | — | — |  |
| Amount Max | `amount_max` | number | — | — | — | — |  |
| Keyword | `keyword` | text | — | — | — | — | Website ka Keyword dabba (server par dhoondhta hai). |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Report → Tables (100 rows per page)

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.fd_bg_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori).

### Pipeline
- `GET /api/owner-app/v1/reports/fdbg.<report>`
- `GET /api/owner-app/v1/check/fdbg.<report>`

## 8. Checklist
- [ ] Home / Aur reports par 'FD & BG Reports (6)' sahi jagah (#78) aur sahi naam se.
- [ ] Report chunne ki list me 6 reports, website ke kram me; har ek website jaise figures ke saath khulti hai.
- [ ] Default filters se khulta hai; period line 'All recorded history → 2026-12-13' dikhti hai.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount Min' (`amount_min`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount Max' (`amount_max`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Keyword' (`keyword`) website jaisa: same choices, same default, same result.
- [ ] Level 'Report' tap se khulta hai.
- [ ] Level 'Tables (100 rows per page)' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
