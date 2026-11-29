# SitePe — Salary TDS jama, Salary Slip PDF aur Labour Register ke deals: chhote, alag pockets ka plan

Salary se kata TDS ab TDS Register me dikhta hai, bank se jama hota hai, galat jama cancel ho sakta hai, aur jis-jis report ko yeh chhuta hai wahan sahi dikhta hai.
Saath me har staff ki Salary Slip ki saaf PDF (WhatsApp par bhejne layak) aur Labour Register me contractor ke deal bante hain: har hissa Fixed amount, Haazri par ya Kaam par, aur Fixed hisse ka bill kist me.

(Pichhle plan ka Phase 1 — alert, salary options, wallet disable — Preview me poora ho chuka hai. Woh plan jyon-ka-tyon `/app/plan/plan_alert_salary_wallet_done.md` me rakha hai. Speed audit ki report: `/app/memory/perf_audit/PERFORMANCE_AUDIT.md`.)

## Who it's for

- **Owner:** dekhta hai kis staff ka kitna Salary TDS kata, kitna jama hua, kitna Govt ko dena baaki hai; galat jama ko cancel kar sakta hai; contractor se jaisa deal hua, register me waisa hi likhta hai.
- **Accountant:** ek screen se kai staff ka Salary TDS ek challan me jama karta hai; slip ki PDF nikal kar staff ko bhejta hai.
- **CA:** TDS Register, CA Master Book, CA Excel aur Tally file me Salary TDS ka kata aur jama ek hi rakam se dekhta hai.
- **Staff:** apni salary slip PDF me har line aur Net dekhta hai.
- **Site staff / munshi:** labour entry me bas "Hissa" chunta hai; rakam ka tareeka apne-aap lagta hai.
- **Checker:** har jama, har cancel, har kist ka bill aur har entry Checking me dekhta hai.

## Core features and experience

### 1. Hamesha lagu niyam (har pocket par)

1. Ek samay par ek hi pocket. Agla tabhi shuru jab pichhla alag se jaanch kar pass ho.
2. Har pocket sirf apne hisse ko chhuta hai. Doosre pocket ya doosri screen par asar nahi.
3. Kuch delete nahi hota. Purani entries, slips, bills aur purane register ki entries apne-aap nahi badalti.
4. Koi naya haq (right) ya naya login tareeka nahi.
5. Is phase me number sirf in 4 jagah badalte hain, aur kahin nahi:
   - (a) Salary TDS ka jama aur uska cancel: bank ki nayi entry, isliye bank ka balance.
   - (b) "Salary TDS (to deposit)": company par Govt ka baaki, payable me apni nayi line.
   - (c) TDS Register aur CA ki "TDS with Govt" me Salary TDS ka kata / jama / baaki.
   - (d) Labour Register: Fixed hisse ki entry ₹0 ki, aur kist ka bill contractor ka baaki banata hai.
6. Baaki har number paisa-paisa wahi. Agar koi aur number hile, pocket ruk kar report deti hai.
7. Design, rang aur jagah aaj jaisi. Nayi cheez wahi dikhti hai jo is plan me likhi hai.
8. Jo pocket surakshit tareeke se nahi ban paati, use pehle jaisa karke report di jaati hai. Zabardasti nahi.
9. Jaanch sirf test company me. Kaam Preview me; Live par tabhi jab owner deploy kare.
10. Phase 1 ke andar har pocket ke baad chhota note likha jaata hai aur kaam aage badhta hai; baar-baar "Go" nahi maanga jaata. Phase 1 ke ant me poori report, phir Phase 2 ke liye owner ki "Go".

### 2. "Pehle ka koi kaam nahi bacha?" — sachchi list

Haan, kuch kaam bacha hai. Teen tarah ka:

