# Checking

_App Phase 0 · Gold (reports & books) · Books aur hisaab_

## 1. Kahan hai
Menu → Checking · `/checking`

## 2. Mission
Kitni entries check hona baaki hain: kul ginti, 'All Pending' (unchecked) aur '2nd Opinion' (flagged) alag, type-wise ginti, aur list — sabse purani pehle.

## 3. Intention
Checking ka bojh dekhna: kya atka hai, kab se, kis site aur kis type ka.

## 4. Screenshots
![website laptop](../shots/checking-flow-laptop.jpg)
![website phone](../shots/checking-flow-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/checking-flow.jpg)

## 5. Definitions
- **Kaise padhein** — 'All Pending' me sirf unchecked; pehla Reject ya Flag hui entries sirf '2nd Opinion' me (doosra checker faisla karta hai). Ek type ki 500 se zyada entries waiting hon to sabse purani 500 hi aati hain aur upar line batati hai kitni aur baaki hain. List 50-50 karke (website jaisa). App se koi entry kholi, pass ya flag nahi hoti — woh sirf website par.
- **Filter: Module** — Khaali = All Modules. Jawab ke `applied.choices.module` me har type ke saath uski ginti bhi hai.
- **Filter: Sites** — Khaali = All Sites. Chunne ke liye `applied.choices.sites`: aapki sites + waiting entries ki sites.
- **Filter: Search ref no, party...** — Ref no, challan / vehicle no, party, site, remarks, 2nd Opinion reason.
- **Filter: Purani: check nahi hui** — Purani entries jo checking ka niyam aane se pehle ki hain.

## 6. Example
> Test company ST7301 · period report ka apna period
> Owner Home → 'Checking' kholta hai (pipeline `GET /api/owner-app/v1/reports/checking`).
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| All Pending / 2nd Opinion | `view` | choice | — | All Pending, 2nd Opinion | all | — |  |
| Module | `module` | one | modules | — | — | — | Khaali = All Modules. Jawab ke `applied.choices.module` me har type ke saath uski ginti bhi hai. |
| Sites | `sites` | multi | — | — | — | — | Khaali = All Sites. Chunne ke liye `applied.choices.sites`: aapki sites + waiting entries ki sites. |
| Search ref no, party... | `q` | text | — | — | — | — | Ref no, challan / vehicle no, party, site, remarks, 2nd Opinion reason. |
| From | `date_from` | date | — | — | — | — |  |
| To | `date_to` | date | — | — | — | — |  |
| Purani: check nahi hui | `legacy` | flag | — | — | — | — | Purani entries jo checking ka niyam aane se pehle ki hain. |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Company (ginti) → Module → Entry (list)

Report check: **—**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `workflow.checking.view`, `checking_view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na ho to 'No unchecked entries pending verification.' / 'No entries need 2nd opinion right now.' Report check: Unchecked ki ginti, All Pending, 2nd Opinion aur type-wise ginti = website.

### Pipeline
- `GET /api/owner-app/v1/reports/checking`
- `GET /api/owner-app/v1/check/checking`

## 8. Checklist
- [ ] Home / Aur reports par 'Checking' sahi jagah (#35) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'report ka apna period' dikhti hai.
- [ ] Filter 'All Pending / 2nd Opinion' (`view`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Module' (`module`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search ref no, party...' (`q`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Purani: check nahi hui' (`legacy`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (ginti)' tap se khulta hai.
- [ ] Level 'Module' tap se khulta hai.
- [ ] Level 'Entry (list)' tap se khulta hai.
- [ ] Report check: —.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
