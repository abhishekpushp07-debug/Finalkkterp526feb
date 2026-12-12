# Concurrent Party (Except Suppliers)

_App Phase 0 · Gold (reports & books) · Company Report aur Current Insights_

## 1. Kahan hai
Menu → Dashboard · `/dashboard` · website par: Company Insights → 'Concurrent Party (Except Suppliers)' card

## 2. Mission
Supplier ke alawa har party (staff, lender, contractor ...) ka period ka hisaab, type ke hisaab se.

## 3. Intention
Dekhna ki staff, lender, contractor me kis ka kitna bana, kitna diya gaya aur kitna baaki hai.

## 4. Screenshots
![website laptop](../shots/company-insights.parties-laptop.jpg)
![website phone](../shots/company-insights.parties-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/company-insights.parties.jpg)

## 5. Definitions
- **Kaise padhein** — Lender: loan principal + interest vs repayments. Staff: salary earned vs salary paid + advance. Type ka total us ke Individuals ka jod; Grand Total types ka jod (website ki screen khud jodti hai).
- **Bill Value** — Screen ka figure · ST7301: ₹1,64,27,965.57
- **Paid** — Screen ka figure · ST7301: ₹20,08,770.58
- **Period Status** — Screen ka figure · ST7301: −₹1,44,19,194.99
- **Balance till end** — Screen ka figure · ST7301: −₹1,44,19,194.99
- **Table: Party types** — Columns: Party Type, Individuals, Bill Value, Paid, Period Status, Balance till end, incl. earlier, Remark
- **Table: 574 individuals** — Columns: #, Individual, Type, Bill Value, Paid, Period Status, Balance till end, incl. earlier, Remark, Sites
- **Filter: From** — Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj).
- **Filter: To** — From ke saath hi bharein: dono ya koi nahi.
- **Filter: Party Types** — Report ke apne types (supplier ko chhod kar).
- **Filter: Individuals** — Chune hue types ke Individuals.
- **Filter: Sites** — Report ki apni sites.
- **Filter: Search** — Popup ka apna search box.

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Party Types: All Party Types; Individuals: All Individuals; Sites: All Sites
> Owner Home → 'Concurrent Party (Except Suppliers)' kholta hai (pipeline `GET /api/owner-app/v1/reports/company-insights.parties`).
> Screen par: Bill Value = ₹1,64,27,965.57 · Paid = ₹20,08,770.58 · Period Status = −₹1,44,19,194.99 · Balance till end = −₹1,44,19,194.99
> Table 'Party types' ki pehli line: Party Type government, Individuals 1, Bill Value ₹3,067.00, Paid ₹45,784.00, Period Status ₹42,717.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Party types** (ST7301, pehli 5 of 10 rows)

| Party Type | Individuals | Bill Value | Paid | Period Status | Balance till end |
|---|---|---|---|---|---|
| government | 1 | ₹3,067.00 | ₹45,784.00 | ₹42,717.00 | ₹42,717.00 |
| labour contractor | 93 | ₹4,08,564.66 | ₹7,45,793.00 | ₹3,37,228.34 | ₹3,37,228.34 |
| lender | 13 | ₹11,790.00 | ₹2,508.00 | −₹9,282.00 | −₹9,282.00 |
| staff | 442 | ₹1,30,84,534.91 | ₹12,08,826.08 | −₹1,18,75,708.83 | −₹1,18,75,708.83 |
| subcontractor | 1 | ₹4,012.00 | ₹323.50 | −₹3,688.50 | −₹3,688.50 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| From | `date_from` | date | — | — | — | — | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
| To | `date_to` | date | — | — | — | — | From ke saath hi bharein: dono ya koi nahi. |
| Party Types | `party_types` | multi | — | — | — | — | Report ke apne types (supplier ko chhod kar). |
| Individuals | `individuals` | multi | — | — | — | — | Chune hue types ke Individuals. |
| Sites | `sites` | multi | — | — | — | — | Report ki apni sites. |
| Search | `q` | text | — | — | — | — | Popup ka apna search box. |

Drill-only (app khud bhejta hai): `open`, `types_out`, `offset`, `limit`

### Levels
Company (grand total) → Individual type → Individual → Site

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.simple_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Ledger error wale Individual ke naam ke saath 'Ledger error' likha aata hai. Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number.

### Pipeline
- `GET /api/owner-app/v1/reports/company-insights.parties`
- `GET /api/owner-app/v1/check/company-insights.parties`

## 8. Checklist
- [ ] Home / Aur reports par 'Concurrent Party (Except Suppliers)' sahi jagah (#6) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Party Types' (`party_types`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Individuals' (`individuals`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`q`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (grand total)' tap se khulta hai.
- [ ] Level 'Individual type' tap se khulta hai.
- [ ] Level 'Individual' tap se khulta hai.
- [ ] Level 'Site' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
