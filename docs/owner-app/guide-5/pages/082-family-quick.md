# Quick Reports (26)

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Quick Reports · `/reports` · website par: /reports → Suppliers → Supplier Due Summary

## 2. Mission
Website ki 'Quick Reports (26)' screen ki har report phone par, wahi figures ke saath.

## 3. Intention
Website ki Supplier Due Summary phone par: wahi tiles, wahi tables, wahi jod.

## 4. Screenshots
![website laptop](../shots/family-quick-laptop.jpg)
![website phone](../shots/family-quick-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/family-quick.jpg)

## 5. Definitions
- **Ek screen, kai reports** — App ek hi report screen banata hai; upar report chuno (id `quick.*`), phir wahi tiles / tables / footers draw karo jo pipeline bhejta hai. Har report ke apne filters neeche table me.
- **Kaise padhein** — Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
- **population** — Screen ka figure · ST7301: External invoices and source-linked settlements; inactive parties retained
- **opening basis** — Screen ka figure · ST7301: Recorded company opening, attributed only to its assigned site; no inferred invoice allocation
- **date basis** — Screen ka figure · ST7301: Balances at cutoff; period movements include older invoices. Allocations use recorded effective dates.
- **invoice filter** — Screen ka figure · ST7301: All eligible invoices
- **legacy retained invoice count** — Screen ka figure · ST7301: ₹0.00
- **missing payable due date count** — Screen ka figure · ST7301: ₹3.00
- **unclassified cash basis** — Screen ka figure · ST7301: Legacy contractor cash without invoice allocation is not assumed to be an advance
- **source history limit** — Screen ka figure · ST7301: Past overwritten allocation terms cannot be reconstructed from current records
- **complete row set** — Screen ka figure · ST7301: True
- **opening supplier liability** — Screen ka figure · ST7301: ₹0.00
- **opening held retention** — Screen ka figure · ST7301: ₹0.00
- **opening tax due** — Screen ka figure · ST7301: ₹0.00
- **opening advance** — Screen ka figure · ST7301: ₹0.00
- **opening net position** — Screen ka figure · ST7301: ₹0.00
- **period invoice face** — Screen ka figure · ST7301: ₹1,10,85,122.73
- **period opening liability** — Screen ka figure · ST7301: ₹1,100.00
- **Table: TABLE (247)** — Columns: supplier, site, type, opening supplier liability, opening held retention, opening tax due, opening advance, opening net position, period invoice face, period opening liability, period opening withholding, period party opening, period withholding, period cash paid, period allocations net, period retention released net, period tax remitted, payable now, held retention, supplier liability, tax due, unapplied advance, net position, legacy unclassified cash, unchecked invoice face, oldest payable due date
- **Table: INVOICE POSITIONS (577)** — Columns: source type, bill no, bill date, supplier, site, invoice amount, withholding amount, retention amount, allocated amount, payable now, retention held, outstanding amount, retention released, withholding remitted, withholding due, checked, settlement basis
- **Table: PAYMENT SOURCES (934)** — Columns: payment no, date, supplier, site, cash amount, in period
- **Table: SETTLEMENT EVENTS (49)** — Columns: bill no, date, type, amount, cash effect, cost effect
- **Filter: From** — Khaali = website ka apna shuru.
- **Filter: To** — Khaali = aaj.
- **Filter: Sites** — Khaali = har site.
- **Filter: Suppliers** — Website is list me sirf Supplier / Subcontractor / Labour contractor dikhati hai.
- **Filter: Status** — Khaali = All.

## 6. Example
> Test company ST7301 · period All recorded history → 2026-12-13
> 26 reports · Report check OK 19 · test data nahi 6 · bina zaroori filter mana 1 (website bhi pehle maangti hai)
> Owner Home → 'Quick Reports (26)' kholta hai (pipeline `GET /api/owner-app/v1/reports/quick.suppliers.due-summary`).
> Screen par: population = External invoices and source-linked settlements; inactive parties retained · opening basis = Recorded company opening, attributed only to its assigned site; no inferred invoice allocation · date basis = Balances at cutoff; period movements include older invoices. Allocations use recorded effective dates. · invoice filter = All eligible invoices · legacy retained invoice count = ₹0.00 · missing payable due date count = ₹3.00
> Table 'TABLE (247)' ki pehli line: supplier TEST Kiraya p2492212, site S1 Site, type test_p24_kiraya, opening supplier liability ₹0.00, opening held retention ₹0.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**TABLE (247)** (ST7301, pehli 5 of 100 rows)

| supplier | site | type | opening supplier liability | opening held retention | opening tax due |
|---|---|---|---|---|---|
| TEST Kiraya p2492212 | S1 Site | test_p24_kiraya | ₹0.00 | ₹0.00 | ₹0.00 |
| TEST Kiraya p2491876 | S1 Site | test_p24_kiraya | ₹0.00 | ₹0.00 | ₹0.00 |
| TEST Architect p2595290 | S1 Site | test_p25_consultant | ₹0.00 | ₹0.00 | ₹0.00 |
| TEST P19 Bechin 174053 | S1 Site | supplier | ₹0.00 | ₹0.00 | ₹0.00 |
| TEST P19 Bechin 142122 | S1 Site | supplier | ₹0.00 | ₹0.00 | ₹0.00 |

