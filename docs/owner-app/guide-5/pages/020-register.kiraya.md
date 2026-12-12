# Kiraya Register

_App Phase 0 · Gold (reports & books) · Saare Register_

## 1. Kahan hai
Menu → Kiraya Register · `/kiraya-register` · website par: /kiraya-register → Istemal

## 2. Mission
Har kiraya istemal: machine / gaadi, meter, katauti, rakam, bill bana ya baaki.

## 3. Intention
Har kiraya istemal: machine / gaadi, meter, katauti, rakam, bill bana ya baaki.

## 4. Screenshots
![website laptop](../shots/register.kiraya-laptop.jpg)
![website phone](../shots/register.kiraya-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.kiraya.jpg)

## 5. Definitions
- **Kaise padhein** — Rakam = istemal − katauti.
- **Istemal** — 8 cancel · 7 Rejected (jod me nahi) · ST7301: 48
- **Rakam** — Screen ka figure · ST7301: ₹2,42,648.50
- **Bill baaki** — Screen ka figure · ST7301: ₹60,448.50
- **Bill bana** — Screen ka figure · ST7301: ₹1,82,200.00
- **Katauti** — Screen ka figure · ST7301: ₹33,101.50
- **Table: Kiraya Register (63)** — Columns: Date, KR No, Site, Kiraya party, Machine / gaadi, Meter, Istemal, Katauti, Rakam, Haal
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = is mahine ki 1 taarikh (website ka 'Is mahine').
- **Filter: To** — Khaali = aaj.
- **Filter: Individual** — Khaali = sab.
- **Filter: Bill** — Khaali = sab.
- **Filter: Search in rows** — The website's own search box for this table.

## 6. Example
> Test company ST7301 · period 01 Dec 2026 to 13 Dec 2026 · Sites: Sab; Individual: Sab; Bill: Sab
> Owner Home → 'Kiraya Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.kiraya`).
> Screen par: Istemal = 48 · Rakam = ₹2,42,648.50 · Bill baaki = ₹60,448.50 · Bill bana = ₹1,82,200.00 · Katauti = ₹33,101.50
> Table 'Kiraya Register (63)' ki pehli line: Date 2026-12-12, KR No KR00063/2026-27, Site S1 Site 230741, Kiraya party TEST Kiraya p2491876, Machine / gaadi TEST JCB
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Kiraya Register (63)** (ST7301, pehli 5 of 63 rows)

| Date | KR No | Site | Kiraya party | Machine / gaadi | Meter |
|---|---|---|---|---|---|
| 2026-12-12 | KR00063/2026-27 | S1 Site 230741 | TEST Kiraya p2491876 | TEST JCB | 10 → 13.5 (3.5) |
| 2026-12-12 | KR00062/2026-27 | S1 Site 230741 | TEST Kiraya p2491876 | TEST JCB | 10 → 13.5 (3.5) |
| 2026-12-12 | KR00061/2026-27 | S1 Site 230741 | TEST Kiraya p2491876 | TEST JCB | 10 → 13.5 (3.5) |
| 2026-12-08 | KR00022/2026-27 | TEST P13 Photo Site | TEST Kiraya p2492212 | UI JCB 432 | 10 → 16 (6) |
| 2026-12-08 | KR00021/2026-27 | S1 Site | TEST Kiraya p2492212 | UI JCB 432 | 10 → 16 (6) |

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
Company (tiles) → Istemal

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `operations.kiraya_register.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na ho to 'Is period me koi entry nahi.' Report check: tiles = website; Rakam = live entries ka jod; Bill bana + Bill baaki = Rakam; lines = website.

### Pipeline
- `GET /api/owner-app/v1/reports/register.kiraya`
- `GET /api/owner-app/v1/check/register.kiraya`

## 8. Checklist
- [ ] Home / Aur reports par 'Kiraya Register' sahi jagah (#20) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Dec 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Individual' (`party`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Bill' (`billed`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search in rows' (`q`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Istemal' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
