# Loan & Interest

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Reports · `/reports/loan-interest`

## 2. Mission
Har loan ka opening aur closing principal, is period me bana byaaj (cost), diya gaya byaaj (cash), prepaid, accrued unpaid aur abhi due.

## 3. Intention
Loan ka byaaj kitna bana aur kitna diya gaya.

## 4. Screenshots
![website laptop](../shots/loan-interest-laptop.jpg)
![website phone](../shots/loan-interest-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/loan-interest.jpg)

## 5. Definitions
- **Kaise padhein** — Upar ke tiles sirf is panne (25 loans) ka jod hain — website par bhi aisa hi ('totals on this page only'). Agla panna: table ke `page.after` ko `after` me bhejo. 'Legacy loans not included' = purane loans jo is report me nahi ginte.
- **Interest earned (cost)** — Screen ka figure · ST7301: ₹0.00
- **Interest cash paid** — Screen ka figure · ST7301: ₹878.00
- **Closing principal** — Screen ka figure · ST7301: ₹8,000.00
- **Prepaid** — Screen ka figure · ST7301: ₹918.00
- **Accrued unpaid** — Screen ka figure · ST7301: ₹850.00
- **Legacy loans not included** — Screen ka figure · ST7301: 0
- **Table: Loans on this page (25)** — Columns: Loan, Status, Opening principal, Closing principal, Interest earned (cost), Interest cash paid, Prepaid, Accrued unpaid, Due now
- **Filter: Loan** — Khaali = saare loans, 25-25 karke.
- **Filter: From** — Khaali = is saal ki 1 January (website jaisa).
- **Filter: To** — Khaali = aaj.

## 6. Example
> Test company ST7301 · period 01 Jan 2026 to 13 Dec 2026 · Loan: All loans
> Owner Home → 'Loan & Interest' kholta hai (pipeline `GET /api/owner-app/v1/reports/loan-interest`).
> Screen par: Interest earned (cost) = ₹0.00 · Interest cash paid = ₹878.00 · Closing principal = ₹8,000.00 · Prepaid = ₹918.00 · Accrued unpaid = ₹850.00 · Legacy loans not included = 0
> Table 'Loans on this page (25)' ki pehli line: Loan TEST T3968A69C Rate Loan, Status active, Opening principal ₹0.00, Closing principal ₹0.00, Interest earned (cost) ₹0.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Loans on this page (25)** (ST7301, pehli 5 of 25 rows)

| Loan | Status | Opening principal | Closing principal | Interest earned (cost) | Interest cash paid |
|---|---|---|---|---|---|
| TEST T3968A69C Rate Loan | active | ₹0.00 | ₹0.00 | ₹0.00 | ₹0.00 |
| TEST T2T24B21 LoanDraw | active | ₹0.00 | ₹0.00 | ₹0.00 | ₹0.00 |
| TEST T396F0E4F Rate Loan | active | ₹0.00 | ₹0.00 | ₹0.00 | ₹0.00 |
| TEST T2T24B21 LoanPay | active | ₹0.00 | ₹0.00 | ₹0.00 | ₹50.00 |
| TEST T2TF763B LoanPay | active | ₹0.00 | ₹0.00 | ₹0.00 | ₹50.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Loan | `loan` | one | loan-interest-loans | — | — | — | Khaali = saare loans, 25-25 karke. |
| From | `date_from` | date | — | — | — | — | Khaali = is saal ki 1 January (website jaisa). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |

Drill-only (app khud bhejta hai): `after`

### Levels
Loans (25 per page)

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.loan_interest.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Purana (legacy) loan chunne par website saaf mana karti hai; wahi line dikhti hai. Report check: tiles = website; panne ke har loan ka jod = tile.

### Pipeline
- `GET /api/owner-app/v1/reports/loan-interest`
- `GET /api/owner-app/v1/check/loan-interest`

## 8. Checklist
- [ ] Home / Aur reports par 'Loan & Interest' sahi jagah (#36) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Jan 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Loan' (`loan`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Level 'Loans (25 per page)' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
