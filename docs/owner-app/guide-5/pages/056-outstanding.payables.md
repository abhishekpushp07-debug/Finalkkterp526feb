# Outstanding Payables

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Payables · `/outstanding/payables`

## 2. Mission
Har party ko kitna dena baaki: billed, paid, pending, kitne din se.

## 3. Intention
Har party ko kitna dena baaki: billed, paid, pending, kitne din se.

## 4. Screenshots
![website laptop](../shots/outstanding.payables-laptop.jpg)
![website phone](../shots/outstanding.payables-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/outstanding.payables.jpg)

## 5. Definitions
- **Kaise padhein** — Pending = Billed − Paid (website ka hi). Line dabao = party ka ledger.
- **Total pending** — Screen ka figure · ST7301: ₹62,53,693.83
- **Parties** — Screen ka figure · ST7301: 164
- **Table: By type (8)** — Columns: Type, Parties, Pending
- **Table: Parties (164)** — Columns: Party, Type, Sites, Billed, Paid, Pending, Age (days)
- **Filter: Sites** — Khaali = har site.
- **Filter: Party types** — Khaali = sab.
- **Filter: From** — Khaali = website ka apna shuru.
- **Filter: To** — Khaali = aaj.

## 6. Example
> Test company ST7301 · period report ka apna period
> Owner Home → 'Outstanding Payables' kholta hai (pipeline `GET /api/owner-app/v1/reports/outstanding.payables`).
> Screen par: Total pending = ₹62,53,693.83 · Parties = 164
> Table 'By type (8)' ki pehli line: Type Test P24 Kiraya, Parties 4, Pending ₹17,46,517.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**By type (8)** (ST7301, pehli 5 of 8 rows)

| Type | Parties | Pending |
|---|---|---|
| Test P24 Kiraya | 4 | ₹17,46,517.00 |
| Test P25 Consultant | 5 | ₹9,93,220.00 |
| Supplier | 56 | ₹29,11,217.07 |
| Labour Contractor | 66 | ₹4,08,548.66 |
| Test P23 Transporter | 10 | ₹1,73,653.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Khaali = har site. |
| Party types | `party_types` | multi | party-types | — | — | — | Khaali = sab. |
| From | `date_from` | date | — | — | — | — | Khaali = website ka apna shuru. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Company (tiles) → Type → Party

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `operations.outstanding.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to 'Is filter me kuch nahi.'

### Pipeline
- `GET /api/owner-app/v1/reports/outstanding.payables`
- `GET /api/owner-app/v1/check/outstanding.payables`

## 8. Checklist
- [ ] Home / Aur reports par 'Outstanding Payables' sahi jagah (#56) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'report ka apna period' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Party types' (`party_types`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Type' tap se khulta hai.
- [ ] Level 'Party' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
