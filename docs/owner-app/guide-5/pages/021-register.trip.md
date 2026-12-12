# Trip Register

_App Phase 0 · Gold (reports & books) · Saare Register_

## 1. Kahan hai
Menu → Trip Register · `/trip-register` · website par: /trip-register → Trips

## 2. Mission
Har trip: gaadi, kahan se kahan, bhaada, katauti, rakam, bill bana ya baaki.

## 3. Intention
Har trip: gaadi, kahan se kahan, bhaada, katauti, rakam, bill bana ya baaki.

## 4. Screenshots
![website laptop](../shots/register.trip-laptop.jpg)
![website phone](../shots/register.trip-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.trip.jpg)

## 5. Definitions
- **Kaise padhein** — Rakam = bhaada − katauti.
- **Trip** — 20 cancel (jod me nahi) · ST7301: 108
- **Rakam** — Screen ka figure · ST7301: ₹2,39,298.00
- **Bill baaki** — Screen ka figure · ST7301: ₹68,798.00
- **Bill bana** — Screen ka figure · ST7301: ₹1,70,500.00
- **Katauti** — Screen ka figure · ST7301: ₹32,802.00
- **Table: Trip Register (128)** — Columns: Date, TR No, Site, Transporter, Gaadi, Kahan se → kahan, Bhaada, Katauti, Rakam, Haal
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = is mahine ki 1 taarikh (website ka 'Is mahine').
- **Filter: To** — Khaali = aaj.
- **Filter: Individual** — Khaali = sab.
- **Filter: Bill** — Khaali = sab.
- **Filter: Search in rows** — The website's own search box for this table.

## 6. Example
> Test company ST7301 · period 01 Dec 2026 to 13 Dec 2026 · Sites: Sab; Individual: Sab; Bill: Sab
> Owner Home → 'Trip Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.trip`).
> Screen par: Trip = 108 · Rakam = ₹2,39,298.00 · Bill baaki = ₹68,798.00 · Bill bana = ₹1,70,500.00 · Katauti = ₹32,802.00
> Table 'Trip Register (128)' ki pehli line: Date 2026-12-12, TR No TR00128/2026-27, Site S1 Site 230741, Transporter TEST Transporter p2389479, Gaadi TEST DEC12C
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Trip Register (128)** (ST7301, pehli 5 of 100 rows)

| Date | TR No | Site | Transporter | Gaadi | Kahan se → kahan |
|---|---|---|---|---|---|
| 2026-12-12 | TR00128/2026-27 | S1 Site 230741 | TEST Transporter p2389479 | TEST DEC12C | — |
| 2026-12-12 | TR00127/2026-27 | S1 Site 230741 | TEST Transporter p2389479 | TEST DEC12C | — |
| 2026-12-12 | TR00126/2026-27 | S1 Site 230741 | TEST Transporter p2389479 | TEST DEC12C | — |
| 2026-12-12 | TR00125/2026-27 | S1 Site 230741 | TEST Transporter p2389479 | TEST DEC12C | — |
| 2026-12-08 | TR00082/2026-27 | S1 Site | TEST Transporter p2389741 | RJ09 CX 432 | — |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = aapki sab sites (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali = is mahine ki 1 taarikh (website ka 'Is mahine'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Individual | `party` | one | parties | — | — | — | Khaali = sab. |
| Bill | `billed` | choice | — | Bill baaki, Bill bana | — | — | Khaali = sab. |
| Search in rows | `q` | text | — | — | — | — | The website's own search box for this table. |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Company (tiles) → Trip

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `operations.trip_register.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na ho to 'Is period me koi entry nahi.' Report check: tiles = website; Rakam = live entries ka jod; Bill bana + Bill baaki = Rakam; lines = website.

### Pipeline
- `GET /api/owner-app/v1/reports/register.trip`
- `GET /api/owner-app/v1/check/register.trip`

## 8. Checklist
- [ ] Home / Aur reports par 'Trip Register' sahi jagah (#21) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Dec 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Individual' (`party`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Bill' (`billed`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search in rows' (`q`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Trip' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