| Kaam | Haalat | Is plan me kahan |
|---|---|---|
| Speed: Checking (pehle 50, search, halka data) | Shuru nahi hua | Phase 2 |
| Speed: sada address par "Access not assigned", page ka khisakna, Dues Book, Home figures, low-stock, chips, fonts, pehli baar khulna, files wala server | Shuru nahi hua | Phase 3 |
| JO2026 ki salary "Payment status" report error deti hai (Phase 1 se pehle ki) | Theek nahi hui | Phase 1, pocket K1 |
| Pichhla Phase 1 (alert, salary options, wallet disable) Live par | Sirf Preview me | Owner ka deploy |
| BG / FD: purani BG / FD edit ke niyam; FD ke bina BG na bane | Ruka hai; owner se minimum FD % chahiye | Is plan me nahi |
| Total Party Dues card bill ka TDS nahi ghatata | Owner ka faisla baaki | Is plan me nahi |
| Bill ke "Deposit Individual TDS" me cancel ka button nahi; aage ki tareekh chal jaati hai | Owner ka faisla baaki | Is plan me nahi |
| CA Master Book: jahan P2 ka paisa bank / UPI me aaya, wahan "Bank Book check" line nahi aati | Owner ka faisla baaki | Is plan me nahi |
| Budget ki "Salaries" line purani Salary Entry screen ki salary nahi ginti | Owner ka faisla baaki | Is plan me nahi |
| FD ke chaar button aur "Total Principal" ka farq | Owner ka faisla baaki | Is plan me nahi |
| Checker ka reject kiya hua P2 cancel "Correct and send again" me atka rehta hai | Owner ka faisla baaki | Is plan me nahi |
| Deep API Audit | Ruka hai | Is plan me nahi |
| Payment TDS ke agle kadam: loan ke byaaj par TDS, TDS section aur rate, har mahine 7 tareekh ki yaad, Form 16A / 26AS se milaan | Kabhi bane nahi | Is plan me nahi |
| Preview me test ke bache rows; ek purana test jiski test company ab nahi hai | App ki galti nahi; delete ke liye owner ki haan chahiye | Is plan me nahi |
| Live par sign-in karke jaanch (raat ka photo kaam, subah ki mail, backup wapas laana) | Preview se saabit nahi ho sakta | Owner / Live |

### 3. Aaj ki haalat (app padh kar likhi gayi)

| Cheez | Aaj kya hota hai | Kya hona chahiye |
|---|---|---|
| **Salary TDS** | Slip par katta hai aur Net ghatata hai. TDS Register me nahi aata. Jama karne ka koi raasta nahi. | Register me staff-wise aur mahine-wise dikhe; bank se jama ho; galat jama cancel ho. |
| **Govt ka baaki** | Staff ka baaki sirf Net hai. Kata hua Salary TDS company par Govt ka baaki hai, par kisi "payable" me nahi dikhta. | Apni alag line "Salary TDS (to deposit)". |
| **Do baar TDS** | Staff ki slip se judi payment par "Payment + Individual TDS" lag sakta hai, chahe slip par Salary TDS pehle se kata ho. | Aisi slip ki payment par dobara TDS na kate. |
| **Salary slip** | Sirf screen par dikhti hai. PDF nahi banti. | Saaf PDF, phone se seedha WhatsApp par. |
| **Labour Register** | Har entry par do hi tareeke: "Haazri par" ya "Kaam par". Bill sirf entries se banta hai. Fixed amount ka deal likhne ki jagah nahi. | Owner pehle deal likhe; entry us hisse ke tareeke se chale; Fixed hisse ka bill kist me bane. |

### 4. Phase 1 — abhi banega (17 pockets, teen hisse)

**Pocket K1 — purana error: JO2026 ki salary "Payment status" report**
- Pehle sirf kaaran dhoondha jaata hai (kuch badle bina).
- Galti usi ek report ke andar ho aur kisi company ka koi number na badle, to theek hoti hai. Warna report di jaati hai.

**Pocket N1 — har tarah ke Individual ke form me PAN (owner ki maang, 2026-11-29)**
- Jahan bhi koi Individual banta ya badalta hai, wahan PAN likhne ka khaana: Individuals (Parties) ka form (aaj bhi hai, har type ke liye), chhota "Naya party jodo" box (challan / bill / payment se), "Naya lender jodo", aur Salary ke Staff form.
- Staff form ka PAN staff ke jude hue Individual par hi save hota hai (ek hi jagah, Single Source of Truth). TDS Register wahi PAN padhta hai.
- PAN zaroori nahi (khaali chhod sakte hain). Likha ho to aaj wala format niyam (ABCDE1234F). Purane Individuals ka PAN apne-aap nahi badalta.
- Staff par "PAN missing" ka laal nishaan nahi lagta (aaj ka niyam).

#### Hissa A — Salary TDS (T1 se T6)

**T1 — TDS Register me Salary TDS (sirf dikhna)**
- Naya tab **"Salary TDS"**: mahina, staff, site, Base / Gross, Salary TDS kata, jama hua, jama karna baaki, challan, jama ki tareekh, status.
- "All individuals" tab me staff apni Salary TDS ke saath aata hai.
- Upar ke "Individual TDS" ke jod me Salary TDS ginta hai, apni alag line ke saath: bill se / payment se / salary se.
- Slip us quarter me ginti hai jisme uske salary mahine ka aakhri din aata hai. "Pehle ka baaki" = pehle kata − pehle jama.
- Excel me nayi sheet "Salary TDS" aur Summary me uski line.
- Sirf wahi slips jinme Salary options wali "Salary TDS" line hai (pichhle Phase 1 se bani slips bhi).

