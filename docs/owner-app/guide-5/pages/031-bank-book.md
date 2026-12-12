# Bank Book

_App Phase 0 · Gold (reports & books) · Books aur hisaab_

## 1. Kahan hai
Home → Books aur hisaab · `/reports/bank-book`

## 2. Mission
Ek bank account ki kitaab: opening, har aana (Money in), har jaana (Money out), chalta balance, closing; bank-wise aur entry-type-wise jod.

## 3. Intention
Bank ka balance aur us tak pahunchne wali har entry dekhna.

## 4. Screenshots
![website laptop](../shots/bank-book-laptop.jpg)
![website phone](../shots/bank-book-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/bank-book.jpg)

## 5. Definitions
- **Kaise padhein** — Opening + Money in − Money out = Closing. Minus wali line = reversal / refund. Cash ki entries is book me nahi hain. Site-limited user ko sirf apni sites ki entries dikhti hain; tab 'Closing balance' ki jagah 'Net (your sites)' likha aata hai (bank ka balance nahi).
- **Closing balance** — Screen ka figure · ST7301: −₹78,51,606.68
- **Opening balance** — Screen ka figure · ST7301: ₹0.00
- **Opening added in period** — Screen ka figure · ST7301: ₹0.00
- **Money in** — Screen ka figure · ST7301: ₹65,67,847.50
- **Money out** — Screen ka figure · ST7301: ₹1,44,19,454.18
- **Entries** — Screen ka figure · ST7301: 2,185
- **Reversals / refunds** — Screen ka figure · ST7301: 694
- **Banks** — Screen ka figure · ST7301: 1
- **Table: Bank book — every entry with running balance (minus rows = reversals / refunds) (2185)** — Columns: Date, Bank, Entry, Ref / doc no., Party, Details, Money in, Money out, Balance, Type
- **Table: By bank (1)** — Columns: Bank, A/c no., Opening, Opening added, Money in, Money out, Closing, Entries
- **Table: By entry type (12)** — Columns: Entry type, Entries, Money in, Money out
- **Filter: Bank account** — Zaroori. Website ki apni list: 25 naam, naam ke pehle akshar se search.
- **Filter: From** — Khaali = is saal ki 1 January (website jaisa).
- **Filter: To** — Khaali = aaj.

## 6. Example
> Test company ST7301 · period 01 Jan 2026 to 13 Dec 2026 · Bank account: S4T19358 Bank
> Owner Home → 'Bank Book' kholta hai (pipeline `GET /api/owner-app/v1/reports/bank-book`?bank=655a7ef4-1c96-4f8e-9ea6-37d462d5d757).
> Screen par: Closing balance = −₹78,51,606.68 · Opening balance = ₹0.00 · Opening added in period = ₹0.00 · Money in = ₹65,67,847.50 · Money out = ₹1,44,19,454.18 · Entries = 2,185
> Table 'Bank book — every entry with running balance (minus rows = reversals / refunds) (2185)' ki pehli line: Date 2026-09-10, Bank S4T19358 Bank, Entry Payment, Ref / doc no. PAY01441/2026-27, Party TEST A3 rec fe7dd
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Bank book — every entry with running balance (minus rows = reversals / refunds) (2185)** (ST7301, pehli 5 of 100 rows)

| Date | Bank | Entry | Ref / doc no. | Party | Details |
|---|---|---|---|---|---|
| 2026-09-10 | S4T19358 Bank | Payment | PAY01441/2026-27 | TEST A3 rec fe7dd | TEST A3 advance |
| 2026-09-10 | S4T19358 Bank | Payment | PAY01444/2026-27 | TEST A3 rec 66bff | TEST A3 advance |
| 2026-09-10 | S4T19358 Bank | Payment | PAY01447/2026-27 | TEST A3 rec 10446 | TEST A3 advance |
| 2026-09-10 | S4T19358 Bank | Payment | PAY01450/2026-27 | TEST A3 rec c2600 | TEST A3 advance |
| 2026-09-10 | S4T19358 Bank | Payment | PAY01467/2026-27 | TEST A3 rec 2be16 | TEST A3 advance |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Bank account | `bank` | one | bank-book-banks | — | — | Haan | Zaroori. Website ki apni list: 25 naam, naam ke pehle akshar se search. |
| From | `date_from` | date | — | — | — | — | Khaali = is saal ki 1 January (website jaisa). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Bank account → Entry

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.bank_book.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Bank na chuna ho to 'Select bank account'. Report check: opening + in − out = closing; tiles = website.

### Pipeline
- `GET /api/owner-app/v1/reports/bank-book`
- `GET /api/owner-app/v1/check/bank-book`

## 8. Checklist
- [ ] Home / Aur reports par 'Bank Book' sahi jagah (#31) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Jan 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Bank account' (`bank`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Level 'Bank account' tap se khulta hai.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
