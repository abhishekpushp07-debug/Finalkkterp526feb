# Total Party Dues

_App Phase 0 · Gold (reports & books) · Company Report aur Current Insights_

## 1. Kahan hai
Menu → Dashboard · `/dashboard` · website par: Company Insights → card 'Total Dues (All Party Types)'

## 2. Mission
Har party ka apna ledger, shuru se aaj tak: kis ko kitna dena baaki hai (Dues) aur kis ke paas hamara kitna advance pada hai (Advance).

## 3. Intention
Roz dekhna ki bazaar me kul kitna dena hai, kis type me sabse zyada, aur lender ka principal aur interest kitna baaki hai.

## 4. Screenshots
![website laptop](../shots/total-party-dues-laptop.jpg)
![website phone](../shots/total-party-dues-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/total-party-dues.jpg)

## 5. Definitions
- **Kaise padhein** — Dues aur Advance do alag number hain, kabhi aapas me ghataye nahi jaate. Status = Paid − (Bill − TDS): minus = DUE, plus = ADVANCE. TDS (to Govt) party ko dena nahi hota, Govt ko jaata hai. Lender ka Due = Loan principal due + Loan interest due (+ Other). Yeh card hamesha 'shuru se aaj tak' hai; tareekh ka filter is par nahi lagta (website jaisa). Card = types ka jod = Individuals ka jod = Dues & Advance Book.
- **Total Dues · 601 parties** — Screen ka figure · ST7301: ₹1,81,60,000.01
- **Advance with them · 46 (not netted)** — Screen ka figure · ST7301: ₹9,86,363.00
- **TDS (to Govt)** — Screen ka figure · ST7301: ₹64,858.00
- **Loan principal due** — Screen ka figure · ST7301: ₹9,200.00
- **Loan interest due** — Screen ka figure · ST7301: ₹1,000.00
- **Table: Party types** — Columns: Party Type, Parties, Bill, TDS (to Govt), Paid, Dues, Advance, Loan principal due, Loan interest due
- **Filter: Types** — Koi type na chuno = All Party Types.
- **Filter: Sites** — Koi site na chuno = All Sites.
- **Filter: Search party** — Party ke naam me dhoondhta hai; total bhi usi ke hisaab se aata hai (website jaisa).

## 6. Example
> Test company ST7301 · period From the beginning to 13 Dec 2026 · Types: All Party Types; Sites: All Sites
> Owner Home → 'Total Party Dues' kholta hai (pipeline `GET /api/owner-app/v1/reports/total-party-dues`).
> Screen par: Total Dues · 601 parties = ₹1,81,60,000.01 · Advance with them · 46 (not netted) = ₹9,86,363.00 · TDS (to Govt) = ₹64,858.00 · Loan principal due = ₹9,200.00 · Loan interest due = ₹1,000.00
> Table 'Party types' ki pehli line: Party Type Supplier, Parties 87, Bill ₹77,88,078.02, TDS (to Govt) ₹54,015.00, Paid ₹49,79,621.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Party types** (ST7301, pehli 5 of 12 rows)

| Party Type | Parties | Bill | TDS (to Govt) | Paid | Dues |
|---|---|---|---|---|---|
| Supplier | 87 | ₹77,88,078.02 | ₹54,015.00 | ₹49,79,621.00 | ₹29,44,893.02 |
| Subcontractor | 1 | ₹4,012.00 | ₹0.00 | ₹323.50 | ₹3,688.50 |
| Labour Contractor | 93 | ₹4,08,564.66 | ₹5,843.00 | ₹7,39,950.00 | ₹4,08,548.66 |
| Staff | 442 | ₹1,30,84,534.91 | ₹5,000.00 | ₹12,03,826.08 | ₹1,18,76,908.83 |
| Lender | 13 | ₹11,790.00 | ₹0.00 | ₹2,508.00 | ₹10,200.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Types | `party_types` | multi | party-types | — | — | — | Koi type na chuno = All Party Types. |
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = All Sites. |
| Search party | `q` | text | — | — | — | — | Party ke naam me dhoondhta hai; total bhi usi ke hisaab se aata hai (website jaisa). |

### Levels
Company (card) → Individual type → Individual → Site
- Total Party Dues · one Individual type — Ek party type (jaise Supplier, Lender, Staff) ke saare Individuals: Bill, TDS (to Govt), Paid, Status aur Remark.

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.simple_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kisi party ka ledger na padha ja sake to uska naam 'Not counted' line me aata hai. 'Report check' me: card = types ka jod = Individuals ka jod.

### Pipeline
- `GET /api/owner-app/v1/reports/total-party-dues`
- `GET /api/owner-app/v1/check/total-party-dues`

## 8. Checklist
- [ ] Home / Aur reports par 'Total Party Dues' sahi jagah (#4) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'From the beginning to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Types' (`party_types`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search party' (`q`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (card)' tap se khulta hai.
- [ ] Level 'Individual type' tap se khulta hai.
- [ ] Level 'Individual' tap se khulta hai.
- [ ] Level 'Site' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
