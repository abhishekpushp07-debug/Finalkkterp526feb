# Outstanding Receivables

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Menu → Receivables · `/outstanding/receivables`

## 2. Mission
Kis se kitna aana baaki: P2, party receivables, Govt RA bills.

## 3. Intention
Kis se kitna aana baaki: P2, party receivables, Govt RA bills.

## 4. Screenshots
![website laptop](../shots/outstanding.receivables-laptop.jpg)
![website phone](../shots/outstanding.receivables-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/outstanding.receivables.jpg)

## 5. Definitions
- **Kaise padhein** — Pending = Expected − Received. Govt ke TDS / GST / other cut kharcha hain, pending nahi.
- **Total pending** — Screen ka figure · ST7301: ₹1,96,200.00
- **Entries** — Screen ka figure · ST7301: 52
- **Govt pending** — Screen ka figure · ST7301: ₹6,010.00
- **Recoverable now** — Screen ka figure · ST7301: ₹0.00
- **Tax credit** — Screen ka figure · ST7301: ₹2,020.00
- **Refundable** — Screen ka figure · ST7301: ₹4,010.00
- **Non-refundable (kharcha)** — Screen ka figure · ST7301: ₹6,260.00
- **Retention due** — Screen ka figure · ST7301: ₹0.00
- **Retention deferred** — Screen ka figure · ST7301: ₹4,010.00
- **TE held** — Screen ka figure · ST7301: ₹0.00
- **Table: By type (2)** — Columns: Type, Entries, Pending
- **Table: Receivables (52)** — Columns: Source, Type, Site, Expected, Received, Pending, Age (days)
- **Table: Govt bills (RA) (36)** — Columns: Receipt no., RA bill, Date, Site, Expected, Received, Tax credit, Non-refundable, Refundable, Retention due, Retention deferred, Pending
- **Filter: Sites** — Khaali = har site.
- **Filter: Receivable types** — Khaali = sab.
- **Filter: From** — Khaali = website ka apna shuru.
- **Filter: To** — Khaali = aaj.

## 6. Example
> Test company ST7301 · period report ka apna period
> Owner Home → 'Outstanding Receivables' kholta hai (pipeline `GET /api/owner-app/v1/reports/outstanding.receivables`).
> Screen par: Total pending = ₹1,96,200.00 · Entries = 52 · Govt pending = ₹6,010.00 · Recoverable now = ₹0.00 · Tax credit = ₹2,020.00 · Refundable = ₹4,010.00
> Table 'By type (2)' ki pehli line: Type P2, Entries 48, Pending ₹1,90,190.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**By type (2)** (ST7301, pehli 2 of 2 rows)

| Type | Entries | Pending |
|---|---|---|
| P2 | 48 | ₹1,90,190.00 |
| Government | 4 | ₹6,010.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Sites | `sites` | multi | sites | — | — | — | Khaali = har site. |
| Receivable types | `receivable_types` | multi | party-types | — | — | — | Khaali = sab. |
| From | `date_from` | date | — | — | — | — | Khaali = website ka apna shuru. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Company (tiles) → Type → Entry → Govt bill

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `operations.outstanding.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to 'Is filter me kuch nahi.'

### Pipeline
- `GET /api/owner-app/v1/reports/outstanding.receivables`
- `GET /api/owner-app/v1/check/outstanding.receivables`

## 8. Checklist
- [ ] Home / Aur reports par 'Outstanding Receivables' sahi jagah (#57) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'report ka apna period' dikhti hai.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Receivable types' (`receivable_types`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Type' tap se khulta hai.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Level 'Govt bill' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
