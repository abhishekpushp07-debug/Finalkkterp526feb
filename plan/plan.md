# धर्म phone app: 25 nayi reports ("Naye reports" batch)

Phone par pehli 50 reports ke saath 25 aur zaroori reports aayengi: site ka faayda, profit, loan, FD/BG, tax, party/supplier, stock aur salary.
Yeh reports website par pehle se bani hain, isliye phone par wahi number aayenge, bas nayi jagah par.

## Kiske liye
- **Owner:** ek nazar mein site ka faayda, profit, loan ka byaaj, FD maturity, aur tax kitna baaki hai, yeh dekhna.
- **Accountant / manager:** party, supplier, salary aur stock ka hisaab phone par.
- **Limited staff:** sirf woh reports dikhengi jinki website par permission hai.
- **App agent (Android app banane wala):** 25 reports ki poori guide aur nayi 5.2 PDF, ZIP mein.

## Core features aur experience

### Home par alag "Naye reports" khaana
- Home par ek naya khaana **"Naye reports"** aayega. Pehle wali 50 reports aur Home ki 35 lines jaisi hain waisi rahengi.
- Khaane ke sabse upar **"Important"** hissa hoga, jismein 8 sabse zaroori reports pehle dikhengi. Baaki 17 reports neeche group mein hongi.

### 25 reports

**Important (8):**
| # | Report | Kya batati hai |
|---:|---|---|
| 1 | Site Performance | Har site ka kharcha, aamdani aur faayda |
| 2 | Simple Gross Profit | Company ka gross profit |
| 3 | Simple Net Profit | Saare kharche ke baad asli profit |
| 4 | Profitability Analysis | Site / kaam ke hisaab se profit |
| 5 | Loan & Interest | Kitna loan baaki hai aur kitna byaaj |
| 6 | Tax Summary (GST + TDS) | GST aur TDS kitna bana, kitna bhara, kitna baaki |
| 7 | FD Maturity Calendar | Kaun si FD kab pakegi |
| 8 | Low Stock Alert | Kaunsa material khatam hone wala hai |

**Baaki 17:**
| # | Report | Group |
|---:|---|---|
| 9 | Govt Receipts Analysis (RA) | Paisa / Profit |
| 10 | Detailed Company Analysis | Paisa / Profit |
| 11 | Bank Reconciliation | Paisa / Profit |
| 12 | Cost Analysis | Site |
| 13 | Material vs Budget | Site |
| 14 | Site Cost Split | Site |
| 15 | Next 30/60/90 Day Need vs Stock | Site / Stock |
| 16 | Lender Statements (monthly) | Loan, FD/BG, Tax |
| 17 | FD Summary | Loan, FD/BG, Tax |
| 18 | BG Summary | Loan, FD/BG, Tax |
| 19 | Salary TDS: Govt ko dena baaki | Loan, FD/BG, Tax |
| 20 | Party Summary | Party / Supplier |
| 21 | Supplier Analysis | Party / Supplier |
| 22 | Supplier Rate Compare | Party / Supplier |
| 23 | In Transit (raaste mein material) | Stock |
| 24 | Salary Payment Status | Salary |
| 25 | Site-wise Salary Cost | Salary |

### "दिखाओ" ke doosre roop
Yeh 25 mein nahi gine jaate. Inmein wahi paisa doosre tareeke se dikhta hai:

| Report | दिखाओ mein |
|---|---|
| Loan & Interest | Loans Register |
| FD Summary | FD Ledger, FD Linked to BG |
| BG Summary | BG Charges Register |
| Salary Payment Status | Salary Payments Register |
| Site Performance | Project Overview |

### Baaki kaam
- **Permission website jaisi:** jise website par report dekhne ki ijazat nahi, use phone par bhi nahi dikhegi.
- **Pehle se pakdi do dikkatein isi batch mein theek hongi:**
  - Labour staff ko unke Subcontract cards dikhne lagenge.
  - "Aur reports" se kholi report mein uske "दिखाओ" roop bhi milenge.
