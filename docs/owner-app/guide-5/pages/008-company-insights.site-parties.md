# Concurrent Party Report (Site-wise)

_App Phase 0 · Gold (reports & books) · Company Report aur Current Insights_

## 1. Kahan hai
Menu → Dashboard · `/dashboard` · website par: Company Insights → 'Concurrent Party Report (Site-wise)' card

## 2. Mission
Har party (har type) ka period ka hisaab, aur us ke andar site-wise.

## 3. Intention
Ek hi list me saari parties: kis par kitna baaki, kis ke paas advance.

## 4. Screenshots
![website laptop](../shots/company-insights.site-parties-laptop.jpg)
![website phone](../shots/company-insights.site-parties-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/company-insights.site-parties.jpg)

## 5. Definitions
- **Kaise padhein** — Grand Total server ka apna number hai; search karne par dikhayi gayi parties ka jod (website jaisa).
- **Bill Value** — Screen ka figure · ST7301: ₹2,42,16,043.59
- **Paid** — Screen ka figure · ST7301: ₹70,42,406.58
- **Period Status** — Screen ka figure · ST7301: −₹1,71,73,637.01
- **Balance till end** — Screen ka figure · ST7301: −₹1,71,73,637.01
- **Table: 661 names** — Columns: #, Name, Type, Bill Value, Paid, Period Status, Balance till end, incl. earlier, Remark, Sites
- **Filter: From** — Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj).
- **Filter: To** — From ke saath hi bharein: dono ya koi nahi.
- **Filter: Sites** — Site filter server lagata hai.
- **Filter: Search** — Popup ka apna search box.

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Sites: All Sites
> Owner Home → 'Concurrent Party Report (Site-wise)' kholta hai (pipeline `GET /api/owner-app/v1/reports/company-insights.site-parties`).
> Screen par: Bill Value = ₹2,42,16,043.59 · Paid = ₹70,42,406.58 · Period Status = −₹1,71,73,637.01 · Balance till end = −₹1,71,73,637.01
> Table '661 names' ki pehli line: # 1, Name TEST Kiraya p2492212, Type test p24 kiraya, Bill Value ₹9,86,716.00, Paid ₹119.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**661 names** (ST7301, pehli 5 of 100 rows)

| # | Name | Type | Bill Value | Paid | Period Status |
|---|---|---|---|---|---|
| 1 | TEST Kiraya p2492212 | test p24 kiraya | ₹9,86,716.00 | ₹119.00 | −₹9,86,597.00 |
| 2 | TEST Kiraya p2491876 | test p24 kiraya | ₹7,17,440.00 | ₹0.00 | −₹7,17,440.00 |
| 3 | TEST Architect p2595290 | test p25 consultant | ₹5,60,820.00 | ₹0.00 | −₹5,60,820.00 |
| 4 | TEST BF E 191b3 | staff | ₹5,00,000.00 | ₹0.00 | −₹5,00,000.00 |
| 5 | TEST BF E 3b588 | staff | ₹5,00,000.00 | ₹0.00 | −₹5,00,000.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| From | `date_from` | date | — | — | — | — | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
| To | `date_to` | date | — | — | — | — | From ke saath hi bharein: dono ya koi nahi. |
| Sites | `sites` | multi | sites | — | — | — | Site filter server lagata hai. |
| Search | `q` | text | — | — | — | — | Popup ka apna search box. |

Drill-only (app khud bhejta hai): `open`, `types_out`, `offset`, `limit`

### Levels
Company (grand total) → Individual → Site

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.simple_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number.

### Pipeline
- `GET /api/owner-app/v1/reports/company-insights.site-parties`
- `GET /api/owner-app/v1/check/company-insights.site-parties`

## 8. Checklist
- [ ] Home / Aur reports par 'Concurrent Party Report (Site-wise)' sahi jagah (#8) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`q`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (grand total)' tap se khulta hai.
- [ ] Level 'Individual' tap se khulta hai.
- [ ] Level 'Site' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