**Is family ki 26 reports** (ST7301, pehli 26 of 26 rows)

| App report id | Report | Section | Apne filters | ST7301 |
|---|---|---|---|---|
| quick.suppliers.due-summary | Supplier Due Summary | Suppliers | date_from, date_to, sites, suppliers, items, checked | data nahi |
| quick.suppliers.transactions | Supplier Transactions | Suppliers | date_from, date_to, sites, suppliers | OK |
| quick.suppliers.item-spend | Supplier Item Spend | Suppliers | date_from, date_to, sites, suppliers, items, checked | OK |
| quick.suppliers.rate-compare | Supplier Rate Compare | Suppliers | date_from, date_to, sites, suppliers, items, checked | OK |
| quick.suppliers.unchecked | Supplier Unchecked List | Suppliers | date_from, date_to, sites, suppliers | OK |
| quick.sites.money-snapshot | Site Money Snapshot | Sites / Projects | date_from, date_to, sites | OK |
| quick.sites.cost-split | Site Cost Split | Sites / Projects | date_from, date_to, sites, items, checked | OK |
| quick.sites.material-summary | Site Material Summary | Sites / Projects | date_from, date_to, sites, items | OK |
| quick.sites.due-snapshot | Site Due Snapshot | Sites / Projects | date_from, date_to, sites, items, checked | data nahi |
| quick.sites.unchecked-control | Site Unchecked Control | Sites / Projects | date_from, date_to, sites, items, checked | data nahi |
| quick.people.party-summary | Party Summary | People / Individuals | date_from, date_to, sites, party_types, parties | OK |
| quick.people.transactions | Party Transactions | People / Individuals | date_from, date_to, sites, party_types, parties | 400 |
| quick.people.staff-advance | Staff Salary & Advance | People / Individuals | date_from, date_to, sites, parties | data nahi |
| quick.people.labour-subcontract | Labour / Subcontract Summary | People / Individuals | date_from, date_to, sites, party_types, parties, checked | data nahi |
| quick.people.lender-interest | Lender & Interest | People / Individuals | date_from, date_to, sites, party_types, parties, checked | OK |
| quick.company.money-summary | Company Money Summary | Company Profit & Summary | date_from, date_to, sites | OK |
| quick.company.gross-profit | Simple Gross Profit | Company Profit & Summary | date_from, date_to, sites | OK |
| quick.company.net-profit | Simple Net Profit | Company Profit & Summary | date_from, date_to, sites | OK |
| quick.company.where-money-went | Where Money Went | Company Profit & Summary | date_from, date_to, sites | OK |
| quick.company.cashflow | Cashflow Simple | Company Profit & Summary | date_from, date_to, sites | OK |
| quick.company.detailed-analysis | Detailed Company Analysis | Company Profit & Summary | date_from, date_to, sites | OK |
| quick.payments.summary | Payment Summary | Payments | date_from, date_to, sites, payment_types, party_types, parties, banks, checked | OK |
| quick.payments.by-bank | Payments by Bank | Payments | date_from, date_to, sites, payment_types, party_types, parties, banks, checked | OK |
| quick.payments.by-party-type | Payments by Party Type | Payments | date_from, date_to, sites, payment_types, party_types, parties, banks, checked | OK |
| quick.payments.due-vs-paid | Due vs Paid | Payments | date_from, date_to, sites, payment_types, party_types, parties, banks, checked | data nahi |
| quick.payments.recent | Recent Payments | Payments | date_from, date_to, sites, payment_types, party_types, parties, banks, show, checked | OK |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| From | `date_from` | date | — | — | — | — | Khaali = website ka apna shuru. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Sites | `sites` | multi | sites | — | — | — | Khaali = har site. |
| Suppliers | `suppliers` | multi | parties | — | — | — | Website is list me sirf Supplier / Subcontractor / Labour contractor dikhati hai. |
| Items | `items` | multi | items | — | — | — |  |
| Status | `checked` | choice | — | Checked, Unchecked | — | — | Khaali = All. |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Report → Tables (100 rows per page)

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.simple_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori).

### Pipeline
- `GET /api/owner-app/v1/reports/quick.<report>`
- `GET /api/owner-app/v1/check/quick.<report>`

## 8. Checklist
- [ ] Home / Aur reports par 'Quick Reports (26)' sahi jagah (#82) aur sahi naam se.
- [ ] Report chunne ki list me 26 reports, website ke kram me; har ek website jaise figures ke saath khulti hai.
- [ ] Default filters se khulta hai; period line 'All recorded history → 2026-12-13' dikhti hai.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Suppliers' (`suppliers`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Items' (`items`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Status' (`checked`) website jaisa: same choices, same default, same result.
- [ ] Level 'Report' tap se khulta hai.
- [ ] Level 'Tables (100 rows per page)' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
