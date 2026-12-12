# FD & BG Register

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Detailed Reports · `/reports/detailed` · website par: /reports/detailed → FD / BG

## 2. Mission
Website ki Detailed Reports → FD / BG: wahi entries, wahi jod.

## 3. Intention
Website ki Detailed Reports → FD / BG: wahi entries, wahi jod.

## 4. Screenshots
![website laptop](../shots/register.fd-bg-laptop.jpg)
![website phone](../shots/register.fd-bg-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.fd-bg.jpg)

## 5. Definitions
- **Kaise padhein** — Card wale tab: har entry ek line (nayi upar). Report-screen wale tab (Loans, FD / BG, Other Expenses): website ke tiles aur tables.
- **FD principal (funded)** — Screen ka figure · ST7301: ₹13,20,150.00
- **Active BG exposure** — Screen ka figure · ST7301: ₹2,06,910.00
- **FD under lien** — Screen ka figure · ST7301: ₹2,10,700.00
- **FD free** — Screen ka figure · ST7301: ₹11,09,750.00
- **FD funded** — Screen ka figure · ST7301: ₹13,23,550.00
- **FD released** — Screen ka figure · ST7301: ₹4,600.00
- **FD cash back** — Screen ka figure · ST7301: ₹4,662.00
- **FD interest** — Screen ka figure · ST7301: ₹62.00
- **FD loss** — Screen ka figure · ST7301: ₹0.00
- **BG charges** — Screen ka figure · ST7301: ₹14,488.60
- **GST on BG charges** — Screen ka figure · ST7301: ₹2,208.60
- **FD needs review** — Screen ka figure · ST7301: 0
- **Table: Fixed deposits (122)** — Columns: FD no., Site, Bank, Start, Maturity, Days left, Basis, Principal, Opening, Funded, Released, Remaining, Under lien, Free, Cash back, Interest, Loss, Status
- **Table: Bank guarantees (84)** — Columns: BG no., Site, Issued, Expiry, BG amount, Active exposure, FD lien, Status
- **Table: FD releases / closures in the period (minus rows = reversals) (26)** — Columns: Date, FD no., Principal released, Interest, Loss, Cash received, Entry
- **Table: BG charges in the period (20)** — Columns: Date, BG no., Charge, Amount, GST, Total
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = is financial year ki 1 April (website ka 'This FY').
- **Filter: To** — Khaali = aaj.
- **Filter: Checking** — Khaali = sab (website ka 'all').
- **Filter: Type** — Khaali = FD + BG (All).
- **Filter: Status** — Khaali = sab.
- **Filter: Search** — Website ka apna search box (number, party, remarks).

## 6. Example
> Test company ST7301 · period 2026-04-01 → 2026-12-13
> Owner Home → 'FD & BG Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.fd-bg`).
> Screen par: FD principal (funded) = ₹13,20,150.00 · Active BG exposure = ₹2,06,910.00 · FD under lien = ₹2,10,700.00 · FD free = ₹11,09,750.00 · FD funded = ₹13,23,550.00 · FD released = ₹4,600.00
> Table 'Fixed deposits (122)' ki pehli line: FD no. S4T19358-FD, Site S1 Site, Bank S4T19358 Bank, Start 2026-11-21, Maturity 2027-11-21
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Fixed deposits (122)** (ST7301, pehli 5 of 100 rows)

| FD no. | Site | Bank | Start | Maturity | Days left |
|---|---|---|---|---|---|
| S4T19358-FD | S1 Site | S4T19358 Bank | 2026-11-21 | 2027-11-21 | 343 |
| S4T19478-FD | S1 Site | S4T19358 Bank | 2026-11-21 | 2027-11-21 | 343 |
| S4T47004-FD | S1 Site | S4T19358 Bank | 2026-11-22 | 2027-11-22 | 344 |
| S4T53717-FD | S1 Site | S4T19358 Bank | 2026-11-22 | 2027-11-22 | 344 |
| S4T53963-FD | S1 Site | S4T19358 Bank | 2026-11-22 | 2027-11-22 | 344 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = aapki sab sites (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali = is financial year ki 1 April (website ka 'This FY'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Checking | `checked` | choice | — | Checked, Unchecked | — | — | Khaali = sab (website ka 'all'). |
| Type | `instrument` | choice | — | FD + BG (All), Fixed Deposits only, Bank Guarantees only | — | — | Khaali = FD + BG (All). |
| Status | `statuses` | multi | — | Active, Matured, Closed, Expired, Encashed | — | — | Khaali = sab. |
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
- `GET /api/owner-app/v1/reports/register.fd-bg`
- `GET /api/owner-app/v1/check/register.fd-bg`

## 8. Checklist
- [ ] Home / Aur reports par 'FD & BG Register' sahi jagah (#73) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '2026-04-01 → 2026-12-13' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Checking' (`checked`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Type' (`instrument`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Status' (`statuses`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`keyword`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount from' (`amount_min`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount up to' (`amount_max`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
