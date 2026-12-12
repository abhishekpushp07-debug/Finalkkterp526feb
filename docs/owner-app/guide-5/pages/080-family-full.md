# Full Reports (59)

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Full Reports (60) · `/reports/advanced` · website par: /reports/advanced → Financial Reports → Financial Summary Dashboard

## 2. Mission
Website ki 'Full Reports (59)' screen ki har report phone par, wahi figures ke saath.

## 3. Intention
Website ki Financial Summary Dashboard phone par: wahi tiles, wahi tables, wahi jod.

## 4. Screenshots
![website laptop](../shots/family-full-laptop.jpg)
![website phone](../shots/family-full-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/family-full.jpg)

## 5. Definitions
- **Ek screen, kai reports** — App ek hi report screen banata hai; upar report chuno (id `full.*`), phir wahi tiles / tables / footers draw karo jo pipeline bhejta hai. Har report ke apne filters neeche table me.
- **Kaise padhein** — Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
- **Net profit** — Screen ka figure · ST7301: −₹95,63,679.25
- **Recognised revenue** — Screen ka figure · ST7301: ₹2,47,990.00
- **Other income + FD interest** — Screen ka figure · ST7301: ₹35,106.95
- **Total cost** — Screen ka figure · ST7301: ₹98,46,776.20
- **Net margin** — Screen ka figure · ST7301: -3378.23%
- **Money in** — Screen ka figure · ST7301: ₹3,54,930.50
- **Money out** — Screen ka figure · ST7301: ₹84,01,824.18
- **Net money (in − out)** — Screen ka figure · ST7301: −₹80,46,893.68
- **Bank + cash at end** — Screen ka figure · ST7301: −₹79,96,393.68
- **You owe** — Screen ka figure · ST7301: ₹2,31,30,443.40
- **Owed to you** — Screen ka figure · ST7301: ₹60,54,556.14
- **FD principal** — Screen ka figure · ST7301: ₹13,20,150.00
- **Table: Profit — revenue to net profit (11)** — Columns: Line, Amount, Kind
- **Table: Actual money — by purpose (21)** — Columns: Group, Purpose, Entries, Money in, Money out, Net
- **Table: Positions at the end date (each its own block, never added) (12)** — Columns: Block, Position, Amount, As of, Basis
- **Table: By original site (company-only items are their own row) (8)** — Columns: Site, Revenue, Other income, Cost (excl. interest), Interest, Gross profit, Net profit, Margin
- **Filter: Period** — From / To bharne par Period nahi bheja jata (website jaisa).
- **Filter: Site** — Khaali = All sites.
- **Filter: From** — Khaali = website ka apna shuru.
- **Filter: To** — Khaali = aaj.

## 6. Example
> Test company ST7301 · period 2026-04-01 → 2026-12-13 · Period: Financial Year
> 59 reports · Report check OK 54 · test data nahi 5
> Owner Home → 'Full Reports (59)' kholta hai (pipeline `GET /api/owner-app/v1/reports/full.financial.summary`).
> Screen par: Net profit = −₹95,63,679.25 · Recognised revenue = ₹2,47,990.00 · Other income + FD interest = ₹35,106.95 · Total cost = ₹98,46,776.20 · Net margin = -3378.23% · Money in = ₹3,54,930.50
> Table 'Profit — revenue to net profit (11)' ki pehli line: Line Recognised govt revenue, Amount ₹2,47,990.00, Kind Income
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Profit — revenue to net profit (11)** (ST7301, pehli 5 of 11 rows)

| Line | Amount | Kind |
|---|---|---|
| Recognised govt revenue | ₹2,47,990.00 | Income |
| Other income + FD interest | ₹35,106.95 | Income |
| Supplier challans / bills | −₹77,84,163.02 | Cost |
| Salary (paid + TDS jama) | −₹11,68,956.08 | Cost |
| Payments to other individuals | −₹7,97,420.50 | Cost |

**Is family ki 59 reports** (ST7301, pehli 59 of 59 rows)

