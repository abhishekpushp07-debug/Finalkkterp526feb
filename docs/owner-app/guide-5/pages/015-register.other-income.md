# Other Income Register

_App Phase 0 · Gold (reports & books) · Saare Register_

## 1. Kahan hai
Menu → Detailed Reports · `/reports/detailed` · website par: /reports/detailed → Other Income

## 2. Mission
Company ki apni aamdani: har entry, source-wise, site-wise, cash / bank, mahine-wise.

## 3. Intention
Company ki apni aamdani: har entry, source-wise, site-wise, cash / bank, mahine-wise.

## 4. Screenshots
![website laptop](../shots/register.other-income-laptop.jpg)
![website phone](../shots/register.other-income-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/register.other-income.jpg)

## 5. Definitions
- **Kaise padhein** — Other income = Cash + Bank. Site wale ko sirf apni site ki entries (website jaisa).
- **Other income** — Screen ka figure · ST7301: ₹42,951.15
- **Cash** — Screen ka figure · ST7301: ₹28,056.45
- **Bank** — Screen ka figure · ST7301: ₹14,894.70
- **Entries** — Screen ka figure · ST7301: 54
- **Sources** — Screen ka figure · ST7301: 7
- **Top source** — Screen ka figure · ST7301: Service Income
- **Largest entry** — Screen ka figure · ST7301: ₹2,500.00
- **FD interest (auto)** — Screen ka figure · ST7301: ₹7,906.20
- **Table: Other income entries (54)** — Columns: Entry no., Date, Site, Source, Received from, Bank, Reference, Cash, Bank amount, Total, Entry
- **Table: By income source (7)** — Columns: Source, Entries, Cash, Bank, Total
- **Table: By site (4)** — Columns: Site, Entries, Cash, Bank, Total
- **Table: Cash / bank received (3)** — Columns: Received in, Parts, Amount
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = is financial year ki 1 April (website ka 'This FY').
- **Filter: To** — Khaali = aaj.
- **Filter: Income source** — Khaali = sab. Website ke apne source naam.
- **Filter: Search** — Website ka apna search box (number, party, remarks).

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Sites: Sab; Income source: Sab
> Owner Home → 'Other Income Register' kholta hai (pipeline `GET /api/owner-app/v1/reports/register.other-income`).
> Screen par: Other income = ₹42,951.15 · Cash = ₹28,056.45 · Bank = ₹14,894.70 · Entries = 54 · Sources = 7 · Top source = Service Income
> Table 'Other income entries (54)' ki pehli line: Entry no. OI00072/2026-27, Date 2026-12-12, Site Company (kisi site ka nahi), Source Income Tax Refund, Received from TEST ITD
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Other income entries (54)** (ST7301, pehli 5 of 54 rows)

| Entry no. | Date | Site | Source | Received from | Bank |
|---|---|---|---|---|---|
| OI00072/2026-27 | 2026-12-12 | Company (kisi site ka nahi) | Income Tax Refund | TEST ITD | S4T19358 Bank - 9368 |
| OI00071/2026-27 | 2026-12-12 | S1 Site 230741 | Scrap Sale | TEST dec12c kabadi | S4T19358 Bank - 9368 |
| OI00070/2026-27 | 2026-12-12 | Company (kisi site ka nahi) | Income Tax Refund | TEST ITD | S4T19358 Bank - 9368 |
| OI00069/2026-27 | 2026-12-12 | S1 Site 230741 | Scrap Sale | TEST dec12c kabadi | S4T19358 Bank - 9368 |
| OI00068/2026-27 | 2026-12-12 | S1 Site 230741 | Scrap Sale | TEST dec12c kabadi | S4T19358 Bank - 9368 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = aapki sab sites (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali = is financial year ki 1 April (website ka 'This FY'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Income source | `income_sources` | multi | income-sources | — | — | — | Khaali = sab. Website ke apne source naam. |
| Search | `keyword` | text | — | — | — | — | Website ka apna search box (number, party, remarks). |
| Amount from | `amount_min` | number | — | — | — | — |  |
| Amount up to | `amount_max` | number | — | — | — | — |  |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Company (tiles) → Entry → Source / site / mode / month

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.detailed_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Khaali period me tiles 0 aur tables khaali. Report check: har tile = website; har table ki lines = website; footer = lines ka jod (paisa-paisa).

### Pipeline
- `GET /api/owner-app/v1/reports/register.other-income`
- `GET /api/owner-app/v1/check/register.other-income`

## 8. Checklist
- [ ] Home / Aur reports par 'Other Income Register' sahi jagah (#15) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Income source' (`income_sources`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search' (`keyword`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount from' (`amount_min`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Amount up to' (`amount_max`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Level 'Source / site / mode / month' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
