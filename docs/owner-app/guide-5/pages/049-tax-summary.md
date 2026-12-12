# Tax Summary (GST + TDS)

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Full Reports (60) · `/reports/advanced` · website par: /reports/advanced → Financial → Tax Summary

## 2. Mission
Kharid par GST (bill-wise), party ke bill par kata / jama / baaki Individual TDS, Salary TDS (kata / jama / baaki), aur Govt receipt par kate TDS / GST / other jo wapas lene hain.

## 3. Intention
GST aur TDS ka poora haal ek panne par.

## 4. Screenshots
![website laptop](../shots/tax-summary-laptop.jpg)
![website phone](../shots/tax-summary-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/tax-summary.jpg)

## 5. Definitions
- **Kaise padhein** — Teen cheezein alag hain aur kabhi netted nahi: (1) kharid ka GST — document ka tax, (2) Individual / Salary TDS — hamari Govt ko dendaari, (3) Govt receipt ki katauti — hamara lena. 'Needs review' = jin sources ki history adhoori hai; unka jod andaze se nahi lagta. Yeh GST return ya filing ka certificate nahi hai (website ki apni line).
- **GST on purchases** — Screen ka figure · ST7301: ₹3,88,339.02
- **Taxable purchases** — Screen ka figure · ST7301: ₹1,07,52,007.67
- **Purchase bills** — Screen ka figure · ST7301: 563
- **Individual TDS withheld on bills** — Screen ka figure · ST7301: ₹3,521.00
- **Individual TDS deposited** — Screen ka figure · ST7301: ₹2,320.00
- **Individual TDS still to deposit** — Screen ka figure · ST7301: ₹1,201.00
- **Opening Individual TDS due** — Screen ka figure · ST7301: ₹0.00
- **Salary TDS cut on slips** — Screen ka figure · ST7301: ₹1,43,150.20
- **Salary TDS deposited** — Screen ka figure · ST7301: ₹26,730.00
- **Salary TDS still to deposit** — Screen ka figure · ST7301: ₹1,16,420.20
- **Opening Salary TDS due** — Screen ka figure · ST7301: ₹0.00
- **Govt TDS to recover** — Screen ka figure · ST7301: ₹100.00
- **Table: GST on purchase bills (563)** — Columns: Bill no., Date, Party, Site, Taxable, GST, Bill total, Basis
- **Table: Party withholding / remittance / retention events (49)** — Columns: Date, Bill no., Event, Amount, Cash effect
- **Table: Govt receipt deductions & settlements (99)** — Columns: Date, Receipt no., Site, Event, Part, Reference, Gross, Cash, Revenue, Expensed, Entry
- **Filter: Period** — Tareekh likhne par period nahi lagta (website jaisa).
- **Filter: From** — Khaali + To bhara = shuru se.
- **Filter: To** — Khaali + From bhara = aaj tak.

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Period: Financial Year
> Owner Home → 'Tax Summary (GST + TDS)' kholta hai (pipeline `GET /api/owner-app/v1/reports/tax-summary`).
> Screen par: GST on purchases = ₹3,88,339.02 · Taxable purchases = ₹1,07,52,007.67 · Purchase bills = 563 · Individual TDS withheld on bills = ₹3,521.00 · Individual TDS deposited = ₹2,320.00 · Individual TDS still to deposit = ₹1,201.00
> Table 'GST on purchase bills (563)' ki pehli line: Bill no. BILL00581/2026-27, Date 2026-12-12, Party TEST Architect p2595290, Site S1 Site 230741, Taxable ₹1,000.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**GST on purchase bills (563)** (ST7301, pehli 5 of 100 rows)

| Bill no. | Date | Party | Site | Taxable | GST |
|---|---|---|---|---|---|
| BILL00581/2026-27 | 2026-12-12 | TEST Architect p2595290 | S1 Site 230741 | ₹1,000.00 | ₹180.00 |
| BILL00580/2026-27 | 2026-12-12 | TEST Architect p2595290 | S1 Site 230741 | ₹1,000.00 | ₹180.00 |
| BILL00579/2026-27 | 2026-12-12 | TEST Architect p2595290 | S1 Site 230741 | ₹1,000.00 | ₹180.00 |
| BILL00549/2026-27 | 2026-12-08 | TEST P2 Challan Supplier | TEST P14 Archive Site | ₹60.00 | ₹0.00 |
| BILL00548/2026-27 | 2026-12-08 | TEST P2 Challan Supplier | TEST P14 Archive Site | ₹40.00 | ₹0.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Period | `period` | choice | — | Financial Year, Calendar Year, Quarter, This Month, Last 7 Days, Today | fy | — | Tareekh likhne par period nahi lagta (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali + To bhara = shuru se. |
| To | `date_to` | date | — | — | — | — | Khaali + From bhara = aaj tak. |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Company (tiles) → Purchase bill / tax event / Govt receipt event

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.financial.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Khaali period me tiles 0 aur tables khaali. Report check: tiles = website; GST on purchases = bills ka jod; har table ki ginti = website.

### Pipeline
- `GET /api/owner-app/v1/reports/tax-summary`
- `GET /api/owner-app/v1/check/tax-summary`

## 8. Checklist
- [ ] Home / Aur reports par 'Tax Summary (GST + TDS)' sahi jagah (#49) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Period' (`period`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Purchase bill / tax event / Govt receipt event' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
