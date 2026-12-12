# Profit (Gross aur Net)

_App Phase 0 · Gold (reports & books) · Company Report aur Current Insights_

## 1. Kahan hai
Menu → Dashboard · `/dashboard` · website par: Company Insights → card par click

## 2. Mission
Card ke peeche ka popup: upar total, phir groups (site / party / staff / item ke hisaab se), aur group kholne par us ki entries.

## 3. Intention
Card ke number ko site, party aur entry tak todna.

## 4. Screenshots
![website laptop](../shots/company-insights.drill.profit_net-laptop.jpg)
![website phone](../shots/company-insights.drill.profit_net-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/company-insights.drill.profit_net.jpg)

## 5. Definitions
- **Kaise padhein** — Upar ke tiles popup ke apne total hain (search se nahi badalte). Har group ka subtotal us ki line me hai. 27 tarah ke card isi ek pate se khulte hain: Revenue (6), Cost (6), Profit (4), Payments (2), Dues by type, Salary, Finance (FD, BG, Interest), Analysis, Income (2), Material rates.
- **Net Profit** — Screen ka figure · ST7301: −₹95,63,679.25
- **Margin** — Screen ka figure · ST7301: -3378.2%
- **Table: 8 lines** — Columns: #, Name, Profit, Margin / line, Status, Rows
- **Filter: From** — Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj).
- **Filter: To** — From ke saath hi bharein: dono ya koi nahi.
- **Filter: Sites** — Popup ki apni site list (jawab ke 'choices' me aati hai).
- **Filter: Search** — Popup ka apna search box.

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Sites: All Sites
> Owner Home → 'Profit (Gross aur Net)' kholta hai (pipeline `GET /api/owner-app/v1/reports/company-insights.drill`?type=profit_net).
> Screen par: Net Profit = −₹95,63,679.25 · Margin = -3378.2%
> Table '8 lines' ki pehli line: # 1, Name OFFICE, Profit ₹1,32,427.00, Margin / line 89.7%, Status PROFIT
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**8 lines** (ST7301, pehli 5 of 8 rows)

| # | Name | Profit | Margin / line | Status | Rows |
|---|---|---|---|---|---|
| 1 | OFFICE | ₹1,32,427.00 | 89.7% | PROFIT | 1 |
| 2 | Lock Test Site | ₹80,158.58 | 93.0% | PROFIT | 1 |
| 3 | TEST P14 Screen Site | −₹100.00 | 0% | LOSS | 1 |
| 4 | TEST P13 Photo Site | −₹1,800.00 | 0% | LOSS | 1 |
| 5 | TEST P14 Archive Site | −₹5,900.00 | 0% | LOSS | 1 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| From | `date_from` | date | — | — | — | — | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
| To | `date_to` | date | — | — | — | — | From ke saath hi bharein: dono ya koi nahi. |
| Sites | `sites` | multi | — | — | — | — | Popup ki apni site list (jawab ke 'choices' me aati hai). |
| Search | `q` | text | — | — | — | — | Popup ka apna search box. |

Drill-only (app khud bhejta hai): `type`, `party_type`, `source_key`, `group`, `offset`, `limit`

### Levels
Popup totals → Group (site / party / item) → Entry

Report check: **Test company me data nahi (nothing_to_compare)**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.simple_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Galat card kind par saaf error. Loan ka schedule bahut lamba ho to website khud 409 deti hai: wahi line aati hai. Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number.

### Pipeline
- `GET /api/owner-app/v1/reports/company-insights.drill`
- `GET /api/owner-app/v1/check/company-insights.drill`

## 8. Checklist
- [ ] Home / Aur reports par 'Profit (Gross aur Net)' sahi jagah (#3) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`q`) website jaisa: same choices, same default, same result.
- [ ] Level 'Popup totals' tap se khulta hai.
- [ ] Level 'Group (site / party / item)' tap se khulta hai.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Report check: Test company me data nahi (nothing_to_compare).
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
