# Dues & Advance Book

_App Phase 0 · Gold (reports & books) · Books aur hisaab_

## 1. Kahan hai
Dues Book → Dues & Advance Book · `/dues-advance-book`

## 2. Mission
Har individual ka hisaab, site-wise: kis ko dena hai (DUES), kis ke paas hamara advance hai (ADVANCE), kis ka hisaab barabar (SETTLED).

## 3. Intention
Ek click me dekhna ki kisko dena hai aur kisse lena hai; bill ya payment ki list nahi, sirf yeh ki hisaab kahan khada hai.

## 4. Screenshots
![website laptop](../shots/dues-advance-book-laptop.jpg)
![website phone](../shots/dues-advance-book-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/dues-advance-book.jpg)

## 5. Definitions
- **Kaise padhein** — Dues aur Advance do alag number hain, kabhi netted nahi. Tareekh chuno to 'Pehle ka baaki' ka column aata hai (us tareekh se pehle ka hisaab). Baaki = us individual ki ledger ka balance. Saar = types ka jod = individuals ka jod. Shuru se aaj tak ka Kul Dues = Total Party Dues card.
- **Kul Dues · humein dena hai** — 601 individuals ko · ST7301: ₹1,81,60,000.01
- **Kul Advance · unse lena hai** — 46 individuals ke paas · ST7301: ₹9,86,363.00
- **Kitne individuals par dues** — kul 661 individuals me se · ST7301: 601
- **Settled · hisaab barabar** — individuals · ST7301: 14
- **Table: Type-wise** — Columns: Individual type, Individuals, Bill bana, Payment hua, Dues (dena hai), Advance (lena hai)
- **Filter: Individual type** — Book ki apni list (sirf woh types jinme individuals hain); koi na chuno = sab types.
- **Filter: Individual** — Koi na chuno = sab individuals.
- **Filter: Sites** — Koi site na chuno = sab sites.

## 6. Example
> Test company ST7301 · period Shuru se 13 Dec 2026 tak · Individual type: Sab types; Individual: Sab individuals; Sites: Sab sites; Dikhana: Sab; Kram: Badi rakam pehle
> Owner Home → 'Dues & Advance Book' kholta hai (pipeline `GET /api/owner-app/v1/reports/dues-advance-book`).
> Screen par: Kul Dues · humein dena hai = ₹1,81,60,000.01 · Kul Advance · unse lena hai = ₹9,86,363.00 · Kitne individuals par dues = 601 · Settled · hisaab barabar = 14
> Table 'Type-wise' ki pehli line: Individual type Supplier, Individuals 87, Bill bana ₹77,88,078.02, Payment hua ₹50,33,636.00, Dues (dena hai) ₹29,44,893.02
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Type-wise** (ST7301, pehli 5 of 11 rows)

| Individual type | Individuals | Bill bana | Payment hua | Dues (dena hai) | Advance (lena hai) |
|---|---|---|---|---|---|
| Supplier | 87 | ₹77,88,078.02 | ₹50,33,636.00 | ₹29,44,893.02 | ₹1,90,451.00 |
| Subcontractor | 1 | ₹4,012.00 | ₹323.50 | ₹3,688.50 | ₹0.00 |
| Labour Contractor | 93 | ₹4,08,564.66 | ₹7,45,793.00 | ₹4,08,548.66 | ₹7,45,777.00 |
| Staff | 442 | ₹1,30,84,534.91 | ₹12,08,826.08 | ₹1,18,76,908.83 | ₹1,200.00 |
| Lender | 13 | ₹11,790.00 | ₹2,508.00 | ₹10,200.00 | ₹918.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Individual type | `party_types` | multi | — | — | — | — | Book ki apni list (sirf woh types jinme individuals hain); koi na chuno = sab types. |
| Individual | `parties` | multi | parties | — | — | — | Koi na chuno = sab individuals. |
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = sab sites. |
| From | `date_from` | date | — | — | — | — |  |
| To | `date_to` | date | — | — | — | — |  |
| Dikhana | `show` | choice | — | Sab, Sirf Dues, Sirf Advance | all | — |  |
| Settled chhupao | `hide_settled` | flag | — | — | False | — |  |
| Kram | `sort` | choice | — | Badi rakam pehle, Naam se | amount | — |  |

### Levels
Company (Saar) → Individual type → Individual → Site
- Dues & Advance Book · one Individual type — Ek type ka chapter: us type ke har individual ki line (Bill bana, Payment hua, Baaki, Status) aur type ka jod.

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.dues_advance_book.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Jis individual ki ledger na padhi ja sake uska naam upar ki line me aata hai aur woh book me nahi hota. Report check: Saar = types ka jod = individuals ka jod = website.

### Pipeline
- `GET /api/owner-app/v1/reports/dues-advance-book`
- `GET /api/owner-app/v1/check/dues-advance-book`

## 8. Checklist
- [ ] Home / Aur reports par 'Dues & Advance Book' sahi jagah (#30) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'Shuru se 13 Dec 2026 tak' dikhti hai.
- [ ] Filter 'Individual type' (`party_types`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Individual' (`parties`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Dikhana' (`show`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Settled chhupao' (`hide_settled`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Kram' (`sort`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (Saar)' tap se khulta hai.
- [ ] Level 'Individual type' tap se khulta hai.
- [ ] Level 'Individual' tap se khulta hai.
- [ ] Level 'Site' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
