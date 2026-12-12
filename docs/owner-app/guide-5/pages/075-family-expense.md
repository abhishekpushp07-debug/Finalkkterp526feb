# Expense Reports (9)

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Expense Reports · `/reports/expenses` · website par: /reports/expenses → Total Expense Summary

## 2. Mission
Website ki 'Expense Reports (9)' screen ki har report phone par, wahi figures ke saath.

## 3. Intention
Website ki Total Expense Summary phone par: wahi tiles, wahi tables, wahi jod.

## 4. Screenshots
![website laptop](../shots/family-expense-laptop.jpg)
![website phone](../shots/family-expense-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/family-expense.jpg)

## 5. Definitions
- **Ek screen, kai reports** — App ek hi report screen banata hai; upar report chuno (id `expense.*`), phir wahi tiles / tables / footers draw karo jo pipeline bhejta hai. Har report ke apne filters neeche table me.
- **Kaise padhein** — Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa (rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.
- **Total cost** — Screen ka figure · ST7301: ₹98,46,776.20
- **Bills** — Screen ka figure · ST7301: ₹77,84,163.02
- **Independent payments** — Screen ka figure · ST7301: ₹7,97,420.50
- **Salary (earned)** — Screen ka figure · ST7301: ₹11,68,956.08
- **P2 commission** — Screen ka figure · ST7301: ₹7,290.00
- **BG charges** — Screen ka figure · ST7301: ₹14,488.60
- **Govt deductions** — Screen ka figure · ST7301: ₹8,130.00
- **Loan interest** — Screen ka figure · ST7301: ₹928.00
- **Cost entries** — Screen ka figure · ST7301: 1,911
- **Minus rows (corrections)** — Screen ka figure · ST7301: −₹79,66,160.07
- **Not yet checked** — Screen ka figure · ST7301: ₹96,41,463.20
- **Needs review** — Screen ka figure · ST7301: 0
- **Table: By cost type (8)** — Columns: Cost type, Entries, Minus rows, Amount
- **Table: By site (original site) (7)** — Columns: Site, Bills, Independent payments, Daily kharch, Salary (earned), Wallet spend, P2 commission, BG charges, Govt deductions, FD loss, Loan interest, Entries, Total
- **Table: Every cost entry (minus rows = reversals / corrections) (1911)** — Columns: Date, Ref / doc no., Cost type, Category, Party, Site, Amount, Checking
- **Filter: Sites** — Khaali = har site.
- **Filter: Categories** — Website ki Categories (naam), catalog se.
- **Filter: From** — Khaali = website ka apna shuru.
- **Filter: To** — Khaali = aaj.
- **Filter: Keyword** — Website ka Keyword dabba (server par dhoondhta hai).

## 6. Example
> Test company ST7301 · period All recorded history → 2026-12-13
> 9 reports · Report check OK 9
> Owner Home → 'Expense Reports (9)' kholta hai (pipeline `GET /api/owner-app/v1/reports/expense.summary`).
> Screen par: Total cost = ₹98,46,776.20 · Bills = ₹77,84,163.02 · Independent payments = ₹7,97,420.50 · Salary (earned) = ₹11,68,956.08 · P2 commission = ₹7,290.00 · BG charges = ₹14,488.60
> Table 'By cost type (8)' ki pehli line: Cost type Supplier challans / bills, Entries 687, Minus rows −₹77,51,882.07, Amount ₹77,84,163.02
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**By cost type (8)** (ST7301, pehli 5 of 8 rows)

| Cost type | Entries | Minus rows | Amount |
|---|---|---|---|
| Supplier challans / bills | 687 | −₹77,51,882.07 | ₹77,84,163.02 |
| Payments to other individuals | 353 | −₹48,798.50 | ₹7,97,420.50 |
| Salary (paid + TDS jama) | 585 | −₹1,40,052.50 | ₹11,68,956.08 |
| Staff advance (diya − wapsi) | 27 | −₹300.00 | ₹65,400.00 |
| P2 commission | 108 | −₹9,573.00 | ₹7,290.00 |

**Is family ki 9 reports** (ST7301, pehli 9 of 9 rows)

| App report id | Report | Section | Apne filters | ST7301 |
|---|---|---|---|---|
| expense.summary | Total Expense Summary | — | sites, categories, party, date_from, date_to, checked_status, amount_min, amount_max, keyword | OK |
| expense.by-site | Site-wise Comparison | — | sites, categories, party, date_from, date_to, checked_status, amount_min, amount_max, keyword | OK |
| expense.by-category | Category Breakdown | — | sites, categories, party, date_from, date_to, checked_status, amount_min, amount_max, keyword | OK |
| expense.monthly-trend | Monthly Trend | — | sites, categories, party, date_from, date_to, checked_status, amount_min, amount_max, keyword | OK |
| expense.cash-vs-accrual | Cash vs Accrual Split | — | sites, categories, party, date_from, date_to, checked_status, amount_min, amount_max, keyword | OK |
| expense.top-expenses | Top Expenses | — | sites, categories, party, date_from, date_to, checked_status, amount_min, amount_max, keyword | OK |
| expense.by-party | Party-wise Expense | — | sites, categories, party, date_from, date_to, checked_status, amount_min, amount_max, keyword | OK |
| expense.checking-status | Verification Status | — | sites, categories, party, date_from, date_to, checked_status, amount_min, amount_max, keyword | OK |
| expense.daily | Daily Report | — | sites, categories, party, date_from, date_to, checked_status, amount_min, amount_max, keyword | OK |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Khaali = har site. |
| Categories | `categories` | multi | — | — | — | — | Website ki Categories (naam), catalog se. |
| Party | `party` | one | parties | — | — | — |  |
| From | `date_from` | date | — | — | — | — | Khaali = website ka apna shuru. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Check Status | `checked_status` | choice | — | Checked, Unchecked | — | — |  |
| Amount Min | `amount_min` | number | — | — | — | — |  |
| Amount Max | `amount_max` | number | — | — | — | — |  |
| Keyword | `keyword` | text | — | — | — | — | Website ka Keyword dabba (server par dhoondhta hai). |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Report → Tables (100 rows per page)

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.expense_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori).

### Pipeline
- `GET /api/owner-app/v1/reports/expense.<report>`
- `GET /api/owner-app/v1/check/expense.<report>`

## 8. Checklist
- [ ] Home / Aur reports par 'Expense Reports (9)' sahi jagah (#75) aur sahi naam se.
- [ ] Report chunne ki list me 9 reports, website ke kram me; har ek website jaise figures ke saath khulti hai.
- [ ] Default filters se khulta hai; period line 'All recorded history → 2026-12-13' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Categories' (`categories`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Party' (`party`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Check Status' (`checked_status`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount Min' (`amount_min`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount Max' (`amount_max`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Keyword' (`keyword`) website jaisa: same choices, same default, same result.
- [ ] Level 'Report' tap se khulta hai.
- [ ] Level 'Tables (100 rows per page)' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