**T2 — "Deposit Salary TDS" (bank se, Checking ke saath)**
- Button do jagah: TDS Register ke "Salary TDS" tab par aur Salary ki slips wali screen par. Dono ek hi box kholte hain.
- Box: mahina chuno (ya "All pending") → jin staff ka Salary TDS baaki hai unki list → tick (ya "Select all") → tareekh, company ka bank, challan reference, remarks → "N staff · ₹X" ka saaf jod → haan.
- Tick ki hui har line poori jama hoti hai. Ek jama me kai staff aur ek se zyada mahine ho sakte hain. Rakam type nahi hoti; tick ki lines ka jod hi rakam hai.
- Jama ka apna number banta hai aur woh Checking me jaata hai. Jisne jama kiya woh khud pass nahi kar sakta.
- Bank Book me ek line "Salary TDS deposited", challan reference ke saath.
- **Mana (kuch save nahi hota):** bina bank; bina reference; wahi reference usi bank par dobara; tick ki slips ke salary mahine ke aakhri din se pehle ki tareekh; aaj ke baad ki tareekh; jo line pehle jama ho chuki; jo slip abhi Checking me hai; cash.
- Do log ek saath dabayein to bhi ek line ek hi baar jama hoti hai.
- Jama hote hi us slip ki Salary TDS line band (lock): "Correct slip" ya slip edit se woh line nahi badalti. Slip ki baaki lines ke niyam aaj jaise.
- Jama me sudhaar (edit) nahi hota. Galat ho to Cancel karke naya jama.

**T3 — "Cancel deposit" (Owner / Super Admin)**
- Sirf Owner aur Super Admin. Poora jama cancel hota hai (aadha nahi), wajah likh kar.
- Box pehle saaf batata hai: number, bank, rakam, kaun-kaun staff; phir haan maangta hai.
- Cancel ki tareekh jama ki tareekh se pehle nahi aur aaj ke baad nahi.
- Cancel apni alag ulti entry banata hai. Asli jama rehta hai, us par "Cancelled" ka nishaan.
- Bank Book me line "Salary TDS deposit cancelled" (paisa bank me wapas). Staff ki lines dobara "jama karna baaki" me. Slip ki Salary TDS line ka lock khul jaata hai.
- Cancel bhi Checking me dikhta hai. Wahi challan reference phir se kaam me aa sakta hai.

**T4 — TDS do baar na kate**
- Jis slip par Salary TDS kata hai, us slip se judi payment par "Payment + Individual TDS" nahi lagta. Saaf sandesh aata hai, kuch save nahi hota.
- Aise staff ke payment form me ek amber line (sirf jaankari): "Is staff ki slip par Salary TDS kata hai; woh 'Deposit Salary TDS' se jama hota hai."
- Pehle se bani aisi payments nahi badalti; woh "From payments" tab me rehti hain.

**T5 — CA ki kitabein**
- **Audit (CA):** "FD placed and Individual TDS deposited" me line "Salary TDS deposited" (challan, bank, rakam). Cancel apni minus line.
- **CA Master Book "TDS with Govt":** Salary TDS ka kata / jama / jama karna baaki, staff-wise; yahi CA ki Excel me.
- **Tally file:** jama = Payment voucher, "Salary" ledger debit aur bank credit, narration me challan aur mahina. Cancel = ulta voucher. Har voucher balanced.
- "Bank entries match the Bank Book" ki seal waisi hi bani rehti hai.
- CA ke link aur CA sign-in par yahi sab dikhta hai, sirf padhne ke liye.

**T6 — Baaki reports aur poora milaan** (poori list section 5 me)
- Outstanding Payables aur Company Money Summary me nayi line "Salary TDS (to deposit)".
- Tax report me Salary TDS ke 4 number: pehle ka baaki, is dauraan kata, is dauraan jama, jama karna baaki.
- Salary Register, Components Breakdown, salary CSV aur slip ki lines: har slip par "Deposited (challan, tareekh)" ya "To deposit"; mahine ka jod: kata, jama, baaki.
- Cashflow reports me jama "bank se gaya paisa" me, naam "Salary TDS deposited".
- Paanch test companies ka pehle-baad milaan: jo number plan me nahi, woh paisa-paisa wahi.

#### Hissa B — Salary Slip PDF (D1, D2)

