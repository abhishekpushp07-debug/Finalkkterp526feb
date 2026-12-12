# Fee Register

_App Phase 0 · Gold (reports & books) · Saare Register_

## 1. Kahan hai
Menu → Fee Register · `/fee-register` · website par: /fee-register → Entries

## 2. Mission
Consultant / architect ka har fee bill: fees, GST, kul, TDS katega.

## 3. Intention
Consultant / architect ka har fee bill: fees, GST, kul, TDS katega.

## 4. Screenshots
![website laptop](../shots/register.fee-laptop.jpg)
![website phone](../shots/register.fee-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.fee.jpg)

## 5. Definitions
- **Kaise padhein** — Rejected bill jod me nahi (website jaisa).
- **Entries** — Screen ka figure · ST7301: 20
- **Fees** — Screen ka figure · ST7301: ₹3,21,500.00
- **GST** — Screen ka figure · ST7301: ₹46,260.00
- **Kul (dena hai)** — Screen ka figure · ST7301: ₹3,67,760.00
- **TDS katega** — Screen ka figure · ST7301: ₹25,140.00
- **Table: Fee Register (20)** — Columns: Date, Bill, Site, Consultant, Kaam / stage / visit, Unka bill no, Fees, GST, Kul, TDS katega, Haal
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = is mahine ki 1 taarikh (website ka 'Is mahine').
- **Filter: To** — Khaali = aaj.
- **Filter: Individual** — Khaali = sab.
- **Filter: Search in rows** — The website's own search box for this table.

## 6. Example
> Test company ST7301 · period 01 Dec 2026 to 13 Dec 2026 · Sites: Sab; Individual: Sab
> Owner Home → 'Fee Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.fee`).
> Screen par: Entries = 20 · Fees = ₹3,21,500.00 · GST = ₹46,260.00 · Kul (dena hai) = ₹3,67,760.00 · TDS katega = ₹25,140.00
> Table 'Fee Register (20)' ki pehli line: Date 2026-12-12, Bill BILL00581/2026-27, Site S1 Site 230741, Consultant TEST Architect p2595290, Kaam / stage / visit TEST dec12c visit
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Fee Register (20)** (ST7301, pehli 5 of 20 rows)

| Date | Bill | Site | Consultant | Kaam / stage / visit | Unka bill no |
|---|---|---|---|---|---|
| 2026-12-12 | BILL00581/2026-27 | S1 Site 230741 | TEST Architect p2595290 | TEST dec12c visit | — |
| 2026-12-12 | BILL00580/2026-27 | S1 Site 230741 | TEST Architect p2595290 | TEST dec12c visit | — |
| 2026-12-12 | BILL00579/2026-27 | S1 Site 230741 | TEST Architect p2595290 | TEST dec12c visit | — |
| 2026-12-08 | BILL00500/2026-27 | S1 Site | TEST Architect p2595290 | TEST UI t1i434 site visit | UI/434 |
| 2026-12-07 | BILL00567/2026-27 | TEST P13 Photo Site | TEST Architect p2595290 | TEST t1i434-29412 visit 1b | T1/NEW |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = aapki sab sites (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali = is mahine ki 1 taarikh (website ka 'Is mahine'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Individual | `party` | one | parties | — | — | — | Khaali = sab. |
| Search in rows | `q` | text | — | — | — | — | The website's own search box for this table. |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Company (tiles) → Fee bill

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `operations.fee_register.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Report check: tiles = website; Kul aur Fees = bills ka jod; lines = website.

### Pipeline
- `GET /api/owner-app/v1/reports/register.fee`
- `GET /api/owner-app/v1/check/register.fee`

## 8. Checklist
- [ ] Home / Aur reports par 'Fee Register' sahi jagah (#22) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Dec 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Individual' (`party`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search in rows' (`q`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Fee bill' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
