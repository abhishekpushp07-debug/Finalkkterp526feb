# Global history

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Settings → Global History · `/admin/audit-logs`

## 2. Mission
Company me hua har badlaav, naya sabse upar: kisne, kab, kya kiya (created / updated / deleted), kis module ke kis record par, kis IP se, aur har badle field ka purana aur naya maan.

## 3. Intention
Kisne kya badla, yeh pakadna; kisi ek record ki poori kahani dekhna.

## 4. Screenshots
![website laptop](../shots/global-history-laptop.jpg)
![website phone](../shots/global-history-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/global-history.jpg)

## 5. Definitions
- **Kaise padhein** — Sirf Owner aur Super Admin ke liye (website jaisa). 25-25 karke aata hai: agle panne ke liye table ke `page.after` ke dono maan (`before_time`, `before_id`) wapas bhejo. Har line ka `entity` us badlaav ke panne (`entities`) ki key hai, jisme badle hue fields hain. Password / PIN / token jaise fields ka maan kabhi nahi aata ('[hidden]' ya '[REDACTED]').
- **Table: Changes, newest first** — Columns: When, Who, Action, Module, Record ID, IP, Changed fields
- **Filter: Employee** — Khaali = sab employees.
- **Filter: Module** — Website par yeh likhne wala box hai (list nahi): record ki kism ka andar ka naam, jaise bills, payments, users. Khaali = sab.
- **Filter: Record ID** — Ek hi record ki history. Khaali = sab.

## 6. Example
> Test company ST7301 · period report ka apna period · Employee: Sab employees; Module: Sab; Record ID: Sab
> Owner Home → 'Global history' kholta hai (pipeline `GET /api/owner-app/v1/reports/global-history`).
> Table 'Changes, newest first' ki pehli line: When 12 Dec 2026, 10:56:51 pm, Who Step1 Owner, Action deleted, Module units, Record ID 5d383620-ee1f-4338-8c05-5af02b7045a5
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Changes, newest first** (ST7301, pehli 5 of 25 rows)

| When | Who | Action | Module | Record ID | IP |
|---|---|---|---|---|---|
| 12 Dec 2026, 10:56:51 pm | Step1 Owner | deleted | units | 5d383620-ee1f-4338-8c05-5af02b7045a5 | 127.0.0.1 |
| 12 Dec 2026, 10:56:51 pm | Step1 Owner | updated | units | 5d383620-ee1f-4338-8c05-5af02b7045a5 | 127.0.0.1 |
| 12 Dec 2026, 10:56:51 pm | Step1 Owner | created | units | 5d383620-ee1f-4338-8c05-5af02b7045a5 | 127.0.0.1 |
| 12 Dec 2026, 10:55:25 pm | Step1 Owner | created | salary_slips | 9f660390-0a8b-45c6-ab5f-0b7f0528c521 | 127.0.0.1 |
| 12 Dec 2026, 10:55:25 pm | Step1 Owner | updated | salary_slips | 11761f52-8089-455e-97eb-e2f21ff984d0 | 127.0.0.1 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Employee | `actor` | one | users | — | — | — | Khaali = sab employees. |
| Module | `module` | text | — | — | — | — | Website par yeh likhne wala box hai (list nahi): record ki kism ka andar ka naam, jaise bills, payments, users. Khaali = sab. |
| Record ID | `record_id` | text | — | — | — | — | Ek hi record ki history. Khaali = sab. |
| From | `date_from` | date | — | — | — | — |  |
| To | `date_to` | date | — | — | — | — |  |

Drill-only (app khud bhejta hai): `before_time`, `before_id`, `limit`

### Levels
Company → Change (changed fields)

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right website ka apna niyam. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na mile to 'No tracked changes match these filters.' Galat tareekh par 'Invalid date range'. Report check: pehle panne ke badlaav = website ke badlaav, usi kram me.

### Pipeline
- `GET /api/owner-app/v1/reports/global-history`
- `GET /api/owner-app/v1/check/global-history`

## 8. Checklist
- [ ] Home / Aur reports par 'Global history' sahi jagah (#55) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'report ka apna period' dikhti hai.
- [ ] Filter 'Employee' (`actor`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Module' (`module`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Record ID' (`record_id`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company' tap se khulta hai.
- [ ] Level 'Change (changed fields)' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
