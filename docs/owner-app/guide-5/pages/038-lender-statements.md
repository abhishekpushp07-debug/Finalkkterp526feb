# Lender Statements (monthly)

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Lender Statements · `/loans/statements`

## 2. Mission
Har mahine ka lender statement: har loan ka opening owed, mila paisa, lautaya principal, mahine ka byaaj, diya byaaj, closing owed.

## 3. Intention
Lender ko dene wala mahine ka hisaab; aur yeh ki har loan paise-paise mil raha hai.

## 4. Screenshots
![website laptop](../shots/lender-statements-laptop.jpg)
![website phone](../shots/lender-statements-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/lender-statements.jpg)

## 5. Definitions
- **Kaise padhein** — Owed = principal + unpaid interest − prepaid interest credit. Minus = chukaya gaya. 'Ties' = us loan ka hisaab paise tak milta hai. Chalta mahina 'still running' dikhata hai.
- **Loans** — 1/1 tie to paise · ST7301: 1
- **Opening owed** — Screen ka figure · ST7301: ₹0.00
- **Money received** — Screen ka figure · ST7301: ₹0.00
- **Principal repaid** — Screen ka figure · ST7301: ₹0.00
- **Interest this month** — Screen ka figure · ST7301: ₹0.00
- **Interest paid** — Screen ka figure · ST7301: ₹0.00
- **Closing owed** — Screen ka figure · ST7301: ₹0.00
- **Table: Loans** — Columns: Lender, Loan, Rate, Opening owed, Received, Repaid, Interest, Interest paid, Closing owed, Check, Note
- **Filter: Month** — Statement ki apni list (jis mahine se pehla loan hai). Khaali = pichhla poora mahina.

## 6. Example
> Test company ST7301 · period 01 Nov 2026 to 30 Nov 2026 · Month: November 2026
> Owner Home → 'Lender Statements (monthly)' kholta hai (pipeline `GET /api/owner-app/v1/reports/lender-statements`).
> Screen par: Loans = 1 · Opening owed = ₹0.00 · Money received = ₹0.00 · Principal repaid = ₹0.00 · Interest this month = ₹0.00 · Interest paid = ₹0.00
> Table 'Loans' ki pehli line: Lender TEST281 Ramesh Kumar, Loan LOAN00001/2026-27 · TEST282 no-wallet cash loan · OFFICE, Rate 12.0%, Opening owed ₹0.00, Received ₹0.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Loans** (ST7301, pehli 1 of 1 rows)

| Lender | Loan | Rate | Opening owed | Received | Repaid |
|---|---|---|---|---|---|
| TEST281 Ramesh Kumar | LOAN00001/2026-27 · TEST282 no-wallet cash loan · OFFICE | 12.0% | ₹0.00 | ₹0.00 | ₹0.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Month | `month` | one | — | — | — | — | Statement ki apni list (jis mahine se pehla loan hai). Khaali = pichhla poora mahina. |

### Levels
Month → Loan
- Lender Statement · one loan — Ek loan ka mahine ka statement: opening → closing, tareekh-wise paisa, din-wise byaaj ka hisaab.

Report check: **Test company me data nahi (nothing_to_compare)**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `finance.loan.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Loan na ho to 'No loans yet'. Jo loan certify nahi ho saka uski wajah line me aati hai. Report check: loans ka jod = totals.

### Pipeline
- `GET /api/owner-app/v1/reports/lender-statements`
- `GET /api/owner-app/v1/check/lender-statements`

## 8. Checklist
- [ ] Home / Aur reports par 'Lender Statements (monthly)' sahi jagah (#38) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Nov 2026 to 30 Nov 2026' dikhti hai.
- [ ] Filter 'Month' (`month`) website jaisa: same choices, same default, same result.
- [ ] Level 'Month' tap se khulta hai.
- [ ] Level 'Loan' tap se khulta hai.
- [ ] Report check: Test company me data nahi (nothing_to_compare).
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
