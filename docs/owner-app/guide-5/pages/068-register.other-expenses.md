# Other Expenses (Total Expense)

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Detailed Reports · `/reports/detailed` · website par: /reports/detailed → Other Expenses

## 2. Mission
Website ki Detailed Reports → Other Expenses: wahi entries, wahi jod.

## 3. Intention
Website ki Detailed Reports → Other Expenses: wahi entries, wahi jod.

## 4. Screenshots
![website laptop](../shots/register.other-expenses-laptop.jpg)
![website phone](../shots/register.other-expenses-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.other-expenses.jpg)

## 5. Definitions
- **Kaise padhein** — Card wale tab: har entry ek line (nayi upar). Report-screen wale tab (Loans, FD / BG, Other Expenses): website ke tiles aur tables.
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
- **Table: Every cost entry (minus rows = reversals / corrections) (1911)** — Columns: Date, Ref / doc no., Cost type, Category, Party, Site, Amount, Checking
- **Table: By cost type (8)** — Columns: Cost type, Entries, Minus rows, Amount
- **Table: By site (original site) (7)** — Columns: Site, Bills, Independent payments, Daily kharch, Salary (earned), Wallet spend, P2 commission, BG charges, Govt deductions, FD loss, Loan interest, Entries, Total
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = is financial year ki 1 April (website ka 'This FY').
- **Filter: To** — Khaali = aaj.
- **Filter: Checking** — Khaali = sab (website ka 'all').
- **Filter: Expense types** — Khaali = sab.
- **Filter: Search** — Website ka apna search box (number, party, remarks).

## 6. Example
> Test company ST7301 · period 2026-04-01 → 2026-12-13
> Owner Home → 'Other Expenses (Total Expense)' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.other-expenses`).
> Screen par: Total cost = ₹98,46,776.20 · Bills = ₹77,84,163.02 · Independent payments = ₹7,97,420.50 · Salary (earned) = ₹11,68,956.08 · P2 commission = ₹7,290.00 · BG charges = ₹14,488.60
> Table 'Every cost entry (minus rows = reversals / corrections) (1911)' ki pehli line: Date 2026-07-21, Ref / doc no. CH00118/2026-27, Cost type Supplier challans / bills, Category Supplier challan, Party TEST P10 TDS Supplier
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Every cost entry (minus rows = reversals / corrections) (1911)** (ST7301, pehli 5 of 100 rows)

| Date | Ref / doc no. | Cost type | Category | Party | Site |
|---|---|---|---|---|---|
| 2026-07-21 | CH00118/2026-27 | Supplier challans / bills | Supplier challan | TEST P10 TDS Supplier | TEST P14 Archive Site |
| 2026-07-21 | CH00121/2026-27 | Supplier challans / bills | Supplier challan | TEST P10 TDS Supplier | TEST P14 Archive Site |
| 2026-07-21 | CH00124/2026-27 | Supplier challans / bills | Supplier challan | TEST P10 TDS Supplier | TEST P14 Archive Site |
| 2026-07-21 | CH00125/2026-27 | Supplier challans / bills | Supplier challan | TEST P10 TDS Supplier | TEST P14 Archive Site |
| 2026-07-21 | CH00130/2026-27 | Supplier challans / bills | Supplier challan | TEST P10 TDS Supplier | TEST P14 Screen Site |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = aapki sab sites (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali = is financial year ki 1 April (website ka 'This FY'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Checking | `checked` | choice | — | Checked, Unchecked | — | — | Khaali = sab (website ka 'all'). |
| Expense types | `expense_types` | multi | — | Bills, Independent payments, Daily Kharch, Salary (earned), Wallet / Roznamcha, P2 Commission, BG Charges, Govt deductions (+2) | — | — | Khaali = sab. |
| Search | `keyword` | text | — | — | — | — | Website ka apna search box (number, party, remarks). |
| Amount from | `amount_min` | number | — | — | — | — |  |
| Amount up to | `amount_max` | number | — | — | — | — |  |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Company (tiles) → Entry

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.detailed_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to 'Is filter me kuch nahi.'

### Pipeline
- `GET /api/owner-app/v1/reports/register.other-expenses`
- `GET /api/owner-app/v1/check/register.other-expenses`

## 8. Checklist
- [ ] Home / Aur reports par 'Other Expenses (Total Expense)' sahi jagah (#68) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '2026-04-01 → 2026-12-13' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Checking' (`checked`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Expense types' (`expense_types`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`keyword`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount from' (`amount_min`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount up to' (`amount_max`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