| App report id | Report | Section | Apne filters | ST7301 |
|---|---|---|---|---|
| full.financial.summary | Financial Summary Dashboard | Financial Reports | period, site, date_from, date_to | OK |
| full.financial.bills-analysis | Bills Analysis | Financial Reports | period, site, date_from, date_to | OK |
| full.financial.payments-analysis | Payments Analysis | Financial Reports | period, site, date_from, date_to | OK |
| full.financial.receipts-analysis | Govt Receipts Analysis | Financial Reports | period, site, date_from, date_to | OK |
| full.financial.expenses-analysis | Expenses Analysis | Financial Reports | period, site, date_from, date_to | OK |
| full.financial.cash-flow | Cash Flow Statement | Financial Reports | period, site, date_from, date_to | OK |
| full.financial.profitability | Profitability Analysis | Financial Reports | period, site, date_from, date_to | OK |
| full.financial.tax-summary | Tax Summary | Financial Reports | period, site, date_from, date_to | OK |
| full.financial.bank-reconciliation | Bank Reconciliation | Financial Reports | period, site, date_from, date_to | OK |
| full.financial.outstanding-payables | Outstanding Payables | Financial Reports | period, site, date_from, date_to | OK |
| full.financial.outstanding-receivables | Outstanding Receivables | Financial Reports | period, site, date_from, date_to | OK |
| full.inventory.stock-summary | Stock Summary | Inventory Reports | period, site, date_from, date_to | OK |
| full.inventory.movement-summary | Stock Movement | Inventory Reports | period, site, date_from, date_to | OK |
| full.inventory.grn-register | GRN Register | Inventory Reports | period, site, date_from, date_to | OK |
| full.inventory.consumption-analysis | Consumption Analysis | Inventory Reports | period, site, date_from, date_to | OK |
| full.inventory.transfer-register | Transfer Register | Inventory Reports | period, site, date_from, date_to | OK |
| full.inventory.reorder-analysis | Reorder Analysis | Inventory Reports | period, site, date_from, date_to | data nahi |
| full.inventory.abc-analysis | ABC Analysis | Inventory Reports | period, site, date_from, date_to | OK |
| full.inventory.dead-stock | Dead Stock | Inventory Reports | period, site, date_from, date_to | OK |
| full.inventory.rate-variance | Rate Variance | Inventory Reports | period, site, date_from, date_to | OK |
| full.inventory.supplier-wise-purchase | Supplier-wise Purchase | Inventory Reports | period, site, date_from, date_to | OK |
| full.inventory.site-wise-stock | Site-wise Stock | Inventory Reports | period, site, date_from, date_to | OK |
| full.inventory.expiry-tracking | Expiry Tracking | Inventory Reports | period, site, date_from, date_to | OK |
| full.projects.overview | Project Overview | Project & Site Reports | period, site, date_from, date_to | OK |
| full.projects.site-performance | Site Performance | Project & Site Reports | period, site, date_from, date_to | OK |
| full.projects.cost-analysis | Cost Analysis | Project & Site Reports | period, site, date_from, date_to | OK |
| full.projects.progress-tracking | Progress Tracking | Project & Site Reports | period, site, date_from, date_to | data nahi |
| full.projects.resource-utilization | Resource Utilization | Project & Site Reports | period, site, date_from, date_to | OK |
| full.projects.material-consumption-vs-budget | Material vs Budget | Project & Site Reports | period, site, date_from, date_to | data nahi |
| full.projects.labour-analysis | Labour Analysis | Project & Site Reports | period, site, date_from, date_to | OK |
| full.projects.equipment-utilization | Equipment Utilization | Project & Site Reports | period, site, date_from, date_to | OK |
| full.projects.subcontractor-performance | Subcontractor Performance | Project & Site Reports | period, site, date_from, date_to | OK |
| full.projects.daily-progress | Daily Progress | Project & Site Reports | period, site, date_from, date_to | data nahi |
| full.projects.weekly-summary | Weekly Summary | Project & Site Reports | period, site, date_from, date_to | OK |
| full.projects.monthly-review | Monthly Review | Project & Site Reports | period, site, date_from, date_to | OK |
| full.parties.supplier-analysis | Supplier Analysis | Party & Vendor Reports | period, site, date_from, date_to | OK |
| full.parties.ledger.party | Party Ledger | Party & Vendor Reports | period, site, date_from, date_to, party | OK |
| full.parties.subcontractor-analysis | Subcontractor Analysis | Party & Vendor Reports | period, site, date_from, date_to | OK |
| full.parties.labour-contractor-analysis | Labour Contractor Analysis | Party & Vendor Reports | period, site, date_from, date_to | OK |
| full.parties.outstanding-summary | Outstanding Summary | Party & Vendor Reports | period, site, date_from, date_to | OK |
| full.parties.payment-history | Payment History | Party & Vendor Reports | period, site, date_from, date_to, party | OK |
| full.parties.credit-analysis | Credit Analysis | Party & Vendor Reports | period, site, date_from, date_to | OK |
| full.parties.new-parties | New Parties | Party & Vendor Reports | period, site, date_from, date_to | OK |
| full.parties.inactive-parties | Inactive Parties | Party & Vendor Reports | period, site, date_from, date_to | OK |
| full.parties.rate-comparison | Rate Comparison | Party & Vendor Reports | period, site, date_from, date_to | OK |
| full.parties.compliance-status | Compliance Status | Party & Vendor Reports | period, site, date_from, date_to | OK |
| full.parties.transaction-summary | Transaction Summary | Party & Vendor Reports | period, site, date_from, date_to, party | data nahi |
| full.operations.challan-register | Challan Register | Operations & Compliance | period, site, date_from, date_to | OK |
| full.operations.checking-status | Checking Status | Operations & Compliance | period, site, date_from, date_to | OK |
| full.operations.approval-workflow | Approval Workflow | Operations & Compliance | period, site, date_from, date_to | OK |
| full.operations.audit-trail | Audit Trail | Operations & Compliance | period, site, date_from, date_to | OK |
| full.operations.user-activity | User Activity | Operations & Compliance | period, site, date_from, date_to | OK |
| full.operations.data-quality | Data Quality | Operations & Compliance | period, site, date_from, date_to | OK |
| full.operations.document-aging | Document Aging | Operations & Compliance | period, site, date_from, date_to | OK |
| full.operations.exception-report | Exception Report | Operations & Compliance | period, site, date_from, date_to | OK |
| full.operations.compliance-checklist | Compliance Checklist | Operations & Compliance | period, site, date_from, date_to | OK |
| full.operations.kpi-dashboard | KPI Dashboard | Operations & Compliance | period, site, date_from, date_to | OK |
| full.operations.mismatch-report | Challan-Bill Mismatch | Operations & Compliance | period, site, date_from, date_to | OK |
| full.operations.summary-dashboard | Operations Summary | Operations & Compliance | period, site, date_from, date_to | OK |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Period | `period` | choice | — | Financial Year, Calendar Year, Quarter, This Month, Last 7 Days, Today | fy | — | From / To bharne par Period nahi bheja jata (website jaisa). |
| Site | `site` | one | sites | — | — | — | Khaali = All sites. |
| From | `date_from` | date | — | — | — | — | Khaali = website ka apna shuru. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Report → Tables (100 rows per page)

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.financial.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori).

### Pipeline
- `GET /api/owner-app/v1/reports/full.<report>`
- `GET /api/owner-app/v1/check/full.<report>`

## 8. Checklist
- [ ] Home / Aur reports par 'Full Reports (59)' sahi jagah (#80) aur sahi naam se.
- [ ] Report chunne ki list me 59 reports, website ke kram me; har ek website jaise figures ke saath khulti hai.
- [ ] Default filters se khulta hai; period line '2026-04-01 → 2026-12-13' dikhti hai.
- [ ] Filter 'Period' (`period`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Site' (`site`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Level 'Report' tap se khulta hai.
- [ ] Level 'Tables (100 rows per page)' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