**D1 — "Slip PDF" (salary ki lines + Net)**
- Har slip par button "Slip PDF".
- PDF me: company ka logo aur naam (owner ki maang, 2026-11-29; logo na ho to sirf naam), "Salary Slip" aur mahina, staff ka naam aur designation, kamaai ki har line (Basic, HRA, Others, Bonus, Overtime), katauti ki har line (PF, ESI, Salary TDS, Others, Penalty, Advance Recovery), Gross, Total deductions, **Net salary** (mota), Net shabdon me, banne ki tareekh.
- Ek A4 page, halki file; logo ke alawa koi photo nahi.
- Phone par "Share" se phone ka share box khulta hai (WhatsApp chuno, staff chuno). Computer par PDF download hoti hai.
- Jo slip abhi Checking me hai, uski PDF par chhoti line "Not checked yet".

**D2 — "Slip PDF + payments" (lines + Net + ab tak diya + baaki)**
- Doosra button. Wahi PDF, neeche ek hissa aur: har payment (tareekh, tareeka, rakam), "Paid so far", "Balance".
- Cancel hui payment apni minus line ke saath; jod wahi jo slip par dikhta hai.

#### Hissa C — Labour Register ke deals (L1 se L7)

*Guide ke niyam:*

1. **Deal** = ek site + ek contractor. Deal banana zaroori nahi. Bina deal ke register bilkul aaj jaisa chalta hai, aur purani saari entries "Bina deal" rehti hain.
2. Deal me **hisse** hote hain, naam owner deta hai: jaise "Plinth tak", "Pehli chhat", "Doosri chhat".
3. Har hisse ka **ek** tareeka:
   - **Fixed amount:** is hisse ki kul rakam tay (jaise ₹2,00,000).
   - **Haazri par:** rakam = ginti × rate (aaj jaisa).
   - **Kaam par:** rakam = matra × rate (aaj jaisa).
4. Haazri / Kaam wale hisse par us hisse ke apne rate likhe ja sakte hain (zaroori nahi). Na likhe hon to contractor ki rate list, aaj jaisi.
5. **Entry:** site aur contractor chunne par, deal ho to "Hissa" chunna hota hai.
   - Haazri wala hissa → rakam haazri par (badla nahi ja sakta).
   - Kaam wala hissa → rakam kaam par.
   - Fixed wala hissa → entry ki rakam ₹0. Haazri aur kaam dono sirf record. Entry par "Fixed deal" ka nishaan.
   - "Bina deal" → aaj jaisa.
6. Fixed hisse ki entries bhi Checking me jaati hain. Woh "Bill baaki" me nahi ginti aur entries se bill banane ki list me nahi aati.
7. **Bill:**
   - Haazri / Kaam hisse: entries se bill, aaj jaisa.
   - Fixed hissa: **"Fixed deal ki kist"** — site, contractor, hissa chuno; Fixed rakam, ab tak ka bill aur baaki dikhta hai; jitni chaho utni kist ka bill banao. Saari kist mila kar Fixed rakam se zyada nahi.
   - Kist ka bill ek aam register bill hai: Checking, GST %, "Individual TDS withheld", Audit switch, payment, ledger aur kharcha, sab aaj jaise.
8. **Badlaav (kuch delete nahi):**
   - Deal aur hisse sirf Owner aur Super Admin banate / badalte hain; har badlaav wajah ke saath history me.
   - Fixed rakam badh ya ghat sakti hai, par ab tak ke bill se kam nahi.
   - Jis hisse me entry ya bill ban chuka, uska tareeka nahi badalta; use "Band" karke naya hissa joda jaata hai.
   - "Band" hisse me nayi entry aur nayi kist nahi; uski baaki rakam dikhti rehti hai. Owner / Super Admin use dobara "Chalu" kar sakte hain.
   - Entry ka hissa bill banne tak badla ja sakta hai; badalne par entry dobara Checking me (aaj jaisa).
9. **Report:** Contractor report me hissa-wise: tareeka, Fixed rakam, bill bana, baaki, haazri aur kaam ka record. Fixed hisse ke liye tulna: "haazri ke hisaab se ₹X, kaam ke hisaab se ₹Y, Fixed ₹Z". Yeh sirf jaankari hai.
10. **Jyon-ka-tyon:** LR number, stock nahi hilta, "Mahine ki table", shaam 8 baje ka summary, haq, aur contractor ke kharche ka aaj ka niyam.

