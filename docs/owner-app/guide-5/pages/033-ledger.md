# Individual Ledger

_App Phase 0 · Gold (reports & books) · Books aur hisaab_

## 1. Kahan hai
Menu → Ledgers · `/ledgers`

## 2. Mission
Ek Individual (Supplier, Subcontractor, Labour, Lender, Staff ya koi bhi type) ka poora khaata: opening, har Debit / Credit entry, chalta balance, closing.

## 3. Intention
Kisi ek party ka poora len-den aur aaj ka baaki dekhna.

## 4. Screenshots
![website laptop](../shots/ledger-laptop.jpg)
![website phone](../shots/ledger-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/ledger.jpg)

## 5. Definitions
- **Kaise padhein** — Opening Balance + Debits − Credits = Closing Balance (proof ki line me likha aata hai). Plus (Dr) = hum par dena; minus (Cr) = unke paas hamara advance. Staff ke liye Salary payable / Advance outstanding ke card; Lender ke liye Principal outstanding / Interest unpaid / Prepaid interest ke card aur har loan ka milaan. Supplier ke liye Net cash paid / Held retention / Tax payable (Individual TDS; yeh Govt ko jaata hai).
- **Advance Paid** — ▼ They owe us · ST7301: ₹300.00
- **Opening Balance** — Settled · ST7301: ₹0.00
- **Debits (Dr)** — Liability increases / contras · ST7301: ₹0.00
- **Credits (Cr)** — Payments / noncash reductions · ST7301: ₹300.00
- **Net cash paid** — Payments minus refunds · ST7301: ₹300.00
- **Held retention** — Not a second expense · ST7301: ₹0.00
- **Tax payable** — Separate from supplier cash · ST7301: ₹0.00
- **Closing Balance** — Cr — They Owe · ST7301: ₹300.00
- **Table: Transactions (1)** — Columns: Date, Reference, Type, Site, Source / event, Debit, Credit, Balance, Dr / Cr, Remarks
- **Filter: Party** — Zaroori. Kisi bhi type ka Individual: Supplier, Contractor, Labour, Lender, Staff ya koi bhi. List ko `type` se chhota kar sakte ho (website par 'Party type').
- **Filter: Sites** — Koi site na chuno = All Sites.
- **Filter: From** — Khaali = is financial year ki 1 April ('This FY').
- **Filter: To** — Khaali = aaj.
- **Filter: All Time** — 1 = shuru se; `date_from` nahi lagta.
- **Filter: Newest first** — Guide 5.0 parity: website ka 'Newest first' — 1 = sabse nayi entry upar.

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Party: GST; Sites: All Sites
> Owner Home → 'Individual Ledger' kholta hai (pipeline `GET /api/owner-app/v1/reports/ledger`?party=39a40383-46c5-53c6-94ce-cf231ce1865b).
> Screen par: Advance Paid = ₹300.00 · Opening Balance = ₹0.00 · Debits (Dr) = ₹0.00 · Credits (Cr) = ₹300.00 · Net cash paid = ₹300.00 · Held retention = ₹0.00
> Table 'Transactions (1)' ki pehli line: Date 2026-12-09, Reference PAY01230/2026-27, Type Payment, Site S1 Site 230741, Source / event Party bank payment
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Transactions (1)** (ST7301, pehli 1 of 1 rows)

| Date | Reference | Type | Site | Source / event | Debit |
|---|---|---|---|---|---|
| 2026-12-09 | PAY01230/2026-27 | Payment | S1 Site 230741 | Party bank payment | — |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Party | `party` | one | parties | — | — | Haan | Zaroori. Kisi bhi type ka Individual: Supplier, Contractor, Labour, Lender, Staff ya koi bhi. List ko `type` se chhota kar sakte ho (website par 'Party type'). |
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = All Sites. |
| From | `date_from` | date | — | — | — | — | Khaali = is financial year ki 1 April ('This FY'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| All Time | `all_time` | flag | — | — | False | — | 1 = shuru se; `date_from` nahi lagta. |
| Newest first | `newest` | flag | — | — | False | — | Guide 5.0 parity: website ka 'Newest first' — 1 = sabse nayi entry upar. |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Individual → Entry (100 per page)

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `operations.ledgers.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Party na chuni ho to 'Select a party'. Adhoora itihaas ho to website ki chetavni ki line. Report check: opening + debit − credit = closing; cards = website.

### Pipeline
- `GET /api/owner-app/v1/reports/ledger`
- `GET /api/owner-app/v1/check/ledger`

## 8. Checklist
- [ ] Home / Aur reports par 'Individual Ledger' sahi jagah (#33) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Party' (`party`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'All Time' (`all_time`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Newest first' (`newest`) website jaisa: same choices, same default, same result.
- [ ] Level 'Individual' tap se khulta hai.
- [ ] Level 'Entry (100 per page)' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
