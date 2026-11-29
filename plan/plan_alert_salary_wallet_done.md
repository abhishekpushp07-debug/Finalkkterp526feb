# SitePe — Alert, Salary options, Wallet disable, Labour Register deals aur Speed: chhote, alag pockets ka plan

(Yeh plan owner ne 2026-11-29 ko approve kiya tha. Iska Phase 1 — pockets P1, S1, S2, S3, W1, W2 — Preview me poora ho chuka hai, Live par nahi gaya.
Iska Phase 2 aur Phase 3 ab naye plan `/app/plan/plan.md` me aage badhaye gaye hain. Yeh file sirf record ke liye jyon-ki-tyon rakhi hai.)

Owner ke naye kaam (na padha jaane wala alert, salary me HRA / Salary TDS / Others, wallet disable, Labour Register me fixed-amount aur hissa-wise deal) aur pehle se tay speed ka kaam, sab ek-ek chhote, alag pocket me bante hain.
Har pocket sirf apne hisse ko chhuta hai, alag se jaancha jaata hai, aur purana data, purani entries aur haq jyon-ke-tyon rehte hain.

(Pichhla Royal Home plan poora ho chuka hai: `/app/plan/plan_royal_home_done.md`. Speed audit ki poori report: `/app/memory/perf_audit/PERFORMANCE_AUDIT.md`. Pichhla speed plan isi file ke Phase 3 me poora shamil hai; kuch chhoota nahi.)

## Who it's for

- **Owner:** salary me kya judta aur kya katta hai, khud tay karta hai; wallet screen saaf rakhta hai; contractor se jaisa deal hua, register me waisa hi likhta hai.
- **Accountant / CA:** Salary TDS kitna kata, kitna jama hua, kitna baaki, ek jagah dekhta hai.
- **Site staff / munshi:** labour entry me bas "hissa" chunta hai; rakam ka tareeka apne-aap lagta hai.
- **Checker aur har user:** har alert padha jaata hai; Checking screen haath ke neeche halki lagti hai.

## Core features and experience

### 1. Hamesha lagu niyam (har pocket par)

1. Ek samay par ek hi pocket. Agla tabhi shuru jab pichhla alag se jaanch kar pass ho.
2. Har pocket sirf apni screen ya apne hisse ko chhuta hai. Doosre pocket ya doosri screen par asar nahi.
3. Kuch delete nahi hota. Purani entries, purani slips, purane bills apne-aap nahi badalte.
4. Koi naya haq (right) ya naya login tareeka nahi.
5. Hisaab sirf un 3 jagah badalta hai jo owner ne khud tay ki hain: (a) payroll me apne-aap HRA band, (b) Salary TDS salary se katna aur TDS jama me ginna, (c) disabled wallet ka paisa kul cash ke jod se bahar. Baaki har number paisa-paisa wahi.
6. Design, rang aur jagah aaj jaisi. Nayi cheez wahi dikhti hai jo is plan me likhi hai.
7. Agar koi pocket surakshit tareeke se nahi ban paata, to use wapas pehle jaisa karke report di jaati hai. Zabardasti nahi.
8. Jaanch sirf test company me. Kaam Preview me; Live par tabhi jab owner deploy kare.
9. Har phase ke baad report aur owner ki "Go". Uske bina agla phase shuru nahi.
10. Speed ke pockets me: pehle aur baad me ek hi tareeke se naap; bina naap ke "tez ho gaya" nahi kaha jaata.

### 2. Jaanch me kya mila (aaj ki haalat, kyun, aur kya hona chahiye)

