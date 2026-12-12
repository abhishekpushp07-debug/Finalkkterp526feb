# Company Report (Current Status)

_App Phase 0 · Gold (reports & books) · Company Report aur Current Insights_

## 1. Kahan hai
Home → Company Report aur Current Insights · `/company-report`

## 2. Mission
Company aur har site ka poora haal ek card me: kitna bill, kitna kharcha, kitna aaya, aur ant me Status (income − expense).

## 3. Intention
Roz subah ek nazar me dekhna ki company aur har site fayde me hai ya ghaate me, aur paisa kis tab me ja raha hai.

## 4. Screenshots
![website laptop](../shots/current-status-laptop.jpg)
![website phone](../shots/current-status-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/current-status.jpg)

## 5. Definitions
- **Kaise padhein** — Status = Recognised Govt Revenue + Other Income + Site transfer income − Total Expense. Total Expense = Bill Value + Total expense excl suppl + Site transfer kharcha. 'Supplier payment', 'Advance to Supplier' aur 'FD / BG' sirf jaankari hain, kisi jod me nahi. Har site card ka jod Company card se milta hai, sirf site transfer ko chhod kar (dikhayi gayi sites ke beech ka transfer company card par cancel hota hai). 'Recognised Income' = Recognised Govt Revenue + Income from Source (yeh jod website ki screen khud lagati hai; pipeline wahi jod deta hai).
- **Net Status** — Screen ka figure · ST7301: −₹95,64,686.70
- **Recognised Income** — Screen ka figure · ST7301: ₹2,82,089.50
- **Total Expense** — Bills + payments + other + transfer kharcha (supplier advance sirf jaankari) · ST7301: ₹98,46,776.20
- **Current Status** — Recognised income + transfer income − expense · ST7301: −₹95,64,686.70
- **Active Sites** — Screen ka figure · ST7301: 7
- **Bill Value** — Screen ka figure · ST7301: ₹77,84,163.02
- **Advance to Supplier** — Screen ka figure · ST7301: ₹1,90,451.00
- **Non-supplier payments** — Screen ka figure · ST7301: ₹8,62,820.50
- **Other cost** — Screen ka figure · ST7301: ₹11,99,792.68
- **PC** — Screen ka figure · ST7301: ₹0.00
- **Total expense excl suppl** — Screen ka figure · ST7301: ₹20,62,613.18
- **Site transfer kharcha** — Screen ka figure · ST7301: ₹0.00
- **Total Expense** — Screen ka figure · ST7301: ₹98,46,776.20
- **Site transfer income** — Screen ka figure · ST7301: ₹0.00
- **Gross Received** — Screen ka figure · ST7301: ₹2,51,450.00
- **Income from Source** — Screen ka figure · ST7301: ₹34,099.50
- **Cheque Received** — Screen ka figure · ST7301: ₹2,39,860.00
- **Table: All cards side by side** — Columns: #, Card, Status, Bill Value, Advance to Supplier (sirf jaankari), Non-supplier payments, Other cost, PC, Total expense excl suppl, Site transfer kharcha, Total Expense, Site transfer income, Gross Received, Income from Source, Cheque Received, Retention Money, Retention Outstanding, Jama (wapas lena hai) (sirf jaankari), P2 Receivables, BG Amount, Interest Accrued (sirf jaankari), Supplier payment (sirf jaankari), Salary earned (sirf baaki), Salary paid, Salary TDS jama (kharcha − paid), Status · cash-salary comparison
- **Filter: Site Filter** — Koi site na chuno = All Sites.
- **Filter: From** — Khaali = is financial year ka 1 April.
- **Filter: To** — Khaali = aaj.

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Site Filter: All Sites
> Owner Home → 'Company Report (Current Status)' kholta hai (pipeline `GET /api/owner-app/v1/reports/current-status`).
> Screen par: Net Status = −₹95,64,686.70 · Recognised Income = ₹2,82,089.50 · Total Expense = ₹98,46,776.20 · Current Status = −₹95,64,686.70 · Active Sites = 7 · Bill Value = ₹77,84,163.02
> Table 'All cards side by side' ki pehli line: # —, Card Grand Total · 7 sites, Status −₹95,64,686.70, Bill Value ₹77,84,163.02, Advance to Supplier (sirf jaankari) ₹1,90,451.00
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**All cards side by side** (ST7301, pehli 5 of 8 rows)

| # | Card | Status | Bill Value | Advance to Supplier (sirf jaankari) | Non-supplier payments |
|---|---|---|---|---|---|
| — | Grand Total · 7 sites | −₹95,64,686.70 | ₹77,84,163.02 | ₹1,90,451.00 | ₹8,62,820.50 |
| 1 | Lock Test Site | ₹80,158.58 | ₹0.00 | ₹0.00 | ₹0.00 |
| 2 | S1 Site | −₹97,56,804.66 | ₹77,55,641.02 | ₹1,90,451.00 | ₹8,57,465.50 |
| 3 | S1 Site 230741 | −₹12,667.62 | ₹20,722.00 | ₹0.00 | ₹5,300.00 |
| 4 | TEST P13 Photo Site | −₹1,800.00 | ₹1,800.00 | ₹0.00 | ₹0.00 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Site Filter | `sites` | multi | sites | — | — | — | Koi site na chuno = All Sites. |
| From | `date_from` | date | — | — | — | — | Khaali = is financial year ka 1 April. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |

### Levels
Company → Site → Tab (entries) → Entry
- Current Status · entries behind a tab — Card ke kisi ek tab (jaise Bill Value, Other cost) ke peeche ki har entry, uske formula aur total ke saath.
- Current Status · FD / BG (sirf jaankari) — Card par dikhne wali chalu FD aur BG ki list, aaj ki sthiti me: rakam, roki / khuli, maturity / expiry, din baaki.

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `reports.dashboard.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Website ka address 200 na de to saaf line aati hai. 'Report check' me: company card ka Status = Active + Inactive segment; har site ke Bill Value / Gross Received ka jod = company card.

### Pipeline
- `GET /api/owner-app/v1/reports/current-status`
- `GET /api/owner-app/v1/check/current-status`

## 8. Checklist
- [ ] Home / Aur reports par 'Company Report (Current Status)' sahi jagah (#1) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'Site Filter' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company' tap se khulta hai.
- [ ] Level 'Site' tap se khulta hai.
- [ ] Level 'Tab (entries)' tap se khulta hai.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
