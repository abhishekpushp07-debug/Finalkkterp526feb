# Wallet ledger

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Roznamcha → Wallets · `/roznamcha/wallets` · website par: /roznamcha/ledger/:walletId

## 2. Mission
Ek wallet ka har aaya-gaya aur running balance.

## 3. Intention
Ek wallet ka har aaya-gaya aur running balance.

## 4. Screenshots
![website laptop](../shots/wallet-ledger-laptop.jpg)
![website phone](../shots/wallet-ledger-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/wallet-ledger.jpg)

## 5. Definitions
- **Kaise padhein** — Balance website ka hi (running_balance). Website par balance chhupa ho to phone par bhi nahi.
- **Opening** — Screen ka figure · ST7301: ₹0.00
- **Aaya (credit)** — Screen ka figure · ST7301: ₹21,310.00
- **Gaya (debit)** — Screen ka figure · ST7301: ₹21,247.00
- **Kharcha** — Screen ka figure · ST7301: ₹267.00
- **Closing balance** — Screen ka figure · ST7301: ₹63.00
- **Table: Entries (192)** — Columns: Date, Entry no., Kya, Narration, Aaya (credit), Gaya (debit), Balance, Checking
- **Filter: Wallet** — Zaroori: ek wallet (website: Roznamcha → Wallets → wallet kholo).
- **Filter: From** — Khaali = website ka apna shuru.
- **Filter: To** — Khaali = aaj.

## 6. Example
> Test company ST7301 · period report ka apna period · Wallet: TEST P9 Office Cash
> Owner Home → 'Wallet ledger' kholta hai (pipeline `GET /api/owner-app/v1/reports/wallet-ledger`?wallet=6a1cab7b-4948-4cc7-8121-d01a2a8f6c70).
> Screen par: Opening = ₹0.00 · Aaya (credit) = ₹21,310.00 · Gaya (debit) = ₹21,247.00 · Kharcha = ₹267.00 · Closing balance = ₹63.00
> Table 'Entries (192)' ki pehli line: Date 2026-11-28, Entry no. RZ00001/2026-27, Kya P2 COLLECTION, Narration P2 collection P2R00003/2026-27, Aaya (credit) ₹5,000.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Entries (192)** (ST7301, pehli 5 of 50 rows)

| Date | Entry no. | Kya | Narration | Aaya (credit) | Gaya (debit) |
|---|---|---|---|---|---|
| 2026-11-28 | RZ00001/2026-27 | P2 COLLECTION | P2 collection P2R00003/2026-27 | ₹5,000.00 | — |
| 2026-11-28 | RZ00002/2026-27 | P2 COLLECTION | P2 collection P2R00005/2026-27 | ₹4,000.00 | — |
| 2026-11-28 | RZ00003/2026-27 | P2 COLLECTION REVERSAL | P2 collection P2R00005/2026-27 cancelled: TEST p9c rakam galat thi | — | ₹4,000.00 |
| 2026-11-28 | RZ00004/2026-27 | P2 COLLECTION REVERSAL | P2 collection P2R00003/2026-27 cancelled: TEST p9c checker ne galat bataya, cancel | — | ₹5,000.00 |
| 2026-11-28 | RZ00005/2026-27 | P2 COLLECTION | P2 collection P2R00013/2026-27 | ₹5,000.00 | — |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Wallet | `wallet` | one | cash-wallets | — | — | Haan | Zaroori: ek wallet (website: Roznamcha → Wallets → wallet kholo). |
| From | `date_from` | date | — | — | — | — | Khaali = website ka apna shuru. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Nayi pehle | `newest` | choice | — | Haan | — | — |  |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Entry

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `finance.roznamcha.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to 'Is filter me kuch nahi.'

### Pipeline
- `GET /api/owner-app/v1/reports/wallet-ledger`
- `GET /api/owner-app/v1/check/wallet-ledger`

## 8. Checklist
- [ ] Home / Aur reports par 'Wallet ledger' sahi jagah (#62) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'report ka apna period' dikhti hai.
- [ ] Filter 'Wallet' (`wallet`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Nayi pehle' (`newest`) website jaisa: same choices, same default, same result.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