| Cheez | Aaj kya hota hai | Kyun hota hai | Kya hona chahiye |
|---|---|---|---|
| **Safed alert** | Kisi cheez par click ke baad neeche jo chhota message aata hai, uska dabba safed aur likhawat bhi safed. Select karne par hi dikhta hai. | Message ka dabba hamesha safed rakha gaya hai, par likhawat ka rang device ke dark mode se chalta hai. Jis computer / phone me dark mode on hai, wahan likhawat safed ho jaati hai. Light mode wale device par theek dikhta hai, isliye sabko nahi dikha. | Har device par safed dabbe me gehri likhawat. Jagah, size, shabd wahi. |
| **HRA 10% apne-aap** | Payroll chalate hi har staff ki slip me Basic ke upar 10% HRA jud jaata hai. Koi tick nahi, koi band karne ka raasta nahi. | Payroll ke hisaab me yeh pakka likha hua hai, staff ki kisi setting se nahi chalta. | Galat hai: owner ne jo Base Salary likhi, salary usse 10% zyada ban rahi hai, aur gross, site ka kharcha, CTC aur staff ka baaki, sab 10% upar ja rahe hain. HRA sirf us staff ko mile jis par owner tick kare, aur utna hi jitna owner likhe. |
| **Salary ke options** | Staff par sirf 2 tick hain: PF (12%) aur ESI (0.75%). | HRA, Salary TDS aur Others ke liye koi jagah bani hi nahi. | 5 options: PF, ESI, HRA, Salary TDS, Others. |
| **Wallet disable** | Wallet tabhi band hota hai jab usme paisa zero ho. Band wallet usi screen par dhundhla dikhta rehta hai. | Niyam bana tha ki paise wala wallet band na ho. | Owner paise wala wallet bhi disable kar sake; woh screen se hat kar "Disabled wallets" me jaaye. |
| **Labour Register** | Har entry par do hi tareeke: "Haazri par" ya "Kaam par". Fixed amount ka deal, aur "kaun sa hissa kis tareeke par" likhne ki jagah nahi. | Register rozana ki entry ke liye bana tha; deal pehle se likhne ka hissa nahi bana. | Owner pehle deal likhe: har hissa (Plinth, pehli chhat…) Fixed amount, Haazri par ya Kaam par. Entry us hisse ke tareeke se chale. |
| **Sada address par "Access not assigned"** | Sirf `sitepe.app` kholne par (uske baad kuch nahi) sign-in user ko "Access not assigned" dikhta hai. | Chowkidar pehle "page rule" dhoondhta hai; sada address ka koi rule nahi likha, isliye Dashboard par bhejne ki baari aati hi nahi. Kisi ka haq ya data nahi bigda; sirf sandesh galat hai. | Sada address Dashboard khole; jiske paas Dashboard nahi, uski pehli khuli screen. |

**Kitna pakka:** HRA, Salary options, Wallet aur Labour Register ki baat app ke hisaab ko padh kar pakki hui. Safed alert ka kaaran bhi padh kar mila hai; screen par dobara paida karna pocket P1 ka pehla kadam hai. Sada address Preview me sign-in karke dekha gaya. Live par sign-in karke inme se kuch nahi jaancha gaya.

### 3. Phase 1 — abhi banega: Alert, Salary options, Wallet disable (6 pockets)

**Pocket P1 — Alert har device par padha jaaye**
- Pehle dark mode wale device par wahi safed alert dobara paida kiya jaata hai.
- Phir alert hamesha safed dabbe me gehri likhawat se dikhta hai; dark mode ho ya light.
- Jagah, size, kitni der dikhta hai, shabd: sab aaj jaise. Success, error aur saadharan, teeno alert jaanche jaate hain.

**Pocket S1 — Payroll se apne-aap HRA band; staff par 5 options**

Staff ke form me "Salary options":

| Option | Asar | Kaise bharna |
|---|---|---|
| PF (12%) | Salary se katta hai | Tick (aaj jaisa) |
| ESI (0.75%) | Salary se katta hai | Tick (aaj jaisa) |
| HRA | Salary me judta hai | Tick + rakam: ₹ per month ya Base Salary ka % |
| Salary TDS | Salary se katta hai | Tick + rakam: ₹ per month ya Base Salary ka % |
| Others | Judta ya katta hai, owner chunta hai | Tick + naam + "Add to salary" / "Cut from salary" + ₹ ya % |

- Payroll chalane par kisi ko apne-aap HRA nahi milta. Jis staff par jo tick hai, wahi us mahine ki slip me aata hai.
- Hisaab: Gross = Base + HRA + Others (agar Add). Deductions = PF + ESI + Salary TDS + Others (agar Cut) + advance recovery (aaj jaisa). Net = Gross − Deductions.
- Purane saare staff par HRA ka tick band rehta hai (owner ka faisla). Jab tak tick na lage, agle payroll me unki salary pehle se 10% kam banegi.
- Net minus me jaaye to payroll aaj jaisa mana karta hai.