*Pockets:*
- **L1** Deal aur hisse banana (naya "Deals" tab; entries par abhi koi asar nahi).
- **L2** Entry me "Hissa" chunna: Haazri / Kaam / Bina deal.
- **L3** Fixed hisse ki entry: ₹0, sirf record, nishaan, "Bill baaki" se bahar.
- **L4** "Fixed deal ki kist" ka bill.
- **L5** Deal badalne, "Band" / "Chalu" karne ke niyam aur history.
- **L6** Contractor report hissa-wise aur tulna.
- **L7** Naya guide likh kar rakhna; Labour Register ke upar ki line me deals ka zikr.

### 5. Salary TDS kin reports ko chhuta hai (owner ki maang: "jahan chhue, wahan perfect")

| Jagah | Kya dikhta / badalta hai | Number badla? |
|---|---|---|
| TDS Register (screen + Excel) | "Salary TDS" tab, "All individuals" me staff, upar ke jod me alag line | Haan: Salary TDS judta hai |
| Bank Book | "Salary TDS deposited" / "…cancelled" ki line | Haan: bank se gaya paisa |
| Checking | Jama aur cancel, staff ki lines ke saath | Nayi entry |
| Audit (CA) | "Salary TDS deposited" line | Haan: jama ki rakam |
| CA Master Book "TDS with Govt" + CA Excel | Salary TDS ka kata / jama / baaki | Haan |
| Tally file | Jama aur cancel ke voucher | Naye voucher |
| Outstanding Payables, Company Money Summary ("You owe") | Line "Salary TDS (to deposit)" | Haan: purana jod + yeh line = naya jod |
| Tax report | Salary TDS ke 4 number, alag | Purane number wahi |
| Cashflow Simple, Cash Flow Statement, Company Money Summary ke flows | Jama = bank se gaya paisa | Haan: jama ki rakam |
| Salary Register, Components Breakdown, salary CSV, slip ki lines | Jama ka status aur mahine ka jod | Purane number wahi |
| Current Status / Home ke bank wale number | Bank balance utna hi ghat-ta hai | Sirf bank ke raaste se |
| Record history | Jama aur cancel: kisne, kab, kya | — |
| Total Expense, profit, site ka kharcha, CTC | Kuch nahi: kharcha slip ke Gross se pehle hi gina ja chuka hai | Nahi |
| Staff ledger, Dues & Advance Book, Total Party Dues card | Kuch nahi: staff ka baaki Net par hi hai | Nahi |
| Budget ki "Salaries" line | Tareeka nahi badalta; jaanch kar report me likha jaata hai | Nahi |
| Universal Report | Apne-aap unhi sources se; "Data checks" dobara milaye jaate hain | Sirf upar wale raaston se |

Agar build ke waqt koi aur jagah mile jahan Salary TDS chhuta hai, woh report me likhi jaati hai aur usi niyam se theek hoti hai.

### 6. Phase 2 aur Phase 3 (owner ki "Go" ke baad)

**Phase 2 — Checking screen tez (3 pockets)**

Aaj ki naap (test company, 1,097 waiting entries, dheema 4G + 4 guna dheema processor): ek letter type karne me 4,088 ms, tab badalne me 3,848 ms, module filter me 2,128 ms.

- **A1 — Pehle 50, phir "Show 50 more":** sabse purani pehle; line "Showing 50 of 1,097". Search, tab, module, site aur date filter poori list par chalte hain.
- **A2 — Search me type karna na atke:** letter turant dikhta hai; list lagbhag 0.2 second ruk kar badalti hai.
- **A3 — List ka data halka:** server sirf wahi bhejta hai jo card, search aur filter ko chahiye. Verify wala popup aaj jaisa.
- Jyon-ka-tyon: ginti, 500 wali seema, popup, 30 second ka timer, Pass / Flag ke niyam, maker-checker, TDS chips.
- Nishane (target, vaada nahi): 2,100–4,100 ms → 200 ms se kam; list ka data lagbhag 70% kam.

**Phase 3 — Baaki speed (10 pockets) aur bacha kaam**

- **B1** Sada address Dashboard khole. **B2** Alert banner apni jagah rakhe. **B3** Loading dhaancha asli jitna ooncha. **B4** Dues & Advance Book ki ginti halki. **B5** Home ke royal figures halke, hamesha taaza (koi cache nahi).
- **C1** Home ki low-stock line halki. **C2** Payments / Bills / Challans ke chips tez (100 rows hi rehti hain). **C3** Fonts halke. **C4** Pehli baar khulna halka. **C5** Files bhejne wala server (sabse aakhir me).
- Section 2 ki list me se jo kaam owner chune.

## User flow

