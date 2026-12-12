# Roznamcha Reports (5)

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Roznamcha Reports · `/reports/roznamcha` · website par: /reports/roznamcha → Wallet Balances

## 2. Mission
Website ki 'Roznamcha Reports (5)' screen ki har report phone par, wahi figures ke saath.

## 3. Intention
Website ki Wallet Balances phone par: wahi tiles, wahi tables, wahi jod.

## 4. Screenshots
![website laptop](../shots/family-roznamcha-laptop.jpg)
![website phone](../shots/family-roznamcha-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/family-roznamcha.jpg)

## 5. Definitions
- **Ek screen, kai reports** — App ek hi report screen banata hai; upar report chuno (id `roznamcha.*`), phir wahi tiles / tables / footers draw karo jo pipeline bhejta hai. Har report ke apne filters neeche table me.
- **Kaise padhein** — Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
- **total wallets** — Screen ka figure · ST7301: 48
- **total balance** — Screen ka figure · ST7301: ₹13,883.00
- **known recorded balance** — Screen ka figure · ST7301: ₹13,883.00
- **missing history count** — Screen ka figure · ST7301: 0
- **Table: Breakdown (48)** — Columns: source type, wallet name, wallet type, active, opening balance, opening introduced, credits, debits, current balance, known recorded balance
- **Table: Sources (245)** — Columns: date, source type, wallet, direction, amount, kind
- **Table: Reconciliation (49)** — Columns: label, unit, opening, opening introduced, increases, decreases, closing, calculated closing, difference, status
- **Filter: From** — Khaali = website ka apna shuru.
- **Filter: To** — Khaali = aaj.
- **Filter: Sites** — Khaali = har site.
- **Filter: Keyword** — Website ka Keyword dabba (server par dhoondhta hai).

## 6. Example
> Test company ST7301 · period All recorded history → 2026-12-13
> 5 reports · Report check OK 4 · test data nahi 1
> Owner Home → 'Roznamcha Reports (5)' kholta hai (pipeline `GET /api/owner-app/v1/reports/roznamcha.wallet-balances`).
> Screen par: total wallets = 48 · total balance = ₹13,883.00 · known recorded balance = ₹13,883.00 · missing history count = 0
> Table 'Breakdown (48)' ki pehli line: source type Wallet, wallet name TEST P9 Office Cash, wallet type OFFICE, active Yes, opening balance ₹0.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Breakdown (48)** (ST7301, pehli 5 of 48 rows)

| source type | wallet name | wallet type | active | opening balance | opening introduced |
|---|---|---|---|---|---|
| Wallet | TEST P9 Office Cash | OFFICE | Yes | ₹0.00 | ₹0.00 |
| Wallet | TEST P9 Spare Cash | SITE | Yes | ₹0.00 | ₹0.00 |
| Wallet | TEST T396175D4 W1 | STAFF | Yes | ₹0.00 | ₹0.00 |
| Wallet | TEST T396175D4 W2 | STAFF | Yes | ₹0.00 | ₹0.00 |
| Wallet | TEST T3964B78B W1 | STAFF | Yes | ₹0.00 | ₹500.00 |

**Is family ki 5 reports** (ST7301, pehli 5 of 5 rows)

| App report id | Report | Section | Apne filters | ST7301 |
|---|---|---|---|---|
| roznamcha.wallet-balances | Wallet Balances | — | date_from, date_to, sites, amount_min, amount_max, keyword | OK |
| roznamcha.transfers-summary | Transfers Summary | — | date_from, date_to, sites, amount_min, amount_max, keyword | OK |
| roznamcha.site-expenses | Site Cash Spent | — | date_from, date_to, sites, amount_min, amount_max, keyword | OK |
| roznamcha.staff-expenses | Staff Cash Spent | — | date_from, date_to, sites, staff, amount_min, amount_max, keyword | data nahi |
| roznamcha.pending-expenses | Pending Unchecked | — | date_from, date_to, sites, amount_min, amount_max, keyword | OK |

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
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.roznamcha_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori).

### Pipeline
- `GET /api/owner-app/v1/reports/roznamcha.<report>`
- `GET /api/owner-app/v1/check/roznamcha.<report>`

## 8. Checklist
- [ ] Home / Aur reports par 'Roznamcha Reports (5)' sahi jagah (#79) aur sahi naam se.
- [ ] Report chunne ki list me 5 reports, website ke kram me; har ek website jaise figures ke saath khulti hai.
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