**Pocket S2 — Slip aur salary reports me naye options alag dikhein**
- Slip me HRA, Salary TDS, Others apni-apni line me.
- Salary Register, Components Breakdown aur salary ka CSV: HRA, Salary TDS, Others alag; Salary TDS ka mahine ka jod alag dikhta hai.
- CTC reports aur Site-wise Salary Cost: HRA aur Others (Add) gross me ginte hain, jaise aaj HRA ginta hai. Employer PF / ESI aaj jaise.
- Purani slips ki reports paisa-paisa wahi.

**Pocket S3 — Bani hui slip se galat HRA hatana (sirf jahan owner chahe)**
- Jo slip poori pay nahi hui, us par "Correct slip": HRA, Salary TDS, Others ki line hata ya badal sakte hain, wajah likh kar.
- Slip dobara Checking me jaati hai. Net pehle se diye paise se kam nahi ho sakta.
- Poori pay ho chuki slip aur locked slip nahi badalti. PF, ESI aur advance recovery ki line is pocket me nahi chhui jaati.

**Pocket W1 — Wallet disable, paisa ho tab bhi**
- Owner aur Super Admin kisi bhi wallet ko "Disable" kar sakte hain. Paisa ho to pehle ek pakka-karne wala box balance dikhata hai aur batata hai ki yeh paisa ab kul cash ke jod me nahi ginega.
- Baaki users ke liye aaj ka niyam: sirf khaali wallet.
- Disabled wallet Wallet Setup ki main list se hat kar neeche "Disabled wallets (ginti)" naam ke band (folded) hisse me jaata hai: naam, type, balance, "Enable", aur ledger dekhne ka raasta.
- Disabled wallet kisi bhi chunne wali list me nahi aata (pay from wallet, transfer, spend) aur uska low-balance alert nahi aata. Paisa nikalna ho to pehle "Enable".
- Factory Cash wala wallet disable nahi hota; pehle doosra wallet Factory Cash banana hota hai.
- Aaj jo khaali wallet "Inactive" hain, woh bhi isi hisse me dikhte hain.
- Har disable / enable history me: kisne, kab, us waqt kitna balance.

**Pocket W2 — Disabled wallet ka paisa kul cash ke jod se bahar, alag line me**
- Niyam: jahan bhi wallets ka kul jod dikhta hai, disabled wallets us jod me nahi. Theek neeche alag line: "Disabled wallets: ₹X (not in total)".
- Screens: Wallet Setup ke upar ke tiles, Cash Book ki "Wallet-wise hisaab" table, aur company ke cash reports (wallet balances, Cashflow, Cash Flow Statement).
- Jo reports paise ka poora milaan dikhati hain (opening + aaya − gaya = closing), unme milaan poora rehta hai; disabled wallets apni alag line me dikhte hain, gayab nahi hote.
- Ho chuki entries, wallet ka ledger, kharcha, payments: kuch nahi badalta. Home ka Cash card (aaj ka cash gaya) nahi badalta.
- Pass ki shart: har screen par purana jod = naya jod + disabled wali line, paisa-paisa.

### 4. Phase 2 — Salary TDS jama aur Labour Register ke deals (owner ki "Go" ke baad)

**Salary TDS jama (3 pockets)**

- **T1 — TDS Register me Salary TDS:** staff-wise aur mahine-wise: kata, jama hua, jama karna baaki. Upar ke "Individual TDS" ke jod me apni alag line "Salary TDS" ke saath ginta hai. Phase 1 me bani slips ka Salary TDS bhi yahin aa jaata hai.
- **T2 — "Deposit Salary TDS":** mahina chuno → jin staff ka TDS baaki hai unki list → tick → date, bank, challan reference → ek deposit, tick ki hui har line poori jama. Ek challan me kai staff. Sirf bank se. Wahi haq chahiye jo bill ke "Deposit TDS" me lagta hai. Deposit Checking me jaata hai; jisne deposit kiya woh khud pass nahi kar sakta. Bank Book me "Salary TDS deposited" ki line. Yeh naya kharcha nahi hai. Mana: salary ke mahine se pehle ki date, bina bank, bina reference, wahi reference dobara, pehle se jama line.
- **T3 — CA ki kitabein:** CA Master Book ka "TDS with Govt", Audit (CA), CA Excel aur Tally file me Salary TDS ka kata aur jama, waise hi jaise bill ka TDS aaj dikhta hai.
- Do niyam: jis slip ka Salary TDS jama ho chuka, us slip ki TDS line nahi badalti. Jis slip par Salary TDS kata hai, uski payment par "Payment + Individual TDS" nahi lagta, taaki TDS do baar na kate.

