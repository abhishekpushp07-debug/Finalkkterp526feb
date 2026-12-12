# Labour Register

_App Phase 0 · Gold (reports & books) · Saare Register_

## 1. Kahan hai
Menu → Labour Register · `/labour-register` · website par: /labour-register → Entries

## 2. Mission
Thekedar ki har entry: haazri, kaam, rakam, bill bana ya baaki, checking.

## 3. Intention
Thekedar ki har entry: haazri, kaam, rakam, bill bana ya baaki, checking.

## 4. Screenshots
![website laptop](../shots/register.labour-laptop.jpg)
![website phone](../shots/register.labour-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.labour.jpg)

## 5. Definitions
- **Kaise padhein** — Kharcha payment par hota hai, entry par nahi (website jaisa).
- **Kul kaam ki rakam** — Screen ka figure · ST7301: ₹96,342.00
- **Bill baaki** — Screen ka figure · ST7301: ₹21,600.00
- **Bill bana** — Screen ka figure · ST7301: ₹74,742.00
- **Entries** — 427 cancel · 8 Rejected (jod me nahi) · ST7301: 148
- **Table: Labour Register (583)** — Columns: Date, LR No, Site, Contractor, Haazri, Kaam, Rakam, Haal, Kisne bhari
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = is mahine ki 1 taarikh (website ka 'Is mahine').
- **Filter: To** — Khaali = aaj.
- **Filter: Individual** — Khaali = sab.
- **Filter: Bill** — Khaali = sab. Tiles hamesha poore period ke (website jaisa).
- **Filter: Search in rows** — The website's own search box for this table.

## 6. Example
> Test company ST7301 · period 01 Dec 2026 to 13 Dec 2026 · Sites: Sab; Individual: Sab; Bill: Sab; Checking: Sab
> Owner Home → 'Labour Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.labour`).
> Screen par: Kul kaam ki rakam = ₹96,342.00 · Bill baaki = ₹21,600.00 · Bill bana = ₹74,742.00 · Entries = 148
> Table 'Labour Register (583)' ki pehli line: Date 2026-12-12, LR No LR00834/2026-27, Site S1 Site 230741, Contractor TEST Kiraya p2491876, Haazri JCB p2491876 2
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Labour Register (583)** (ST7301, pehli 5 of 100 rows)

| Date | LR No | Site | Contractor | Haazri | Kaam |
|---|---|---|---|---|---|
| 2026-12-12 | LR00834/2026-27 | S1 Site 230741 | TEST Kiraya p2491876 | JCB p2491876 2 | — |
| 2026-12-12 | LR00833/2026-27 | S1 Site 230741 | TEST Kiraya p2491876 | JCB p2491876 2 | — |
| 2026-12-12 | LR00832/2026-27 | S1 Site 230741 | TEST Kiraya p2491876 | JCB p2491876 2 | — |
| 2026-12-08 | LR00831/2026-27 | TEST P13 Photo Site | Ramesh hz24270 | — | Mistri hz24270 3 bag |
| 2026-12-08 | LR00830/2026-27 | S1 Site | TEST Thekedar T404DE4A2 | Beldar T404DE4A2 4 | — |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = aapki sab sites (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali = is mahine ki 1 taarikh (website ka 'Is mahine'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Individual | `party` | one | parties | — | — | — | Khaali = sab. |
| Bill | `billed` | choice | — | Bill baaki, Bill bana | — | — | Khaali = sab. Tiles hamesha poore period ke (website jaisa). |
| Checking | `checked` | choice | — | Unchecked, Checked, 2nd Opinion, Rejected | — | — |  |
| Search in rows | `q` | text | — | — | — | — | The website's own search box for this table. |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Company (tiles) → Entry

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `operations.labour_register.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na ho to 'Is period me koi entry nahi.' Report check: tiles = website; Rakam = live entries ka jod; Bill bana + Bill baaki = Rakam; lines = website.

### Pipeline
- `GET /api/owner-app/v1/reports/register.labour`
- `GET /api/owner-app/v1/check/register.labour`

## 8. Checklist
- [ ] Home / Aur reports par 'Labour Register' sahi jagah (#19) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Dec 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Individual' (`party`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Bill' (`billed`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Checking' (`checked`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search in rows' (`q`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