1. **Salary TDS dekhna:** accountant TDS Register kholta hai, "Salary TDS" tab. November: Ramesh ₹1,500, Suresh ₹800, dono "To deposit".
2. **Jama:** "Deposit Salary TDS" → November → dono par tick → tareekh, bank, challan reference → box kehta hai "2 staff · ₹2,300" → haan. Jama Checking me jaata hai; Bank Book me "Salary TDS deposited ₹2,300".
3. **Checker** jama pass karta hai. Register me dono lines "Deposited", challan aur tareekh ke saath. "Salary TDS (to deposit)" ₹2,300 se ₹0.
4. **Galat jama:** owner "Cancel deposit" dabata hai, wajah likhta hai. Bank Book me paisa wapas; dono lines phir "To deposit"; sahi bank se naya jama banta hai.
5. **CA** apne link par "TDS with Govt" me Salary TDS ka kata aur jama dekhta hai; Tally file me uska voucher.
6. **Slip PDF:** accountant Ramesh ki November slip par "Slip PDF" dabata hai, phone par "Share" → WhatsApp → Ramesh. Ramesh ko Basic 20,000, HRA 3,000, Salary TDS 1,500, Net 21,500 dikhta hai. Kitna mil chuka yeh bhi bhejna ho to "Slip PDF + payments".
7. **Labour deal:** owner Labour Register ke "Deals" tab me deal banata hai: Plinth tak = Fixed ₹2,00,000; Pehli chhat = Haazri par; Doosri chhat = Kaam par.
8. **Rozana entry:** munshi site aur contractor chunta hai, phir "Hissa". Plinth ki entry ₹0 ke saath sirf record banti hai, "Fixed deal" ke nishaan ke saath. Pehli chhat ki entry haazri par rakam banati hai.
9. **Kist:** owner "Fixed deal ki kist" me Plinth chunta hai: Fixed ₹2,00,000, bill ₹0, baaki ₹2,00,000. ₹50,000 ka bill banata hai; baaki ₹1,50,000. Bill Checking me jaata hai; payment aaj jaise.
10. **Report:** Contractor report me Plinth ke saamne: Fixed ₹2,00,000, bill ₹50,000, baaki ₹1,50,000, aur tulna "haazri ke hisaab se ₹X, kaam ke hisaab se ₹Y".

## UI/UX feel

- Sab kuch aaj jaisa dikhta hai. Naye tab, button aur box usi screen ke rang aur dhang me bante hain.
- Naye labels English me: "Salary TDS", "Deposit Salary TDS", "Cancel deposit", "Salary TDS deposited", "Salary TDS (to deposit)", "To deposit", "Deposited", "Slip PDF", "Slip PDF + payments", "Share".
- Labour Register apni aaj ki bhasha me rehta hai; naye shabd usi dhang ke: "Deals", "Hissa", "Fixed amount", "Fixed deal", "Fixed deal ki kist", "Band", "Chalu", "Bina deal".
- Paise wala har naya kadam (jama, cancel, kist ka bill) pehle saaf shabdon me batata hai ki kya hoga, phir haan maangta hai.
- Salary Slip PDF: safed page, saaf table, Net sabse mota; ek page me poori.
- Sab kuch phone ki chaudai par poora chalta hai.
- Koi naya rang ya nayi screen nahi; sirf TDS Register me ek naya tab aur Labour Register me ek naya "Deals" tab.

## Implementation phases

### Phase 1 — abhi banega (isi kram me)