**Labour Register ka naya guide (7 pockets)**

*Guide ke niyam:*

1. **Deal** = ek site + ek contractor. Deal banana zaroori nahi. Bina deal ke register bilkul aaj jaisa chalta hai, aur purani saari entries "bina deal" rehti hain.
2. Deal me **hisse** hote hain, naam owner deta hai: jaise "Plinth tak", "Pehli chhat", "Doosri chhat", "Teesri chhat".
3. Har hisse ka **ek** tareeka, owner chunta hai:
   - **Fixed amount:** is hisse ki kul rakam tay (jaise ₹2,00,000).
   - **Haazri par:** rakam = ginti × rate (aaj jaisa).
   - **Kaam par:** rakam = matra × rate, jaise sq ft (aaj jaisa).
4. Haazri / Kaam wale hisse par us hisse ke apne rate likhe ja sakte hain (zaroori nahi). Na likhe hon to contractor ki rate list, aaj jaisi.
5. **Entry:** site aur contractor chunne par, deal ho to "Hissa" chunna hota hai.
   - Haazri wala hissa → rakam haazri par (badla nahi ja sakta).
   - Kaam wala hissa → rakam kaam par.
   - Fixed wala hissa → entry ki rakam ₹0. Haazri aur kaam dono sirf record. Entry par "Fixed deal" ka nishaan.
   - "Bina deal" → aaj jaisa: Haazri par ya Kaam par khud chuno.
6. Fixed hisse ki entries bhi Checking me jaati hain (haazri ka record hai). Woh "Bill baaki" me nahi ginti.
7. **Bill:**
   - Haazri / Kaam hisse: entries se bill, aaj jaisa.
   - Fixed hissa: **"Fixed deal ki kist"** — site, contractor, hissa chuno; Fixed rakam, ab tak ka bill aur baaki dikhta hai; jitni chaho utni kist ka bill banao. Saari kist mila kar Fixed rakam se zyada nahi. Bill Checking me jaata hai; contractor ka baaki aur payment aaj jaise.
   - Kist ka bill aur entries ka bill alag-alag bante hain.
8. **Badlaav (kuch delete nahi):**
   - Deal aur hisse sirf Owner aur Super Admin banate / badalte hain; har badlaav wajah ke saath history me.
   - Fixed rakam badh ya ghat sakti hai, par ab tak ke bill se kam nahi.
   - Jis hisse me entry ya bill ban chuka, uska tareeka nahi badalta; use "Band" karke naya hissa joda jaata hai.
   - "Band" hisse me nayi entry nahi; uski baaki rakam dikhti rehti hai.
   - Entry ka hissa bill banne tak badla ja sakta hai; badalne par entry dobara Checking me (aaj jaisa).
9. **Report:** Contractor report me hissa-wise: tareeka, Fixed rakam, bill bana, baaki, haazri aur kaam ka record. Fixed hisse ke liye tulna: "haazri ke hisaab se ₹X, kaam ke hisaab se ₹Y, Fixed ₹Z". Yeh sirf jaankari hai; paise par asar nahi.
10. **Jyon-ka-tyon:** LR number, stock nahi hilta, kharcha payment par banta hai, "Mahine ki table", shaam 8 baje ka summary, haq.

*Pockets:* L1 Deal aur hisse banana (entries par abhi koi asar nahi) → L2 Entry me hissa chunna (Haazri / Kaam / Bina deal) → L3 Fixed hisse ki entry (₹0, sirf record, nishaan, "Bill baaki" se bahar) → L4 Fixed deal ki kist ka bill → L5 Deal badalne aur band karne ke niyam + history → L6 Contractor report hissa-wise + tulna → L7 Naya guide likh kar rakhna aur Labour Register ke upar ki line me deals ka zikr.

### 5. Phase 3 — Speed (owner ki "Go" ke baad; teen kadam, har kadam ke baad report aur "Go")

**Kadam A — Ultra risk: Checking screen**

Aaj ki naap (test company, 1,097 waiting entries, dheema 4G + 4 guna dheema processor): saari entries ek saath banti hain (47,004 screen-tukde); ek letter type karne me 4,088 ms, tab badalne me 3,848 ms, module filter me 2,128 ms.

