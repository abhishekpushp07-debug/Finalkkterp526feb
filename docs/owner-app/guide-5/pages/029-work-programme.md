# Work Programme

_App Phase 0 · Gold (reports & books) · Stock aur kaam_

## 1. Kahan hai
Work Programme → Overview · `/work-programme`

## 2. Mission
Ek site ke har kaam (stage) ki plan ki tarikhen, ab tak ka plan aur kaam, gap aur status.

## 3. Intention
Kaam samay par chal raha hai ya nahi.

## 4. Screenshots
![website laptop](../shots/work-programme-laptop.jpg)
![website phone](../shots/work-programme-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/work-programme.jpg)

## 5. Definitions
- **Kaise padhein** — Plan start / end = plan ke pehle aur aakhri mahine (WP start date se). Plan till now / Achieved = is mahine tak. Gap = Achieved − Plan.
- **Stages** — Screen ka figure · ST7301: 1
- **Completed** — Screen ka figure · ST7301: 0
- **In progress** — Screen ka figure · ST7301: 0
- **Not started** — Screen ka figure · ST7301: 1
- **Plan till now** — Screen ka figure · ST7301: 0.0
- **Achieved till now** — Screen ka figure · ST7301: 0.0
- **Gap** — Screen ka figure · ST7301: 0.0
- **Table: Stages (1)** — Columns: #, Stage, Plan start, Plan end, Plan till now %, Achieved %, Gap %, Status, On track?
- **Filter: Site** — Zaroori: ek site.

## 6. Example
> Test company ST7301 · period report ka apna period · Site: Lock Test Site
> Owner Home → 'Work Programme' kholta hai (pipeline `GET /api/owner-app/v1/reports/work-programme`?site=d4ba400d-26f2-4eac-9137-0e13b9629c50).
> Screen par: Stages = 1 · Completed = 0 · In progress = 0 · Not started = 1 · Plan till now = 0.0 · Achieved till now = 0.0
> Table 'Stages (1)' ki pehli line: # 0, Stage Unstaged, Plan start —, Plan end —, Plan till now % 0
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Stages (1)** (ST7301, pehli 1 of 1 rows)

| # | Stage | Plan start | Plan end | Plan till now % | Achieved % |
|---|---|---|---|---|---|
| 0 | Unstaged | — | — | 0 | 0 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Site | `site` | one | sites | — | — | Haan | Zaroori: ek site. |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Site → Stage

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `operations.work_programme.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Site na chuni ho to 'Site chuniye'. WP na bana ho to saaf likha aata hai.

### Pipeline
- `GET /api/owner-app/v1/reports/work-programme`
- `GET /api/owner-app/v1/check/work-programme`

## 8. Checklist
- [ ] Home / Aur reports par 'Work Programme' sahi jagah (#29) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'report ka apna period' dikhti hai.
- [ ] Filter 'Site' (`site`) website jaisa: same choices, same default, same result.
- [ ] Level 'Site' tap se khulta hai.
- [ ] Level 'Stage' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
