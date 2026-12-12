# Concurrent Site Report

_App Phase 0 · Gold (reports & books) · Company Report aur Current Insights_

## 1. Kahan hai
Menu → Dashboard · `/dashboard` · website par: Company Insights → 'Concurrent Site Report (Site-wise)' card

## 2. Mission
Har site par kaam kar rahe suppliers ka hisaab: site ka total aur us ke andar har supplier.

## 3. Intention
Site ke hisaab se dekhna ki kis supplier par kitna baaki hai.

## 4. Screenshots
![website laptop](../shots/company-insights.site-suppliers-laptop.jpg)
![website phone](../shots/company-insights.site-suppliers-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/company-insights.site-suppliers.jpg)

## 5. Definitions
- **Kaise padhein** — Site ka total us site ke suppliers ka jod; Grand Total sites ka jod (website ki screen khud jodti hai). Transfer bill isme nahi.
- **Bill Value** — Screen ka figure · ST7301: ₹77,88,078.02
- **Paid** — Screen ka figure · ST7301: ₹50,33,636.00
- **Period Status** — Screen ka figure · ST7301: −₹27,54,442.02
- **Balance till end** — Screen ka figure · ST7301: −₹27,54,442.02
- **Table: 5 sites** — Columns: #, Site, Type, Bill Value, Paid, Period Status, Balance till end, incl. earlier, Remark, Suppliers
- **Filter: From** — Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj).
- **Filter: To** — From ke saath hi bharein: dono ya koi nahi.
- **Filter: Suppliers** — Report ke apne suppliers.
- **Filter: Sites** — Report ki apni sites.
- **Filter: Search** — Popup ka apna search box.

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Suppliers: All Suppliers; Sites: All Sites
> Owner Home → 'Concurrent Site Report' kholta hai (pipeline `GET /api/owner-app/v1/reports/company-insights.site-suppliers`).
> Screen par: Bill Value = ₹77,88,078.02 · Paid = ₹50,33,636.00 · Period Status = −₹27,54,442.02 · Balance till end = −₹27,54,442.02
> Table '5 sites' ki pehli line: # 1, Site S1 Site, Type —, Bill Value ₹77,59,556.02, Paid ₹50,33,456.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**5 sites** (ST7301, pehli 5 of 5 rows)

| # | Site | Type | Bill Value | Paid | Period Status |
|---|---|---|---|---|---|
| 1 | S1 Site | — | ₹77,59,556.02 | ₹50,33,456.00 | −₹27,26,100.02 |
| 2 | S1 Site 230741 | — | ₹20,722.00 | ₹180.00 | −₹20,542.00 |
| 3 | TEST P13 Photo Site | — | ₹1,800.00 | ₹0.00 | −₹1,800.00 |
| 4 | TEST P14 Archive Site | — | ₹5,900.00 | ₹0.00 | −₹5,900.00 |
| 5 | TEST P14 Screen Site | — | ₹100.00 | ₹0.00 | −₹100.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| From | `date_from` | date | — | — | — | — | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
| To | `date_to` | date | — | — | — | — | From ke saath hi bharein: dono ya koi nahi. |
| Suppliers | `suppliers` | multi | — | — | — | — | Report ke apne suppliers. |
| Sites | `sites` | multi | — | — | — | — | Report ki apni sites. |
| Search | `q` | text | — | — | — | — | Popup ka apna search box. |

Drill-only (app khud bhejta hai): `open`, `offset`, `limit`

### Levels
Company (grand total) → Site → Supplier

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.simple_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number.

### Pipeline
- `GET /api/owner-app/v1/reports/company-insights.site-suppliers`
- `GET /api/owner-app/v1/check/company-insights.site-suppliers`

## 8. Checklist
- [ ] Home / Aur reports par 'Concurrent Site Report' sahi jagah (#7) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Suppliers' (`suppliers`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`q`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (grand total)' tap se khulta hai.
- [ ] Level 'Site' tap se khulta hai.
- [ ] Level 'Supplier' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
