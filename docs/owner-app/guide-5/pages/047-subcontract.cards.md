# Subcontract cards

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Labour Register · `/labour-register` · website par: /labour-register?tab=subcontract

## 2. Mission
Ek site ke Works aur har subcontract ka card: subcontractor, rates (aaj ka rate, kab se), ab tak kaam / haazri, plan %; rakam dekhne walon ko Fixed, kimat aur bills bhi.

## 3. Intention
Kis Work par kaun kis rate par kaam kar raha hai.

## 4. Screenshots
![website laptop](../shots/subcontract.cards-laptop.jpg)
![website phone](../shots/subcontract.cards-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/subcontract.cards.jpg)

## 5. Definitions
- **Kaise padhein** — Rakam ka haq website jaisa: Owner, Super Admin, bill banane wale.
- **Works** — Screen ka figure · ST7301: 1
- **Subcontracts** — 0 chalu · 0 band · ST7301: 0
- **Subcontractors** — Screen ka figure · ST7301: 0
- **Table: Works** — Columns: Work, Plan matra, Unit, Status, Subcontracts
- **Filter: Site** — Zaroori. Website par bhi pehle site chunte hain.

## 6. Example
> Test company ST7301 · period report ka apna period · Site: Lock Test Site
> Owner Home → 'Subcontract cards' kholta hai (pipeline `GET /api/owner-app/v1/reports/subcontract.cards`?site=d4ba400d-26f2-4eac-9137-0e13b9629c50).
> Screen par: Works = 1 · Subcontracts = 0 · Subcontractors = 0
> Table 'Works' ki pehli line: Work TEST SW 1st Floor, Plan matra 4500.0, Unit bag, Status Chalu, Subcontracts 0
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Works** (ST7301, pehli 1 of 1 rows)

| Work | Plan matra | Unit | Status | Subcontracts |
|---|---|---|---|---|
| TEST SW 1st Floor | 4500.0 | bag | Chalu | 0 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Site | `site` | one | sites | — | — | Haan | Zaroori. Website par bhi pehle site chunte hain. |

### Levels
Site → Subcontract

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `operations.labour_register.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Site na chuni ho to 'Select site'.

### Pipeline
- `GET /api/owner-app/v1/reports/subcontract.cards`
- `GET /api/owner-app/v1/check/subcontract.cards`

## 8. Checklist
- [ ] Home / Aur reports par 'Subcontract cards' sahi jagah (#47) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'report ka apna period' dikhti hai.
- [ ] Filter 'Site' (`site`) website jaisa: same choices, same default, same result.
- [ ] Level 'Site' tap se khulta hai.
- [ ] Level 'Subcontract' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