- **Record:** report list ki file badlegi. Usme 50 + 25 = 75 reports phone par dikhengi, aur baaki ~112 "baad mein" ke record mein rahengi. Website par koi report hatayi nahi jayegi.
- **Guide 5.2:** app agent ko nayi guide milegi. ZIP mein ab nayi 5.2 PDF jayegi, purani 5.0 nahi. Purani PDF history ke liye rakhi rahegi.
- **Check everything:** aapke faisle ke mutabik yeh 25 abhi isme **nahi** hongi. Background check banne ke baad judengi. Release se pehle har nayi report ka number ek baar website se milaaya jayega.

## User flow
1. Owner PIN dalkar Home kholta hai. Purane khaane waise hi hain, ek naya khaana **"Naye reports"** dikhta hai.
2. Khaana kholte hi upar **Important** mein 8 reports, neeche baaki group mein.
3. Report kholne par wahi filters, tiles, table aur Excel/PDF milte hain jo pehli 50 mein hain. Jahan doosre roop hain, wahan "दिखाओ" bhi.
4. Limited staff ko khaane mein sirf unki permission wali reports dikhti hain. Ek bhi report na ho to khaana nahi dikhta.
5. App agent guide ZIP download karta hai: andar 5.2 PDF, 25 reports ki list aur unke jawab ke namoone.

## UI/UX feel
- Pehli 50 jaisa hi roop: Light/Dark, kaanch wale cards, website ke `tone` wale rang. Koi naya design nahi.
- "Important" hissa thoda ubhra hua dikhega (bade cards ya upar ki ek line), taaki zaroori reports turant dikhen.
- Naye khaane se purani 50 ki jagah ya order nahi badlega.

## Implementation phases

### Phase 1 (MVP, abhi banega): 25 reports phone par
- "Naye reports" khaana aur usme "Important" hissa
- 25 reports aur upar wale 5 "दिखाओ" roop
- Website jaisi permission
- Subcontract cards aur "Aur reports" ke "दिखाओ" wali dono dikkatein theek
- Record file mein 75 reports
- Guide 5.2, aur ZIP mein nayi 5.2 PDF

### Phase 2: Sach bolne wala Check
"Check everything" har report ka saaf nateeja dega: **Mila / Fail / Band (permission nahi) / Kuch nahi tha**. Ek bhi report Fail ho to "sab theek" nahi aayega. Band aur chhodi gayi reports ki list alag dikhegi.

### Phase 3: Background Check everything
- Owner "Start" dabaye, phone par progress dikhe, aur baad mein aakar aakhri nateeja dekh sake.
- Ek user ka ek waqt mein ek hi check chalega. Raat ka koi job nahi hoga.
- Iske baad yeh 25 reports bhi Check everything mein judengi.

## Assumptions
- **"Stories me section Important":** iska matlab maana hai ki "Naye reports" khaane ke sabse upar ek **Important** hissa ho, jismein 8 sabse zaroori reports pehle dikhen.
- **25 reports kaise chuni:** aapne kaha "sab hi important hai", isliye saare kaamon se chuni hain. Jo reports pehli 50 ki copy jaisi thin, woh chhod di hain, jaise doosri Outstanding Payables, doosra Salary Register, Transfer Register, Reports Hub aur Employee Tracking.
- **Ginti:** "दिखाओ" ke 5 roop 25 mein nahi gine gaye. Unke andar ke levels bhi nahi gine.
- **Speed:** speed sudhaarne ka kaam pehli 50 tak hi rahega. Nayi 25 ki speed wahi rahegi jo website par hai.
- **Size:** phone ki report list ka size ~205 KB se badhkar lagbhag ~300 KB hoga.
- **Version:** guide ka version 5.2.0 hoga. Pehli 50 ke address, jawab ka dhaancha aur Home ki 35 lines nahi badlenge.
- **Website:** website par koi report jodi, hatayi ya badli nahi jayegi. Koi hisaab ya purana data nahi badlega.
