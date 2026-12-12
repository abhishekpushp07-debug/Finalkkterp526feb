# Payments Register

_App Phase 0 · Gold (reports & books) · Saare Register_

## 1. Kahan hai
Menu → Detailed Reports · `/reports/detailed` · website par: /reports/detailed → Payments

## 2. Mission
Har payment, cancel hua payment aur uski minus (reversal) line ke saath; bank-wise jod.

## 3. Intention
Har payment, cancel hua payment aur uski minus (reversal) line ke saath; bank-wise jod.

## 4. Screenshots
![website laptop](../shots/register.payments-laptop.jpg)
![website phone](../shots/register.payments-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.payments.jpg)

## 5. Definitions
- **Kaise padhein** — Total Amount = Net paid = Paid − Reversed − Refund. Minus line = reversal / refund.
- **Count** — Screen ka figure · ST7301: 1,407
- **Total Amount** — Screen ka figure · ST7301: ₹70,34,245.58
- **Unchecked** — Screen ka figure · ST7301: 1,404
- **Reversed / Refund** — Screen ka figure · ST7301: −₹55,50,046.00
- **Net paid** — Screen ka figure · ST7301: ₹70,34,245.58
- **Paid** — Screen ka figure · ST7301: ₹1,25,84,291.58
- **Reversed** — Screen ka figure · ST7301: −₹55,37,167.50
- **Refunds** — Screen ka figure · ST7301: −₹12,878.50
- **Cash** — Screen ka figure · ST7301: ₹1,307.00
- **Bank** — Screen ka figure · ST7301: ₹70,32,938.58
- **Payments** — Screen ka figure · ST7301: 970
- **Reversals** — Screen ka figure · ST7301: 387
- **Against bills** — Screen ka figure · ST7301: ₹15,100.00
- **Advance / on account** — Screen ka figure · ST7301: ₹1,25,69,191.58
- **Pending check** — Screen ka figure · ST7301: ₹70,22,245.58
- **Table: Payments Register (1407)** — Columns: Number, Date, Party, Site, Type, Amount, Bank, Checking
- **Table: Bank-wise** — Columns: Bank, Lines, Payments, Paid, Reversed, Net
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = is financial year ki 1 April (website ka 'This FY').
- **Filter: To** — Khaali = aaj.
- **Filter: Checking** — Khaali = sab (website ka 'all').
- **Filter: Individuals** — Khaali = sab.
- **Filter: Individual types** — Khaali = sab.
- **Filter: Payment mode** — Khaali = sab.
- **Filter: Banks** — Khaali = sab bank.
- **Filter: Search** — Website ka apna search box (number, party, remarks).

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Sites: Sab; Checking: Sab; Individuals: Sab; Individual types: Sab; Payment mode: Sab; Banks: Sab
> Owner Home → 'Payments Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.payments`).
> Screen par: Count = 1,407 · Total Amount = ₹70,34,245.58 · Unchecked = 1,404 · Reversed / Refund = −₹55,50,046.00 · Net paid = ₹70,34,245.58 · Paid = ₹1,25,84,291.58
> Table 'Payments Register (1407)' ki pehli line: Number PAY01482/2026-27, Date 2026-12-12, Party TEST BF A 8b720, Site S1 Site, Type —
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Payments Register (1407)** (ST7301, pehli 5 of 100 rows)

| Number | Date | Party | Site | Type | Amount |
|---|---|---|---|---|---|
| PAY01482/2026-27 | 2026-12-12 | TEST BF A 8b720 | S1 Site | — | ₹20,000.00 |
| PAY01487/2026-27 | 2026-12-12 | TEST HZ Marked 96bd1 | S1 Site | — | ₹100.00 |
| PAY01489/2026-27 | 2026-12-12 | TEST BF A 3b588 | S1 Site | — | ₹20,000.00 |
| PAY01493/2026-27 | 2026-12-12 | TEST HZ Marked 918bf | S1 Site | — | ₹100.00 |
| PAY01473/2026-27 | 2026-12-12 | TEST BF B fc02c | S1 Site | — | ₹15,000.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = aapki sab sites (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali = is financial year ki 1 April (website ka 'This FY'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Checking | `checked` | choice | — | Checked, Unchecked | — | — | Khaali = sab (website ka 'all'). |
| Individuals | `parties` | multi | parties | — | — | — | Khaali = sab. |
| Individual types | `party_types` | multi | party-types | — | — | — | Khaali = sab. |
| Payment mode | `modes` | multi | — | Cash, Bank, UPI, Cheque, NEFT, RTGS | — | — | Khaali = sab. |
| Banks | `banks` | multi | bank-accounts | — | — | — | Khaali = sab bank. |
| Search | `keyword` | text | — | — | — | — | Website ka apna search box (number, party, remarks). |
| Amount from | `amount_min` | number | — | — | — | — |  |
| Amount up to | `amount_max` | number | — | — | — | — |  |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Company (tiles) → Payment → Bank-wise

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.detailed_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na ho to 'Is period aur filter me koi entry nahi.' Report check: Count aur Total Amount = website; har entry ka jod = Total Amount; Register ke tiles = website.

### Pipeline
- `GET /api/owner-app/v1/reports/register.payments`
- `GET /api/owner-app/v1/check/register.payments`

## 8. Checklist
- [ ] Home / Aur reports par 'Payments Register' sahi jagah (#12) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Checking' (`checked`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Individuals' (`parties`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Individual types' (`party_types`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Payment mode' (`modes`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Banks' (`banks`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`keyword`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount from' (`amount_min`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount up to' (`amount_max`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Payment' tap se khulta hai.
- [ ] Level 'Bank-wise' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