- **A1 — Pehle 50, phir "Show 50 more":** pehli 50 entries, sabse purani pehle. Neeche "Show 50 more" aur line "Showing 50 of 1,097". Search, tab, module, site aur date filter poori list par chalte hain. Filter / tab / search badalne par list pehli 50 par lautti hai; Verify / Flag ke baad nahi lautti.
- **A2 — Search me type karna na atke:** letter turant dikhta hai; list lagbhag 0.2 second ruk kar badalti hai. Nateeje wahi.
- **A3 — List ka data halka:** server list ke liye sirf wahi bhejta hai jo card, search aur filter ko chahiye (aaj 1.53 MB). Verify wala popup bilkul aaj jaisa.
- Jyon-ka-tyon: "Unchecked" ki ginti, tab aur module ki ginti, 500 wali seema aur uske notes, popup, 30 second ka timer, Pass / Flag ke niyam, maker-checker, TDS chips.
- Nishane (target, vaada nahi): jawab 2,100–4,100 ms → 200 ms se kam; screen-tukde 47,004 → 3,000 se kam; list ka data lagbhag 70% kam; entries, kram, ginti bilkul wahi.

**Kadam B — High risk**

- **B1 — Sada address:** Dashboard khule; jiske paas Dashboard nahi, uski pehli khuli screen. Owner, checker aur site supervisor teeno se jaanch.
- **B2 — Alert banner apni jagah rakhe:** laal patti wahin aur waisi hi; uski jagah pehle se khaali, to page neeche nahi khisakta.
- **B3 — Loading dhaancha asli jitna ooncha:** data aane par page nahi koodta.
- **B4 — Dues & Advance Book ki ginti halki:** aaj ek baar me 392 baar data maanga jaata hai; ab kuch hi baar. Har number paisa-paisa wahi.
- **B5 — Home ke royal figures halke, hamesha taaza:** koi yaad (cache) nahi; number apni screens se paisa-paisa milte hain.
- Nishane: page ka khisakna (CLS) Home 0.263, Checking 0.266, Payments 0.147 → teeno 0.1 ya kam. Home ke data ke liye 20 log ek saath: 5.8 second → 2 second se kam. Ek Home khulne par database ke sawaal: lagbhag 505 → 100 se kam.

**Kadam C — Medium risk**

- **C1 — Home ki low-stock line halki** (aaj 275 KB; ab sirf ginti aur upar ki 5 cheezein).
- **C2 — Payments / Bills / Challans ke chips tez** (216 ms → 100 ms se kam; ek page par 100 rows, ginti aur export aaj jaise).
- **C3 — Fonts halke** (sirf kaam ke font-wazan; farq dikha to pocket wapas).
- **C4 — Pehli baar khulna halka** (login / PIN ka code sign-in logon ke liye pehle se nahi aata; sign-in, PIN banana aur team join dobara poore jaanche jaate hain).
- **C5 — Files bhejne wala server** (files pehle se chhoti, tasveeron ki lambi yaad; yahi server Preview aur Live dono shuru karta hai, isliye sabse aakhir me, wapas lene ke pakke raaste ke saath).

## User flow

1. **Alert:** user kuch save karta hai; neeche message aata hai aur dark mode wale device par bhi saaf padha jaata hai.
2. **Salary:** owner Staff Master me staff kholta hai, "Salary options" me HRA par tick lagakar ₹3,000 likhta hai aur Salary TDS par tick lagakar ₹1,500. Payroll chalata hai. Slip me Basic, HRA, Salary TDS alag line me; Net wahi jo hona chahiye. Jis staff par tick nahi, uski salary sirf Base se banti hai.
3. **Galat slip:** owner pichhli slip par "Correct slip" dabata hai, HRA ki line hatata hai, wajah likhta hai. Slip Checking me jaati hai.
4. **Wallet:** owner Wallet Setup me purane wallet par "Disable" dabata hai. Box batata hai "₹4,200 hai; kul cash me nahi ginega". Haan karne par wallet neeche "Disabled wallets" me chala jaata hai, aur upar ke jod ke neeche "Disabled wallets: ₹4,200 (not in total)" dikhta hai. Zaroorat ho to "Enable".
5. **Salary TDS jama (Phase 2):** accountant TDS Register me Salary TDS ka baaki dekhta hai, "Deposit Salary TDS" me mahina chun kar staff tick karta hai, bank aur challan reference bharta hai. Checker pass karta hai. Baaki zero ho jaata hai.
6. **Labour deal (Phase 2):** owner Labour Register me deal banata hai: Plinth tak = Fixed ₹2,00,000; Pehli chhat = Haazri par; Doosri chhat = Kaam par (₹/sq ft); Teesri chhat = Fixed ₹1,50,000. Munshi rozana entry me hissa chunta hai. Plinth ki entries ₹0 ke saath sirf record banti hain; owner jab chahe "Fixed deal ki kist" se ₹50,000 ka bill banata hai; baaki ₹1,50,000 dikhta hai. Pehli aur doosri chhat ka bill entries se, aaj jaisa.
7. **Checking (Phase 3):** checker ko pehli 50 entries turant milti hain; search me har letter turant dikhta hai; aur dekhna ho to "Show 50 more".