| Pocket | Kaam | Pass hone ka matlab |
|---|---|---|
| K1 | JO2026 ki "Payment status" report ka error | Report khulti hai, ya kaaran ki saaf report. Kisi company ka koi number nahi badla. |
| N1 | Har Individual ke form me PAN | Har form me PAN ka khaana; staff ka PAN uske Individual par. Purane Individuals jyon-ke-tyon. |
| T1 | TDS Register me Salary TDS | Register ka Salary TDS = slips ki Salary TDS lines ka jod. Bill aur payment wale purane number wahi. |
| T2 | "Deposit Salary TDS" | Tick ki lines poori jama; Bank Book me utna hi. Har mana ki hui koshish kuch save nahi karti. Jama ki hui line dobara jama nahi hoti. |
| T3 | "Cancel deposit" | Sirf Owner / Super Admin. Bank me paisa wapas, lines dobara baaki, kuch delete nahi. |
| T4 | TDS do baar na kate | Salary TDS wali slip ki payment par "Payment + Individual TDS" rukta hai. Baaki payments aaj jaisi. |
| T5 | CA ki kitabein | Register = Audit (CA) = CA Master Book = CA Excel = Tally, ek hi rakam. Har voucher balanced; Bank Book ki seal bani rahi. |
| T6 | Baaki reports + milaan | Payable: purana jod + nayi line = naya jod. Section 5 ki har "Nahi" wali jagah paisa-paisa wahi, paanch test companies me. |
| D1 | "Slip PDF" | PDF ki har line aur Net = slip. Phone par share box khulta hai; computer par download. |
| D2 | "Slip PDF + payments" | "Paid so far" aur "Balance" = slip ke number. |
| L1 | Deal aur hisse | Owner / Super Admin deal bana paate hain; baaki nahi. Entries aur bills par koi asar nahi. |
| L2 | Entry me "Hissa" | Hisse ka tareeka apne-aap lagta hai. Bina deal wali entry bilkul aaj jaisi. |
| L3 | Fixed hisse ki entry | Rakam ₹0, Checking me jaati hai, "Bill baaki" me nahi ginti. |
| L4 | "Fixed deal ki kist" | Kist ka jod Fixed rakam se zyada nahi ho paata, do log ek saath dabayein tab bhi. Bill aaj ke register bill jaisa chalta hai. |
| L5 | Badlaav ke niyam | Har mana kiya badlaav rukta hai; har hua badlaav history me, wajah ke saath. |
| L6 | Contractor report | Hissa-wise number = deal, entries aur bills. Bina deal wale purane number wahi. |
| L7 | Guide | Guide likha hai; Labour Register ki upar ki line deals batati hai. |

Phase 1 ke ant me: har pocket ki jaanch wali report, phir owner ki "Go".

### Phase 2 — Checking screen tez (owner ki "Go" ke baad)

A1 → A2 → A3. Pehle aur baad ki naap ek hi tareeke se; bina naap ke "tez ho gaya" nahi kaha jaata.

### Phase 3 — Baaki speed aur bacha kaam (owner ki "Go" ke baad)

B1 → B2 → B3 → B4 → B5, phir C1 → C2 → C3 → C4 → C5. Uske baad section 2 ki list me se jo owner chune.

## Assumptions

**Kram**
1. Phase 1 ka kram: K1 → N1 (PAN) → Salary TDS → Slip PDF → Labour deals. Paise ka sahi hona sabse pehle.
2. Phase 1 ke andar pockets ke beech "Go" nahi maanga jaata; rukna sirf tab jab koi pocket surakshit na bane ya plan ke bahar ka koi number hile.
3. Checking ki speed Phase 2 me, baaki speed Phase 3 me.

**Salary TDS**
4. Sirf wahi Salary TDS ginta hai jo Salary options se slip par bani line hai. Haath se likhi kisi purani katauti ko Salary TDS nahi maana jaata.
5. Salary TDS "kata" us din maana jaata hai jo slip ke salary mahine ka aakhri din hai, chahe staff ko Net mila ho ya nahi.
6. Jama sirf us slip ka hota hai jo Checking me pass ho chuki hai.
7. Tick ki hui har line poori jama hoti hai; aadhi nahi. Ek jama me kai staff aur kai mahine.
8. Jama sirf bank se. Tareekh salary mahine ke aakhri din se pehle nahi (jaise salary ki payment ka niyam hai) aur aaj ke baad nahi.
9. Challan reference zaroori hai. Wahi reference usi bank par dobara nahi, jab tak pehla jama cancel na ho.
10. Byaaj ya late fee is jama me nahi judti; woh aaj ki tarah alag entry se jaati hai.
11. Jama Payments list me nahi aata (jaise bill ka TDS jama nahi aata). Woh TDS Register, Bank Book, Checking aur Audit (CA) me milta hai.
12. Jama karne ka haq wahi jo bill ke "Deposit Individual TDS" me lagta hai, saath me salary dekhne ka haq. Register dekhne ka haq wahi jo Tax report ka hai.
13. Cancel sirf Owner / Super Admin; poora jama; wajah zaroori; cancel bhi Checking me dikhta hai. Cancel ko cancel nahi kiya jaata; naya jama banta hai.
14. Jama naya kharcha nahi hai: salary ka kharcha slip ke Gross se pehle hi gina ja chuka hai.
15. "Salary TDS (to deposit)" kul payable me ginta hai, jaise bill ka "Individual TDS withheld (to deposit)" aaj ginta hai. Jahan-jahan yeh kul jod dikhta hai, wahan utna hi badhta hai.
16. Tally me jama "Salary" ledger me jaata hai, "TDS Payable" me nahi: Tally file me salary tabhi likhi jaati hai jab paisa jaata hai. Koi naya ledger nahi banta.
17. CA ki kitab me har Salary TDS aata hai, chahe us staff ki salary cash se di gayi ho. Cash se di gayi salary Audit me nahi aati, isliye aisi slips CA Master Book ki "To put right" list me naam ke saath dikhti hain.
18. Staff ka PAN uske jude hue individual se liya jaata hai; Staff form me PAN ka khaana bhi wahi PAN likhta hai (pocket N1). Staff par "PAN missing" ka laal nishaan nahi lagta (aaj ka niyam).
19. Site filter lagane par staff ki line apni slip ki main site ke saath dikhti hai. Site-limited user ko sirf apni sites ke staff dikhte hain.
20. Staff ko "Only Individual TDS" ki payment aaj jaise chalti hai; sirf slip se judi "Payment + Individual TDS" rukti hai, aur sirf tab jab slip par Salary TDS kata ho.
21. PF aur ESI ka jama, TDS ka section aur rate, 24Q ki file aur Form 16 is plan me nahi.
22. Bill ke TDS jama ka aaj ka bartaav (cancel nahi, aage ki tareekh) nahi badalta.

