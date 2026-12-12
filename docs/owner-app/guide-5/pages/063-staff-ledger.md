# Staff ledger

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Reports · `/salary/ledger` · website par: /salary → Staff Ledger

## 2. Mission
Ek staff ka salary haq, payment, advance aur baaki.

## 3. Intention
Ek staff ka salary haq, payment, advance aur baaki.

## 4. Screenshots
![website laptop](../shots/staff-ledger-laptop.jpg)
![website phone](../shots/staff-ledger-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/staff-ledger.jpg)

## 5. Definitions
- **Kaise padhein** — Closing balance = haq − paid (website ka). Status website ka (DUE / SETTLED / ADVANCE).
- **Salary entitled** — Screen ka figure · ST7301: ₹1,05,000.00
- **Paid (net)** — Screen ka figure · ST7301: ₹30,001.00
- **Salary payable** — Screen ka figure · ST7301: ₹74,999.00
- **Advance outstanding** — Screen ka figure · ST7301: ₹0.00
- **Closing balance** — Screen ka figure · ST7301: ₹74,999.00
- **Status** — Screen ka figure · ST7301: DUE
- **Table: Entries (6)** — Columns: Date, Ref, Kya, Site, Debit (haq), Credit (paid), Balance
- **Filter: Staff** — Zaroori. List `parties` ko `type=staff` ke saath maango (website ki salary staff list).
- **Filter: From** — Khaali = website ka apna shuru.
- **Filter: To** — Khaali = aaj.

## 6. Example
> Test company ST7301 · period report ka apna period · Staff: TEST P19 Staff 142113
> Owner Home → 'Staff ledger' kholta hai (pipeline `GET /api/owner-app/v1/reports/staff-ledger`?staff=b45ecbc7-a0d0-4f35-9aef-d1e47390aba2).
> Screen par: Salary entitled = ₹1,05,000.00 · Paid (net) = ₹30,001.00 · Salary payable = ₹74,999.00 · Advance outstanding = ₹0.00 · Closing balance = ₹74,999.00 · Status = DUE
> Table 'Entries (6)' ki pehli line: Date 2026-10-31, Ref 2026-10, Kya Salary 2026-10 entitlement, Site S1 Site, Debit (haq) ₹55,000.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Entries (6)** (ST7301, pehli 5 of 6 rows)

| Date | Ref | Kya | Site | Debit (haq) | Credit (paid) |
|---|---|---|---|---|---|
| 2026-10-31 | 2026-10 | Salary 2026-10 entitlement | S1 Site | ₹55,000.00 | ₹0.00 |
| 2026-11-28 | PAY00090/2026-27 | Salary paid (bank) | S1 Site | ₹0.00 | ₹10,000.00 |
| 2026-11-28 | PAY00091/2026-27 | Salary paid (bank) | S1 Site | ₹0.00 | ₹19,800.00 |
| 2026-11-28 | PAY00091/2026-27 | Individual TDS deposited with Govt · challan P19-CH 142113 | S1 Site | ₹0.00 | ₹200.00 |
| 2026-11-30 | 2026-11 | Salary 2026-11 entitlement | S1 Site | ₹50,000.00 | ₹0.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Staff | `staff` | one | parties | — | — | Haan | Zaroori. List `parties` ko `type=staff` ke saath maango (website ki salary staff list). |
| From | `date_from` | date | — | — | — | — | Khaali = website ka apna shuru. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Entry

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `finance.salary.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to 'Is filter me kuch nahi.'

### Pipeline
- `GET /api/owner-app/v1/reports/staff-ledger`
- `GET /api/owner-app/v1/check/staff-ledger`

## 8. Checklist
- [ ] Home / Aur reports par 'Staff ledger' sahi jagah (#63) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'report ka apna period' dikhti hai.
- [ ] Filter 'Staff' (`staff`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
