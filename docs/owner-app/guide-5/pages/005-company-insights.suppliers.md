# Concurrent Supplier Report

_App Phase 0 · Gold (reports & books) · Company Report aur Current Insights_

## 1. Kahan hai
Menu → Dashboard · `/dashboard` · website par: Company Insights → 'Concurrent Supplier Report' / 'Total Supplier Bills' card

## 2. Mission
Har supplier ka period ka hisaab: Bill Value, Paid, Period Status, aur ant tak ka Balance; supplier kholne par site-wise.

## 3. Intention
Dekhna ki kis supplier ka kitna maal aaya, kitna diya, aur ant me kis par kitna baaki / advance hai.

## 4. Screenshots
![website laptop](../shots/company-insights.suppliers-laptop.jpg)
![website phone](../shots/company-insights.suppliers-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/company-insights.suppliers.jpg)

## 5. Definitions
- **Kaise padhein** — Period Status = Paid − Bill (sirf is period ka). Balance till end = pehle ka balance + Period Status = party ledger ka closing. Grand Total dikhaye gaye suppliers ka jod hai (website ki screen khud jodti hai; pipeline wahi jod deta hai).
- **Bill Value** — Screen ka figure · ST7301: ₹77,88,078.02
- **Paid** — Screen ka figure · ST7301: ₹50,33,636.00
- **Period Status** — Screen ka figure · ST7301: −₹27,54,442.02
- **Balance till end** — Screen ka figure · ST7301: −₹27,54,442.02
- **Table: 87 suppliers** — Columns: #, Supplier, Type, Bill Value, Paid, Period Status, Balance till end, incl. earlier, Remark, Sites
- **Filter: From** — Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj).
- **Filter: To** — From ke saath hi bharein: dono ya koi nahi.
- **Filter: Suppliers** — Report ke apne suppliers (jawab ke 'choices' me).
- **Filter: Sites** — Report ki apni sites (jawab ke 'choices' me).
- **Filter: Search** — Popup ka apna search box.

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Suppliers: All Suppliers; Sites: All Sites
> Owner Home → 'Concurrent Supplier Report' kholta hai (pipeline `GET /api/owner-app/v1/reports/company-insights.suppliers`).
> Screen par: Bill Value = ₹77,88,078.02 · Paid = ₹50,33,636.00 · Period Status = −₹27,54,442.02 · Balance till end = −₹27,54,442.02
> Table '87 suppliers' ki pehli line: # 1, Supplier Ramesh Supplier p2s10306, Type supplier, Bill Value ₹0.00, Paid ₹190.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**87 suppliers** (ST7301, pehli 5 of 87 rows)

| # | Supplier | Type | Bill Value | Paid | Period Status |
|---|---|---|---|---|---|
| 1 | Ramesh Supplier p2s10306 | supplier | ₹0.00 | ₹190.00 | ₹190.00 |
| 2 | S1 Supplier | supplier | ₹27,948.55 | ₹500.00 | −₹27,448.55 |
| 3 | S1 Supplier 230741 | supplier | ₹4,562.00 | ₹180.00 | −₹4,382.00 |
| 4 | S1 Supplier Two 230741 | supplier | ₹100.00 | ₹0.00 | −₹100.00 |
| 5 | Supplier si52611 | supplier | ₹5,770.00 | ₹0.00 | −₹5,770.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| From | `date_from` | date | — | — | — | — | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
| To | `date_to` | date | — | — | — | — | From ke saath hi bharein: dono ya koi nahi. |
| Suppliers | `suppliers` | multi | — | — | — | — | Report ke apne suppliers (jawab ke 'choices' me). |
| Sites | `sites` | multi | — | — | — | — | Report ki apni sites (jawab ke 'choices' me). |
| Search | `q` | text | — | — | — | — | Popup ka apna search box. |

Drill-only (app khud bhejta hai): `open`, `offset`, `limit`

### Levels
Company (grand total) → Supplier → Site

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.simple_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Jis party ka ledger na ban sake uska naam 'not included in totals' line me. Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number.

### Pipeline
- `GET /api/owner-app/v1/reports/company-insights.suppliers`
- `GET /api/owner-app/v1/check/company-insights.suppliers`

## 8. Checklist
- [ ] Home / Aur reports par 'Concurrent Supplier Report' sahi jagah (#5) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Suppliers' (`suppliers`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`q`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (grand total)' tap se khulta hai.
- [ ] Level 'Supplier' tap se khulta hai.
- [ ] Level 'Site' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
