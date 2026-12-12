# Subcontract Report

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Reports · `/labour-register/subcontract-report`

## 2. Mission
Har subcontractor: ledger (bills, paid, retention roka, payable now, advance, balance) aur uske subcontracts ki kimat, bill, katauti, baaki.

## 3. Intention
Kis subcontractor ka kitna bana, kitna diya, kitna baaki.

## 4. Screenshots
![website laptop](../shots/subcontract.report-laptop.jpg)
![website phone](../shots/subcontract.report-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/subcontract.report.jpg)

## 5. Definitions
- **Kaise padhein** — Bill / katauti / GST / kaam / haazri: chuni tareekhon ke beech. Retention roka, baaki, bina-bill entries aur ledger: 'To' tareekh par. Paid sirf subcontractor ka (payment subcontractor ko hota hai, subcontract ko nahi). Kimat = Fixed + plan matra × aaj ka rate.
- **Subcontract ki kimat** — 82 subcontracts · 1 subcontractor · ST7301: ₹1,27,11,630.00
- **Bill (net)** — Kaam + Fixed ₹99,154.75 · From the beginning to 13 Dec 2026 · ST7301: ₹1,02,354.66
- **Retention roka** — 13 Dec 2026 tak · abhi dena nahi · ST7301: ₹6,438.86
- **Baaki (kimat − ab tak bill)** — Bina-bill entries ₹0.00 (0) · ST7301: ₹1,26,13,417.25
- **Katauti** — GST ₹11,613.87 · ST7301: ₹8,413.96
- **Subcontractor paid** — From the beginning to 13 Dec 2026 · ledger se · ST7301: ₹0.00
- **Payable now** — Advance ₹0.00 · ST7301: ₹1,03,285.80
- **Subcontractor balance** — Sab bills ₹1,09,724.66 · 13 Dec 2026 tak · ST7301: ₹1,09,724.66
- **Table: 1 subcontractor** — Columns: Subcontractor, Type, Subcontracts, Sites, Bills (ledger), Paid, Retention roka, Payable now, Advance, Balance, Subcontract ki kimat, Subcontract bills (net), Baaki
- **Filter: From** — Khaali = shuru se.
- **Filter: To** — Khaali = aaj.
- **Filter: Sites** — Koi site na chuno = sab sites.
- **Filter: Subcontractors** — Naam report khud deti hai (applied.choices). Khaali = sab.
- **Filter: Works** — Naam report khud deti hai (applied.choices). Khaali = sab.
- **Filter: Search in rows** — The website's own search box for this table.

## 6. Example
> Test company ST7301 · period From the beginning to 13 Dec 2026 · Sites: Sab sites; Subcontractors: Sab subcontractors; Works: Sab works; Status: Sab
> Owner Home → 'Subcontract Report' kholta hai (pipeline `GET /api/owner-app/v1/reports/subcontract.report`).
> Screen par: Subcontract ki kimat = ₹1,27,11,630.00 · Bill (net) = ₹1,02,354.66 · Retention roka = ₹6,438.86 · Baaki (kimat − ab tak bill) = ₹1,26,13,417.25 · Katauti = ₹8,413.96 · Subcontractor paid = ₹0.00
> Table '1 subcontractor' ki pehli line: Subcontractor Ramesh hz24270, Type Labour Contractor, Subcontracts 82, Sites 1, Bills (ledger) ₹1,09,724.66
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**1 subcontractor** (ST7301, pehli 1 of 1 rows)

| Subcontractor | Type | Subcontracts | Sites | Bills (ledger) | Paid |
|---|---|---|---|---|---|
| Ramesh hz24270 | Labour Contractor | 82 | 1 | ₹1,09,724.66 | ₹0.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| From | `date_from` | date | — | — | — | — | Khaali = shuru se. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = sab sites. |
| Subcontractors | `parties` | multi | — | — | — | — | Naam report khud deti hai (applied.choices). Khaali = sab. |
| Works | `works` | multi | — | — | — | — | Naam report khud deti hai (applied.choices). Khaali = sab. |
| Status | `status` | choice | — | Sab, Chalu, Band | all | — |  |
| Search in rows | `q` | text | — | — | — | — | The website's own search box for this table. |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Company → Subcontractor → Subcontract
- Subcontract Report · one subcontractor — Ek subcontractor: ledger, subcontracts ke total, Subcontractor Statement PDF (block `file`), phir har subcontract ka card (kaam, haazri, bills).

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `operations.labour_register.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Subcontract na ho to 'In filters me koi subcontract nahi mila.' Report check: tiles = website; har subcontract ka Bill (net) jod = total; har subcontractor ka balance jod = total.

### Pipeline
- `GET /api/owner-app/v1/reports/subcontract.report`
- `GET /api/owner-app/v1/check/subcontract.report`

## 8. Checklist
- [ ] Home / Aur reports par 'Subcontract Report' sahi jagah (#46) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'From the beginning to 13 Dec 2026' dikhti hai.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Subcontractors' (`parties`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Works' (`works`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Status' (`status`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search in rows' (`q`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company' tap se khulta hai.
- [ ] Level 'Subcontractor' tap se khulta hai.
- [ ] Level 'Subcontract' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
