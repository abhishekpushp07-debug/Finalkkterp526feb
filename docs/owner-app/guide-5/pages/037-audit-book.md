# Audit (CA)

_App Phase 0 · Gold (reports & books) · Aur reports_

## 1. Kahan hai
Audit → Audit (CA) · `/audit-book`

## 2. Mission
Sirf wahi jo sarkar ko dikhaya jaata hai: GST wale bills, bank se diya paisa, aaya paisa — section-wise; aur Bank Book se milaan.

## 3. Intention
CA ko dene se pehle khud dekhna ki Audit me kya hai aur kya chhoota (Left out — sirf Owner / Super Admin).

## 4. Screenshots
![website laptop](../shots/audit-book-laptop.jpg)
![website phone](../shots/audit-book-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/audit-book.jpg)

## 5. Definitions
- **Kaise padhein** — 'Bank Book check' batata hai ki Audit ka bank ka jod Bank Book se milta hai ya nahi. 'Left out' ki list sirf Owner aur Super Admin ko dikhti hai. Tally export aur 'Share with CA' kaam ke button hain, report nahi — app me nahi hain.
- **Money paid (in Audit)** — Bank ₹84,00,027.18 · Cash ₹0.00 · Wallet ₹87.00 · ST7301: ₹86,88,614.18
- **Money received (in Audit)** — Govt gross ₹2,51,450.00 · Govt TDS ₹1,690.00 · GST ₹180.00 · Retention ₹3,810.00 · ST7301: ₹2,53,500.50
- **Bills with GST** — 217 bills · GST ₹3,88,339.02 · ST7301: ₹28,91,889.01
- **Interest paid from account** — Screen ka figure · ST7301: ₹913.00
- **Bank Book check** — Bank received ₹3,43,450.50 − paid ₹84,00,027.18 = -₹80,56,576.68; Bank Book says -₹80,56,576.68. · ST7301: Matches the Bank Book
- **CA Master Book** — Summary, GST, TDS with Govt, payments, salary, Govt receipts, bank, loans · ST7301: 10 chapters
- **Table: In Audit** — Columns: Group, Section, Rule, Entries, Total, Break-up
- **Table: Left out** — Columns: Group, Section, Rule, Entries, Total, Break-up
- **Filter: From** — Khaali = is financial year ki 1 April ('Is saal').
- **Filter: To** — Khaali = aaj.
- **Filter: Sites** — Koi site na chuno = sab sites.

## 6. Example
> Test company ST7301 · period 01 Apr 2026 to 13 Dec 2026 · Sites: All sites
> Owner Home → 'Audit (CA)' kholta hai (pipeline `GET /api/owner-app/v1/reports/audit-book`).
> Screen par: Money paid (in Audit) = ₹86,88,614.18 · Money received (in Audit) = ₹2,53,500.50 · Bills with GST = ₹28,91,889.01 · Interest paid from account = ₹913.00 · Bank Book check = Matches the Bank Book · CA Master Book = 10 chapters
> Table 'In Audit' ki pehli line: Group Bills, Section Bills with GST, Rule A bill is in Audit when it has GST, or when its Audit switch is ON., Entries 217, Total ₹28,91,889.01
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**In Audit** (ST7301, pehli 5 of 13 rows)

| Group | Section | Rule | Entries | Total | Break-up |
|---|---|---|---|---|---|
| Bills | Bills with GST | A bill is in Audit when it has GST, or when its Audit switch is ON. | 217 | ₹28,91,889.01 | Before GST ₹25,03,549.99 · GST ₹3,88,339.02 · Has GST · 175 · ₹27,35,289.01 · Audit switch is ON · 42 · ₹1,56,600.00 |
| Bills | Challans with GST (bill not made yet) | Same rule as bills. Shown apart and never added to the Bills total. | 7 | ₹7,281.40 | Before GST ₹6,239.55 · GST ₹1,041.85 |
| Money paid | Supplier and other party payments | Only payments made from a bank account. | 503 | ₹50,27,511.00 | Supplier · 410 · ₹49,76,191.00 · Government · 75 · ₹45,784.00 · Tax office · 2 · ₹5,300.00 · Test p24 kiraya · 7 · ₹119.00 · Test p23 transporter · 9 · ₹117.00 |
| Money paid | Subcontractor payments | Every payment: bank, cash and wallet. Taken as inclusive of GST. | 123 | ₹323.50 | — |
| Money paid | Labour payments | Every payment: bank, cash and wallet. Taken as inclusive of GST. | 108 | ₹7,39,950.00 | — |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| From | `date_from` | date | — | — | — | — | Khaali = is financial year ki 1 April ('Is saal'). |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = sab sites. |

### Levels
Company → Section → Entry
- Audit (CA) · one section — Ek section ki entries, website ke apne columns ke saath.
- CA Master Book — CA ke liye poori kitaab, 10 chapters: Summary, GST Purchase Register, GST with Govt, TDS with Govt, Party-wise payments, Expenses, Salary, Govt receipts, Bank summary, Loans / BG / FD.

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `finance.audit_book.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Haq na ho to 403. Report check: tiles = website; sections ke jod = section ke andar ka jod.

### Pipeline
- `GET /api/owner-app/v1/reports/audit-book`
- `GET /api/owner-app/v1/check/audit-book`

## 8. Checklist
- [ ] Home / Aur reports par 'Audit (CA)' sahi jagah (#37) aur sahi naam se.
- [ ] Default filters se khulta hai; period line '01 Apr 2026 to 13 Dec 2026' dikhti hai.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company' tap se khulta hai.
- [ ] Level 'Section' tap se khulta hai.
- [ ] Level 'Entry' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