## UI/UX feel

- Sab kuch aaj jaisa dikhta hai. Naye tick, button aur hisse usi screen ke rang aur dhang me bante hain.
- Naye labels English me: "HRA", "Salary TDS", "Others", "Add to salary", "Cut from salary", "Correct slip", "Disable", "Enable", "Disabled wallets", "Not in total", "Deposit Salary TDS".
- Labour Register ki screen apni aaj ki bhasha me rehti hai ("Nayi entry", "Haazri par", "Kaam par"); naye shabd usi dhang ke: "Deal", "Hissa", "Fixed amount", "Fixed deal ki kist", "Band".
- Paise wala har naya kadam pehle saaf shabdon me batata hai ki kya hoga, phir haan maangta hai.
- Koi naya rang, naya card ya nayi screen nahi; sirf Labour Register me ek naya "Deals" tab.

## Implementation phases

### Phase 1 — abhi banega (isi kram me)

| Pocket | Kaam | Pass hone ka matlab |
|---|---|---|
| P1 | Alert har device par padha jaaye | Dark aur light, dono me success / error / saadharan alert saaf padha jaata hai. Jagah, size, shabd wahi. |
| S1 | Apne-aap HRA band + staff par 5 options | Bina tick wale staff ki slip sirf Base se banti hai. Tick wale staff ki slip me wahi rakam jo likhi gayi. PF / ESI, advance recovery, purani slips paisa-paisa wahi. |
| S2 | Slip aur salary reports me naye options | HRA, Salary TDS, Others har jagah alag dikhte hain aur slip ke jod se milte hain. Purani slips ki reports nahi badalti. |
| S3 | Bani hui slip se galat HRA hatana | Sirf adhoori-paid slip badalti hai, wajah ke saath, aur Checking me lautti hai. Staff ka baaki utna hi ghat-ta hai jitna hataya gaya. |
| W1 | Wallet disable, paisa ho tab bhi | Owner / Super Admin paise wala wallet disable aur enable kar paate hain; baaki users ke liye aaj ka niyam. Disabled wallet kisi chunne wali list me nahi. Factory Cash wallet disable nahi hota. |
| W2 | Disabled wallet kul cash se bahar | Har screen par purana jod = naya jod + disabled wali line, paisa-paisa. Entries aur ledger nahi badle. |

Phase 1 ke ant me: har pocket ki jaanch wali report, phir owner ki "Go".

### Phase 2 — Salary TDS jama aur Labour Register ke deals (owner ki "Go" ke baad)

T1 TDS Register me Salary TDS → T2 "Deposit Salary TDS" → T3 CA ki kitabein → L1 Deal aur hisse → L2 Entry me hissa → L3 Fixed hisse ki entry → L4 Fixed deal ki kist ka bill → L5 Badlaav ke niyam → L6 Report → L7 Naya guide.

### Phase 3 — Speed (owner ki "Go" ke baad)

Kadam A (Checking): A1 → A2 → A3. Kadam B: B1 → B2 → B3 → B4 → B5. Kadam C: C1 → C2 → C3 → C4 → C5. Har kadam ke baad pehle-baad ki naap wali report aur "Go".

## Assumptions

**Kram**
1. Phase 1 = alert, salary options, wallet. Phase 2 = Salary TDS jama + Labour Register. Phase 3 = speed. Checking ki speed aakhir me isliye hai ki naye kaam paise ke sahi hone aur rozana ke kaam se jude hain. Owner chahe to Phase 2 aur Phase 3 ka kram badal sakta hai.
2. Purani BG / FD edit ke niyam, FD ke bina BG na banna (owner se minimum FD % chahiye), aur Deep API Audit is plan me nahi; jahan the wahin ruke hain.

