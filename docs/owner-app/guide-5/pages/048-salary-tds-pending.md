# Salary TDS — Govt ko dena baaki

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Audit → TDS Register · `/reports/tds-register` · website par: /reports/tds-register → Salary TDS → Deposit Salary TDS (list)

## 2. Mission
Har salary slip jiska Salary TDS aaj tak Govt ko jama nahi hua: staff, mahina, site, rakam, aur jama kyun nahi ho sakta (agar ruka hai).

## 3. Intention
Salary TDS jama karne se pehle dekhna ki kitna aur kis-kis ka baaki hai.

## 4. Screenshots
![website laptop](../shots/salary-tds-pending-laptop.jpg)
![website phone](../shots/salary-tds-pending-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/salary-tds-pending.jpg)

## 5. Definitions
- **Kaise padhein** — Total = lines ka jod. Yeh aaj tak ka haal hai (koi period nahi). Jama karna (challan, bank) website se hota hai; app se nahi.
- **Salary TDS to deposit** — Screen ka figure · ST7301: ₹1,16,420.20
- **Slips** — 75 abhi jama ho sakti hain · ST7301: 148
- **Mahine** — Screen ka figure · ST7301: 3
- **Table: 148 slips** — Columns: Staff, Salary month, Site, Designation, Cut on, Salary TDS to deposit, Haal
- **Filter: Salary month** — Khaali = sab mahine. Chunne ke liye `applied.choices.month` (sirf woh mahine jinka TDS baaki hai).
- **Filter: Search in rows** — The website's own search box for this table.

## 6. Example
> Test company ST7301 · period Aaj tak (13 Dec 2026) · Salary month: Sab mahine
> Owner Home → 'Salary TDS — Govt ko dena baaki' kholta hai (pipeline `GET /api/owner-app/v1/reports/salary-tds-pending`).
> Screen par: Salary TDS to deposit = ₹1,16,420.20 · Slips = 148 · Mahine = 3
> Table '148 slips' ki pehli line: Staff TEST T1 A fixed 05003953, Salary month Sep 2026, Site S1 Site, Designation Supervisor, Cut on 2026-09-30
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**148 slips** (ST7301, pehli 5 of 100 rows)

| Staff | Salary month | Site | Designation | Cut on | Salary TDS to deposit |
|---|---|---|---|---|---|
| TEST T1 A fixed 05003953 | Sep 2026 | S1 Site | Supervisor | 2026-09-30 | ₹1,500.00 |
| TEST T1 A fixed 05010823 | Sep 2026 | S1 Site | Supervisor | 2026-09-30 | ₹1,500.00 |
| TEST T1 A fixed 05050255 | Sep 2026 | S1 Site | Supervisor | 2026-09-30 | ₹1,500.00 |
| TEST T1 A fixed 29160158 | Sep 2026 | S1 Site | Supervisor | 2026-09-30 | ₹1,500.00 |
| TEST T1 A fixed 29164716 | Sep 2026 | S1 Site | Supervisor | 2026-09-30 | ₹1,500.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Salary month | `month` | one | — | — | — | — | Khaali = sab mahine. Chunne ke liye `applied.choices.month` (sirf woh mahine jinka TDS baaki hai). |
| Search in rows | `q` | text | — | — | — | — | The website's own search box for this table. |

Drill-only (app khud bhejta hai): `offset`, `limit`

### Levels
Company → Slip

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `finance.salary.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch baaki na ho to 'Is mahine ka koi Salary TDS jama karna baaki nahi.' Report check: total = website; lines ka jod = total.

### Pipeline
- `GET /api/owner-app/v1/reports/salary-tds-pending`
- `GET /api/owner-app/v1/check/salary-tds-pending`

## 8. Checklist
- [ ] Home / Aur reports par 'Salary TDS — Govt ko dena baaki' sahi jagah (#48) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'Aaj tak (13 Dec 2026)' dikhti hai.
- [ ] Filter 'Salary month' (`month`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Search in rows' (`q`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company' tap se khulta hai.
- [ ] Level 'Slip' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
