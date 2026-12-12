# Daily Kharch Register

_App Phase 0 · Gold (reports & books) · Saare Register_

## 1. Kahan hai
Menu → Detailed Reports · `/reports/detailed` · website par: /reports/detailed → Other Expenses → Daily kharch

## 2. Mission
Wallet se har Daily Kharch: tareekh, category, party, site, rakam, checking; site-wise jod.

## 3. Intention
Wallet se har Daily Kharch: tareekh, category, party, site, rakam, checking; site-wise jod.

## 4. Screenshots
![website laptop](../shots/register.daily-kharch-laptop.jpg)
![website phone](../shots/register.daily-kharch-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.daily-kharch.jpg)

## 5. Definitions
- **Kaise padhein** — Reject hui entry jod me nahi (website jaisa). Minus line = reverse hui entry.
- **Daily kharch** — Screen ka figure · ST7301: ₹0.00
- **Cost entries** — Screen ka figure · ST7301: 0
- **Minus rows (corrections)** — Screen ka figure · ST7301: ₹0.00
- **Checked** — Screen ka figure · ST7301: ₹0.00
- **Not yet checked** — Screen ka figure · ST7301: ₹0.00
- **Needs review** — Screen ka figure · ST7301: 0
- **Table: Every Daily Kharch entry (minus rows = reversals / corrections) (0)** — Columns: Date, Ref / doc no., Category, Party, Site, Amount, Checking
- **Table: By site (original site) (0)** — Columns: Site, Entries, Daily kharch
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = is financial year ki 1 April (website ka 'This FY').
- **Filter: To** — Khaali = aaj.
- **Filter: Checking** — Khaali = sab (website ka 'all').
- **Filter: Search** — Website ka apna search box (number, party, remarks).

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Sites: Sab; Checking: Sab
> Owner Home → 'Daily Kharch Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.daily-kharch`).
> Screen par: Daily kharch = ₹0.00 · Cost entries = 0 · Minus rows (corrections) = ₹0.00 · Checked = ₹0.00 · Not yet checked = ₹0.00 · Needs review = 0
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = aapki sab sites (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali = is financial year ki 1 April (website ka 'This FY'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Checking | `checked` | choice | — | Checked, Unchecked | — | — | Khaali = sab (website ka 'all'). |
| Search | `keyword` | text | — | — | — | — | Website ka apna search box (number, party, remarks). |
| Amount from | `amount_min` | number | — | — | — | — |  |
| Amount up to | `amount_max` | number | — | — | — | — |  |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Company (tiles) → Entry → Site

Report check: **Test company me data nahi (nothing_to_compare)**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.detailed_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Khaali period me tiles 0 aur tables khaali. Report check: har tile = website; har table ki lines = website; footer = lines ka jod (paisa-paisa).

### Pipeline
- `GET /api/owner-app/v1/reports/register.daily-kharch`
- `GET /api/owner-app/v1/check/register.daily-kharch`

## 8. Checklist
- [ ] Home / Aur reports par 'Daily Kharch Register' sahi jagah (#14) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Checking' (`checked`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`keyword`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount from' (`amount_min`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount up to' (`amount_max`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Level 'Site' tap se khulta hai.
- [ ] Report check: Test company me data nahi (nothing_to_compare).
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
