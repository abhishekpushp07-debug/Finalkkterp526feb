# Site Cost

_App Phase 0 · Gold (reports & books) · Stock aur kaam_

## 1. Kahan hai
Home → Stock aur kaam · `/reports/site-cost`

## 2. Mission
Ek site ki kharid ka kharcha (bahar ke bills), closing stock ki keemat, fuel allocation aur net fuel litre.

## 3. Intention
Site par maal ka kharcha aur bacha stock.

## 4. Screenshots
![website laptop](../shots/site-cost-laptop.jpg)
![website phone](../shots/site-cost-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/site-cost.jpg)

## 5. Definitions
- **Kaise padhein** — Fuel allocation pehle se purchase cost me shaamil hai; dobara nahi judta.
- **External bill purchase cost** — Screen ka figure · ST7301: ₹2,84,540.00
- **Closing stock value** — Screen ka figure · ST7301: ₹115.42
- **Fuel allocation · already included** — Screen ka figure · ST7301: ₹0.00
- **Net fuel litres** — Screen ka figure · ST7301: 0
- **Filter: Site** — Zaroori. Website ki apni list: 25 naam, naam ke pehle akshar se search.
- **Filter: From** — Khaali = is saal ki 1 January (website jaisa).
- **Filter: To** — Khaali = aaj.

## 6. Example
> Test company ST7301 · period 01 Jan 2026 to 13 Dec 2026 · Site: Lock Test Site
> Owner Home → 'Site Cost' kholta hai (pipeline `GET /api/owner-app/v1/reports/site-cost`?site=d4ba400d-26f2-4eac-9137-0e13b9629c50).
> Screen par: External bill purchase cost = ₹2,84,540.00 · Closing stock value = ₹115.42 · Fuel allocation · already included = ₹0.00 · Net fuel litres = 0
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Site | `site` | one | site-cost-sites | — | — | Haan | Zaroori. Website ki apni list: 25 naam, naam ke pehle akshar se search. |
| From | `date_from` | date | — | — | — | — | Khaali = is saal ki 1 January (website jaisa). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |

### Levels
Site

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.site_cost.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Site na chuni ho to 'Select site'. Report check: chaaron tiles = website.

### Pipeline
- `GET /api/owner-app/v1/reports/site-cost`
- `GET /api/owner-app/v1/check/site-cost`

## 8. Checklist
- [ ] Home / Aur reports par 'Site Cost' sahi jagah (#28) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Jan 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Site' (`site`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Level 'Site' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
