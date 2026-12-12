# Category Kharch Report

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Category Kharch Report · `/category-kharch-report`

## 2. Mission
Daily Kharch + Wallet Spend category-wise, har entry ke saath.

## 3. Intention
Daily Kharch + Wallet Spend category-wise, har entry ke saath.

## 4. Screenshots
![website laptop](../shots/category-kharch-laptop.jpg)
![website phone](../shots/category-kharch-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/category-kharch.jpg)

## 5. Definitions
- **Kaise padhein** — Kharch total = Daily Kharch + Wallet Spend. Wallet se individual ko payment alag dikhta hai, total me nahi.
- **Kharch total** — 2026-12-01 se 2026-12-13 · ST7301: ₹0.00
- **Daily Kharch** — Screen ka figure · ST7301: ₹0.00
- **Wallet Spend** — Screen ka figure · ST7301: ₹0.00
- **Entries** — Screen ka figure · ST7301: 0
- **Payment (wallet se individual ko; total me nahi)** — Screen ka figure · ST7301: ₹267.00
- **Table: Categories (0)** — Columns: Category, Daily Kharch, Wallet Spend, Total, Entries
- **Table: Har entry (0)** — Columns: Category, Date, Kahan se, Ref, Wallet, Naam, Site, Amount, Remarks, Checking
- **Table: Payment (wallet se individual ko; total me nahi) (62)** — Columns: Category, Date, Kahan se, Ref, Wallet, Naam, Site, Amount, Remarks, Checking
- **Filter: From** — Khaali = is mahine ki 1 taarikh (website jaisa).
- **Filter: To** — Khaali = aaj.
- **Filter: Sites** — Khaali = har site.
- **Filter: Wallets** — Khaali = sab.
- **Filter: Categories** — Report ke jawab ki category list.

## 6. Example
> Test company ST7301 · period 01 Dec 2026 to 13 Dec 2026
> Owner Home → 'Category Kharch Report' kholta hai (pipeline `GET /api/owner-app/v1/reports/category-kharch`).
> Screen par: Kharch total = ₹0.00 · Daily Kharch = ₹0.00 · Wallet Spend = ₹0.00 · Entries = 0 · Payment (wallet se individual ko; total me nahi) = ₹267.00
> Table 'Payment (wallet se individual ko; total me nahi) (62)' ki pehli line: Category Payment (total me nahi), Date 2026-12-08, Kahan se Wallet Spend, Ref RZ00230/2026-27, Wallet TEST P9 Office Cash
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Payment (wallet se individual ko; total me nahi) (62)** (ST7301, pehli 5 of 62 rows)

| Category | Date | Kahan se | Ref | Wallet | Naam |
|---|---|---|---|---|---|
| Payment (total me nahi) | 2026-12-08 | Wallet Spend | RZ00230/2026-27 | TEST P9 Office Cash | Ramesh hz24270 |
| Payment (total me nahi) | 2026-12-08 | Wallet Spend | RZ00229/2026-27 | TEST P9 Office Cash | Ramesh hz24270 |
| Payment (total me nahi) | 2026-12-08 | Wallet Spend | RZ00219/2026-27 | TEST P9 Office Cash | S1 Supplier 230741 |
| Payment (total me nahi) | 2026-12-08 | Wallet Spend | RZ00218/2026-27 | TEST P9 Office Cash | S1 Supplier 230741 |
| Payment (total me nahi) | 2026-12-08 | Wallet Spend | RZ00217/2026-27 | TEST P9 Office Cash | S1 Supplier 230741 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| From | `date_from` | date | — | — | — | — | Khaali = is mahine ki 1 taarikh (website jaisa). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Sites | `sites` | multi | sites | — | — | — | Khaali = har site. |
| Wallets | `wallets` | multi | cash-wallets | — | — | — | Khaali = sab. |
| Categories | `categories` | multi | — | — | — | — | Report ke jawab ki category list. |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Company (tiles) → Category → Entry

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `finance.expense.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to 'Is filter me kuch nahi.'

### Pipeline
- `GET /api/owner-app/v1/reports/category-kharch`
- `GET /api/owner-app/v1/check/category-kharch`

## 8. Checklist
- [ ] Home / Aur reports par 'Category Kharch Report' sahi jagah (#58) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Dec 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Wallets' (`wallets`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Categories' (`categories`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Category' tap se khulta hai.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
