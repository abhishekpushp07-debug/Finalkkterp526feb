# TDS Register

_App Phase 0 · Gold (reports & books) · Saare Register_

## 1. Kahan hai
Audit → TDS Register · `/reports/tds-register`

## 2. Mission
Quarter-wise, individual-wise TDS: Individual TDS (jo hum party ke paise se kaatte hain — bill par, payment par, salary slip par), kitna jama hua, kitna Govt ko dena baaki; aur Govt TDS (jo Govt hamari receipts se kaatta hai, 26AS ke liye).

## 3. Intention
26Q / 24Q bharne se pehle aur roz dekhna ki kiska kitna TDS kata aur Govt ko kitna dena baaki hai.

## 4. Screenshots
![website laptop](../shots/tds-register-laptop.jpg)
![website phone](../shots/tds-register-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/tds-register.jpg)

## 5. Definitions
- **Kaise padhein** — To deposit = Before this period + cut − deposited. Individual TDS cut = From bills + From payments + From salary. Upar ke tiles 'All individuals' ki lines ka jod hain. Payment par kata Individual TDS usi din jama hota hai, isliye woh kabhi baaki nahi rehta. Govt TDS hamara lena hai (26AS), dena nahi. Site chunne par sirf us site ki lines.
- **Individual TDS cut** — Bills ₹2,601.00 · Payments ₹61,337.00 · Salary ₹1,31,150.20 · ST7301: ₹1,95,088.20
- **Individual TDS deposited** — Govt me jama, is period me · ST7301: ₹90,301.00
- **Individual TDS to deposit** — Pehle ka ₹12,000.00 bhi shamil · ST7301: ₹1,16,787.20
- **Individuals** — 52 ka PAN nahi / galat · ST7301: 261
- **Govt TDS** — 35 receipt · gross ₹83,200.00 · ST7301: ₹1,690.00
- **All individuals** — Screen ka figure · ST7301: 281
- **From bills** — Screen ka figure · ST7301: 31
- **From payments** — Screen ka figure · ST7301: 530
- **Salary TDS** — Screen ka figure · ST7301: 184
- **Govt TDS** — Screen ka figure · ST7301: 35
- **Table: All individuals (281)** — Columns: Individual, Type, PAN, Entries, Paid / credited, From bills, From payments, From salary, Individual TDS cut, Before this period, Deposited, To deposit
- **Filter: Financial year** — Jaise 2026-27. Khaali = chalu financial year. Chunne ke liye `applied.choices.fy` (chalu saal + pichhle 5).
- **Filter: Quarter** — Khaali = aaj ka quarter (website jaisa). FY = poora saal.
- **Filter: Sites** — Koi site na chuno = sab sites.
- **Filter: Tab** — Website ke paanch tab.
- **Filter: Search in table** — Website ki table ka apna search box; footer sirf mili hui lines ka jod hota hai (website jaisa).

## 6. Example
> Test company ST7301 · period Q3 · Oct–Dec · FY 2026-27 · Financial year: FY 2026-27; Quarter: Q3 · Oct–Dec; Sites: Sab sites
> Owner Home → 'TDS Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/tds-register`).
> Screen par: Individual TDS cut = ₹1,95,088.20 · Individual TDS deposited = ₹90,301.00 · Individual TDS to deposit = ₹1,16,787.20 · Individuals = 261 · Govt TDS = ₹1,690.00 · All individuals = 281
> Table 'All individuals (281)' ki pehli line: Individual TEST P10 TDS Supplier, Type Supplier, PAN AAAPT1010T, Entries 32, Paid / credited ₹1,44,000.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**All individuals (281)** (ST7301, pehli 5 of 100 rows)

| Individual | Type | PAN | Entries | Paid / credited | From bills |
|---|---|---|---|---|---|
| TEST P10 TDS Supplier | Supplier | AAAPT1010T | 32 | ₹1,44,000.00 | ₹2,585.00 |
| TEST P15 TDS Supplier | Supplier | PAN missing | 374 | ₹2,01,400.00 | ₹0.00 |
| TEST P19 Bechin 024506 | Supplier | PAN missing | 2 | ₹1,01,000.00 | ₹0.00 |
| TEST P19 Bechin 084231 | Supplier | PAN missing | 2 | ₹1,01,000.00 | ₹0.00 |
| TEST P19 Bechin 142113 | Supplier | PAN missing | 2 | ₹1,01,000.00 | ₹0.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Financial year | `fy` | text | — | — | — | — | Jaise 2026-27. Khaali = chalu financial year. Chunne ke liye `applied.choices.fy` (chalu saal + pichhle 5). |
| Quarter | `quarter` | choice | — | Q1 · Apr–Jun, Q2 · Jul–Sep, Q3 · Oct–Dec, Q4 · Jan–Mar, Whole year | — | — | Khaali = aaj ka quarter (website jaisa). FY = poora saal. |
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = sab sites. |
| Tab | `tab` | choice | — | All individuals, From bills, From payments, Salary TDS, Govt TDS | individuals | — | Website ke paanch tab. |
| Search in table | `q` | text | — | — | — | — | Website ki table ka apna search box; footer sirf mili hui lines ka jod hota hai (website jaisa). |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Company (tiles) → Tab → Individual / bill / payment / slip / receipt

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.financial.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kisi tab me kuch na ho to us tab ki apni saaf line. Galat saal par 'Financial year: likho jaise 2026-27'. Report check: tiles = website; All individuals ka jod = tiles; cut = bills + payments + salary; to deposit = before + cut − deposited.

### Pipeline
- `GET /api/owner-app/v1/reports/tds-register`
- `GET /api/owner-app/v1/check/tds-register`

## 8. Checklist
- [ ] Home / Aur reports par 'TDS Register' sahi jagah (#23) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'Q3 · Oct–Dec · FY 2026-27' dikhti hai.
- [ ] Filter 'Financial year' (`fy`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Quarter' (`quarter`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Tab' (`tab`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search in table' (`q`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Tab' tap se khulta hai.
- [ ] Level 'Individual / bill / payment / slip / receipt' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
