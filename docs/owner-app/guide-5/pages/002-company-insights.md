# Company Insights

_App Phase 0 · Gold (reports & books) · Company Report aur Current Insights_

## 1. Kahan hai
Home → Company Report aur Current Insights · `/dashboard?insights=1` · website par: Home → Company Insights (/dashboard → Insights)

## 2. Mission
Company ke saare KPI card ek jagah, 3 tab me: Financials, Status, Ad-Hoc. Har card ek number hai; card par tap se uska popup khulta hai.

## 3. Intention
Poori company ka revenue, kharcha, profit, dues, finance ek nazar me; aur kisi bhi number ke peeche jaana.

## 4. Screenshots
![website laptop](../shots/company-insights-laptop.jpg)
![website phone](../shots/company-insights-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/company-insights.jpg)

## 5. Definitions
- **Kaise padhein** — Har card ka number us period ka hai jo upar likha hai (khaali = is financial year ka 1 April se aaj). 'Dues' aur 'Total Dues' wale card hamesha shuru se aaj tak hain. Card ka formula us ke popup me likha hai. Bills + Suppliers + Parties + Expense wale card website par 'Current Reports' me saath dikhte hain.
- **Gross Govt Receipt** — Screen ka figure · ST7301: ₹2,51,450.00
- **Retention Held (not income yet)** — Screen ka figure · ST7301: ₹3,810.00
- **Net Govt Receipt** — Screen ka figure · ST7301: ₹2,39,860.00
- **GST Deduction** — Screen ka figure · ST7301: ₹180.00
- **TDS Deduction** — Screen ka figure · ST7301: ₹1,690.00
- **Other Deductions** — Screen ka figure · ST7301: ₹6,760.00
- **Retention / Refund Received (Income)** — Screen ka figure · ST7301: ₹850.00
- **Concurrent Supplier Report (133 suppliers)** — Screen ka figure · ST7301: 133
- **Concurrent Site Report (Site-wise)** — Screen ka figure · ST7301: 0
- **Concurrent Party (Except Suppliers) (762 parties)** — Screen ka figure · ST7301: 762
- **Concurrent Party Report (Site-wise)** — Screen ka figure · ST7301: 0
- **Aggregate All Expense Report** — Screen ka figure · ST7301: ₹98,46,776.20
- **Special Expense (Budget, alag se)** — Screen ka figure · ST7301: ₹0.00
- **Total Expense with Special Expense** — Screen ka figure · ST7301: ₹98,46,776.20
- **Total Supplier Bills (excl. Transfer)** — Screen ka figure · ST7301: ₹77,84,163.02
- **Total Payment — Government** — Screen ka figure · ST7301: ₹45,784.00
- **Filter: From** — Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj).
- **Filter: To** — From ke saath hi bharein: dono ya koi nahi.

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026
> Owner Home → 'Company Insights' kholta hai (pipeline `GET /api/owner-app/v1/reports/company-insights`).
> Screen par: Gross Govt Receipt = ₹2,51,450.00 · Retention Held (not income yet) = ₹3,810.00 · Net Govt Receipt = ₹2,39,860.00 · GST Deduction = ₹180.00 · TDS Deduction = ₹1,690.00 · Other Deductions = ₹6,760.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| From | `date_from` | date | — | — | — | — | Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj). |
| To | `date_to` | date | — | — | — | — | From ke saath hi bharein: dono ya koi nahi. |

### Levels
Company (cards) → Card popup → Group (site / party) → Entry
- Company Insights · card detail — Ek card ka matlab, formula, data source, formula ke tukde aur site-wise breakdown.
- Company Insights · card popup (27 cards) — Card ke peeche ka popup: upar total, phir groups (site / party / staff / item ke hisaab se), aur group kholne par us ki entries.
- Concurrent Supplier Report — Har supplier ka period ka hisaab: Bill Value, Paid, Period Status, aur ant tak ka Balance; supplier kholne par site-wise.
- Concurrent Party (Except Suppliers) — Supplier ke alawa har party (staff, lender, contractor ...) ka period ka hisaab, type ke hisaab se.
- Concurrent Site Report — Har site par kaam kar rahe suppliers ka hisaab: site ka total aur us ke andar har supplier.
- Concurrent Party Report (Site-wise) — Har party (har type) ka period ka hisaab, aur us ke andar site-wise.
- Loan Aggregate Report — Har chalu loan ki aaj ki sthiti: principal, outstanding, interest bana / dena baaki / diya, agli due date.
- Aggregate All Expense — Period ka har kharche ka head (Bills, payments, P2, interest, Daily Kharch, wallet, salary, Govt) jo jud kar Total Expense banta hai.

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.simple_reports.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Site-limited user ko yeh report suchi me nahi aati (website bhi mana karti hai: 'Company detailed analysis needs company-wide access'). Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number.

### Pipeline
- `GET /api/owner-app/v1/reports/company-insights`
- `GET /api/owner-app/v1/check/company-insights`

## 8. Checklist
- [ ] Home / Aur reports par 'Company Insights' sahi jagah (#2) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (cards)' tap se khulta hai.
- [ ] Level 'Card popup' tap se khulta hai.
- [ ] Level 'Group (site / party)' tap se khulta hai.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