**Alert**
3. Kaaran app ka hisaab padh kar mila hai; screen par dobara paida karna P1 ka pehla kadam hai. Agar kaaran kuch aur nikla, to pocket ruk kar report degi.
4. App me dark mode nahi hai, isliye alert hamesha light dhang me dikhta hai.

**Salary**
5. HRA, Salary TDS aur Others, teeno me rakam ₹ per month ya Base Salary ka % likhi ja sakti hai.
6. Salary TDS ka % Base Salary par lagta hai (PF / ESI jaisa), gross par nahi.
7. "Others" har staff par ek hi line hai; naam aur "Add" / "Cut" owner chunta hai.
8. PF 12% aur ESI 0.75% nahi badalte. Employer ka PF / ESI nahi badalta.
9. HRA aur Others (Add) gross, site ke kharche aur CTC me ginte hain, jaise aaj HRA ginta hai. Salary TDS aur Others (Cut) sirf Net ghatate hain.
10. Purani slips apne-aap kabhi nahi badalti. S3 sirf haath se sudhaar deta hai, aur sirf HRA, Salary TDS, Others ki line par. Poori pay ho chuki slip nahi badalti; wahan zyada diya paisa owner advance / recovery se sambhalta hai.
11. Phase 1 me Salary TDS sirf slip aur salary reports me dikhta hai. TDS Register se jodna aur "Deposit Salary TDS" Phase 2 me saath aate hain, taaki Register me kabhi aisi rakam na dikhe jise jama dikhane ka raasta na ho.

**Salary TDS jama (Phase 2)**
12. Tick ki hui har line poori jama hoti hai; aadhi nahi. Ek challan me kai staff.
13. Deposit sirf bank se, cash se nahi.
14. Galat deposit ko screen se cancel karne ka button is plan me nahi, jaise bill ke TDS deposit me aaj nahi hai.

**Wallet**
15. Paise wala wallet sirf Owner aur Super Admin disable kar sakte hain. Koi naya haq nahi.
16. "Disabled" aaj ki haalat hai: jo wallet aaj disabled hai, woh kisi bhi tareekh ke jod se bahar aur alag line me dikhta hai.
17. Disabled wallet se ya usme koi nayi entry nahi; pehle "Enable".
18. Build ke waqt har woh jagah dhoondhi jaati hai jahan wallets ka jod dikhta hai; sab par wahi niyam. Agar koi aisi jagah mile jo upar ki list me nahi, to report me likhi jaati hai.

**Labour Register (Phase 2)**
19. Deal zaroori nahi. Bina deal ke sab aaj jaisa; purani entries nahi badalti.
20. Ek hissa = ek tareeka. Mila-jula kaam ho to alag hissa banta hai.
21. Deal sirf Owner aur Super Admin banate / badalte hain. Koi naya haq nahi.
22. Fixed hisse ki entry ₹0 ki hoti hai aur phir bhi Checking me jaati hai.
23. Fixed rakam ab tak ke bill se kam nahi ho sakti; kist ka jod Fixed rakam se zyada nahi.
24. Fixed hisse ki tulna (haazri / kaam ke hisaab se) sirf jaankari hai.
25. Contractor ko bill se pehle diya paisa aaj jaisa Payments se hi jaata hai.

**Speed (Phase 3)**
26. Sirf Ultra, High aur Medium risk. "Risky" aur "Low risk" (analytics scripts, Live server ki taqat, Checking ka database index, logo ka size) plan me nahi.
27. Checking par ek baar me 50 entries; 500-prati-type seema aur uske notes nahi badalte.
28. Home ke royal figures "hamesha taaza": koi cache nahi, isliye nishana "100 se kam sawaal" hai.
29. Alert banner "wahi jagah, pehle se khaali": naye device par pehli baar page ek baar hil sakta hai.
30. Payments / Bills / Challans par 100 rows hi rehti hain.
31. Saare nishane lab ki naap hain (Preview, test company, banawati dheema phone). Asli phone par number alag ho sakte hain.
32. Fonts aur files wale server ke pockets tabhi rakhe jaate hain jab jaanch me kuch na badle; warna wapas.

**Sab par**
33. Kaam Preview me, jaanch test company me. Live par owner ke deploy karne par. Live par sign-in karke kuch nahi jaancha gaya.