**Salary Slip PDF**
23. Do button: "Slip PDF" aur "Slip PDF + payments". Ek PDF me ek slip; poore mahine ki ek saath PDF is plan me nahi.
24. PDF English me, ek A4 page. Upar company ka logo aur naam (owner ki maang); logo na ho to sirf naam.
25. PDF me nahi aata: employer ka PF / ESI, sites me kharche ka bantwara, company ke bank ki jaankari, checker ka naam.
26. "Paid so far" aur "Balance" us pal ke hain jab PDF bani.
27. PDF kahin save nahi hoti; har baar slip se taaza banti hai.
28. WhatsApp par seedha bhejna phone ke share box se hota hai. Computer par PDF download hoti hai aur WhatsApp me khud jodni hoti hai. Staff ka number apne-aap nahi chuna jaata.
29. PDF wahi nikal sakta hai jo aaj salary dekh sakta hai. Jo slip Checking me hai uski PDF banti hai, "Not checked yet" ke saath.

**Labour Register ke deals**
30. Ek site + ek contractor ka ek hi deal; usme hisse jodte / band hote rehte hain.
31. Deal zaroori nahi. Bina deal ke sab aaj jaisa; purani entries nahi badalti.
32. Ek hissa = ek tareeka. Mila-jula kaam ho to alag hissa.
33. Deal aur hisse sirf Owner aur Super Admin banate / badalte hain. Koi naya haq nahi.
34. Fixed rakam aur kist ka hisaab sirf Owner, Super Admin aur unko dikhta hai jo aaj bill bana sakte hain. Munshi ko sirf hisse ka naam aur tareeka dikhta hai.
35. Kist ka bill wahi bana sakta hai jo aaj Labour Register se bill banata hai; bill Checking me jaata hai.
36. Kist ka bill register se bana bill hai, isliye "Seedha New Bill band" wala switch use nahi rokta.
37. Aaj ke bill ke niyam se cancel ya reject hua kist ka bill apni rakam hisse ke "baaki" me lauta deta hai.
38. Fixed hisse ki entry ₹0 ki hoti hai aur phir bhi Checking me jaati hai. Usme likhe rate sirf tulna ke liye hain.
39. Fixed rakam ab tak ke bill se kam nahi ho sakti; kist ka jod Fixed rakam se zyada nahi.
40. Fixed hisse ki tulna (haazri / kaam ke hisaab se) sirf jaankari hai; paise par asar nahi.
41. Contractor ko bill se pehle diya paisa aaj jaisa Payments se hi jaata hai.

**Speed (Phase 2 aur 3)**
42. Checking par ek baar me 50 entries; 500-prati-type seema nahi badalti. Payments / Bills / Challans par 100 rows hi rehti hain.
43. Home ke royal figures "hamesha taaza": koi cache nahi.
44. Saare nishane lab ki naap hain (Preview, test company, banawati dheema phone). Asli phone par number alag ho sakte hain.

**Sab par**
45. Kaam Preview me, jaanch test company me. Live par owner ke deploy karne par. Live par sign-in karke kuch nahi jaancha gaya.

## Status (2026-11-29 late night)
- Phase 1, Phase 2 (A1-A3) and Phase 3 (B1-B5, C1-C5) done in Preview; C3 and C5 deliberately left unchanged, B3 not needed. Detail and numbers: memory/POCKET_PROGRESS.md. Live: owner deploys.
