# Cash Day Book

_App Phase 0 · Gold (reports & books) · Books aur hisaab_

## 1. Kahan hai
Roznamcha → Cash Day Book · `/reports/cash-day-book`

## 2. Mission
Din bhar ka saara cash: kis wallet se, kisko, kis kaam ke liye — site-wise. Wallet se wallet transfer alag (kharch nahi). Wallet ka opening aur closing.

## 3. Intention
Roz ke cash par nazar.

## 4. Screenshots
![website laptop](../shots/cash-day-book-laptop.jpg)
![website phone](../shots/cash-day-book-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/cash-day-book.jpg)

## 5. Definitions
- **Kaise padhein** — Net cash = Cash aaya − Cash gaya. Transfers kisi total me kharch nahi. Opening / Closing (wallets) me disabled wallets nahi judte. Site filter sirf entries par lagta hai; wallet ka balance poore wallet ka hota hai.
- **Cash aaya** — Screen ka figure · ST7301: ₹0.00
- **Cash gaya** — Screen ka figure · ST7301: ₹0.00
- **Net cash** — Screen ka figure · ST7301: ₹0.00
- **Cheque / bank aaya** — Screen ka figure · ST7301: ₹0.00
- **Transfers** — 0 transfer · kharch nahi · ST7301: ₹0.00
- **Opening (wallets)** — Screen ka figure · ST7301: ₹13,883.00
- **Closing (wallets)** — Screen ka figure · ST7301: ₹13,883.00
- **Table: Wallet-wise hisaab** — Columns: Wallet, Type, Opening, Cash aaya, Cash gaya, Transfer aaya, Transfer gaya, Closing
- **Filter: From** — Khaali = aaj. 'All Time' ke liye 0001-01-01 bhejo (website jaisa).
- **Filter: To** — Khaali = aaj.
- **Filter: Sites** — Koi site na chuno = sab sites.

## 6. Example
> Test company ST7301 · period 13 Dec 2026 to 13 Dec 2026 · Sites: All Sites
> Owner Home → 'Cash Day Book' kholta hai (pipeline `GET /api/owner-app/v1/reports/cash-day-book`).
> Screen par: Cash aaya = ₹0.00 · Cash gaya = ₹0.00 · Net cash = ₹0.00 · Cheque / bank aaya = ₹0.00 · Transfers = ₹0.00 · Opening (wallets) = ₹13,883.00
> Table 'Wallet-wise hisaab' ki pehli line: Wallet TEST P9 Office Cash, Type OFFICE, Opening ₹63.00, Cash aaya ₹0.00, Cash gaya ₹0.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Wallet-wise hisaab** (ST7301, pehli 5 of 48 rows)

| Wallet | Type | Opening | Cash aaya | Cash gaya | Transfer aaya |
|---|---|---|---|---|---|
| TEST P9 Office Cash | OFFICE | ₹63.00 | ₹0.00 | ₹0.00 | ₹0.00 |
| TEST P9 Spare Cash | SITE | ₹0.00 | ₹0.00 | ₹0.00 | ₹0.00 |
| TEST T396175D4 W1 | STAFF | ₹0.00 | ₹0.00 | ₹0.00 | ₹0.00 |
| TEST T396175D4 W2 | STAFF | ₹0.00 | ₹0.00 | ₹0.00 | ₹0.00 |
| TEST T3964B78B W1 | STAFF | ₹500.00 | ₹0.00 | ₹0.00 | ₹0.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| From | `date_from` | date | — | — | — | — | Khaali = aaj. 'All Time' ke liye 0001-01-01 bhejo (website jaisa). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = sab sites. |

### Levels
Company → Site → Entry
- Cash Day Book · one site — Ek site ki cash entries: Date, Wallet / Bank, Kya, Kisko / Kisse, Kis kaam ke liye, Aaya, Gaya, Ref.

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.cash_day_book.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Entries na hon to 'Is samay mein koi cash entry nahi hai.' Report check: sites ka jod = upar ke tiles = website.

### Pipeline
- `GET /api/owner-app/v1/reports/cash-day-book`
- `GET /api/owner-app/v1/check/cash-day-book`

## 8. Checklist
- [ ] Home / Aur reports par 'Cash Day Book' sahi jagah (#32) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '13 Dec 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company' tap se khulta hai.
- [ ] Level 'Site' tap se khulta hai.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
