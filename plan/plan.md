# "धर्म" app pipeline v4: 35 badi reports, Create button, poora Checking

"धर्म" Android app ke liye SitePe ka pipeline aage badhega: Home par 35 badi reports, ek Create button jisse 7 tarah ki entry banti hai (photo ke saath), aur Checking dashboard website jaisa (Check / Flag / Reject).
Har number, har haq aur har save ka niyam website wala hi rahega. App khud koi hisaab nahi lagata.

## Kis ke liye

- **Owner:** phone par roz company, site, dues, register aur stock dekhta hai, aur zaroori entry wahin se karta hai.
- **Jude hue log (partner, staff, site wale):** jise website par jo haq hai, app me bhi bilkul wahi. Site wale ko sirf apni sites.
- **Checker:** phone se hi entries kholta hai aur Check / Flag / Reject karta hai.
- **App Agent:** "धर्म" app banane wala agent. Use is project se nayi guide aur naye pate milte hain.

## Core features aur experience

### 1. Home: 35 badi reports
Home par sirf yeh 35 reports, group me. Inke andar ke saare levels aur popup pehle jaise khulte hain. Baaki bani hui reports kahin nahi jaatin: Home ke neeche "Aur reports" me rehti hain.

**A. Company Report aur Current Insights (10)**
1. Company Report (Current Status)
2. Company Insights: saare cards ke 3 tab, aur 27 card popup
3. Profit (Gross aur Net): seedha profit popup tak
4. Total Party Dues
5. Concurrent Supplier Report
6. Concurrent Party (Except Suppliers)
7. Concurrent Site Report
8. Concurrent Party Report (Site-wise)
9. Loan Aggregate Report
10. Aggregate All Expense

**B. Saare Register (15)**
11. Bills Register *(naya)*
12. Payments Register *(naya)*
13. Govt Receipts (RA) Register *(naya)*
14. Daily Kharch Register *(naya)*
15. Other Income Register *(naya)*
16. Supplier Challan Register *(naya)*
17. Site Transfer Register *(naya)*
18. Salary Register: slips aur payment *(naya)*
19. Labour Register *(naya)*
20. Kiraya Register *(naya)*
21. Trip Register *(naya)*
22. Fee Register *(naya)*
23. TDS Register
24. PC Register
25. P2 Receipts Register

**C. Stock aur kaam (4)**
26. Real Stock Status
27. Stock Ledger: item ka aana, jaana, bacha *(naya)*
28. Site Cost
29. Work Programme

**D. Books aur hisaab (6)**
30. Dues & Advance Book
31. Bank Book
32. Cash Day Book
33. Individual Ledger
34. Universal Report (paanchon books, PDF / Excel)
35. Checking Dashboard

- **13 register naye bante hain.** Har ek me website wale filter, wahi totals aur wahi kram. Har ek ka "Report check" website ke number se paisa-paisa milata hai.
- **22 reports pehle se bani hain** aur bina badlaav ke Home par aati hain.

### 2. Create button (Home par): 7 tarah ki entry
1. **Supplier Challan:** supplier ka maal (suppliers ke liye bill nahi, challan banta hai).
2. **Individual Bill:** supplier ke alawa individuals ka bill (subcontractor, labour, staff claim, office kharcha). Supplier ka bill app se nahi banta.
3. **Payment:** party, staff, lender ya supplier advance ko.
4. **Daily Kharch:** wallet se roz ka kharcha.
5. **Govt Receipt (RA bill):** GST ke niyam website jaise. Site ki aakhri save hui receipt ka GST pehle se bhar jaata hai.
6. **P2 New Deal**
7. **P2 Receipt**

Har form par yeh niyam:
- **Ek hi form code:** pipeline har form ka dhaancha deta hai (khane, list, zaroori kya, niyam). App saaton form ek hi code se banata hai, jaise reports.
- **Save se pehle "Jaanch":** website ka apna hisaab dikhata hai ki kya save hoga (GST, TDS, net, wallet ka bacha paisa) aur kaunsi galti hai. App khud kuch nahi jodta.
- **Save website ke apne raaste se:** wahi niyam, wahi rok-tok, wahi galti ke shabd.
- **Double-tap ya network toot jaaye to bhi entry ek hi baar banti hai.** Dobara bhejne par wahi entry milti hai.
- **Checking:** har nayi entry website ki tarah Checking me "unchecked" jaati hai. History me "App se" likha aata hai.
- **Photo:** camera ya gallery se, ek entry par 10 tak. Phone par hi chhoti karke bheji jaati hai. Website par usi entry ke saath dikhti hai.
- **Haq:** jise jo type banane ka website par haq nahi, use woh type Create me dikhta hi nahi. Site wala sirf apni site chun sakta hai.

### 3. Checking Dashboard: website jaisa
- Ginti aur list type, site aur status ke hisaab se, website wale filter ke saath.
- Entry kholne par poori detail aur photos.
- Check, Flag (kaaran ke saath), Reject (kaaran ke saath) aur dobara check: website jaise niyam.
- Kholna "review shuru" maana jaata hai. Ek baar Checking me dekhi gayi entry delete nahi hoti.
- Jo niyam website par hai (jaise apni banayi entry khud check na karna, jahan laagu hai) wahi app me.
- Checking ka haq nahi to yeh hissa sirf dekhne ke liye.

### 4. Suraksha (pehle se bana sab waisa hi)
- App sirf ek darwaze se baat karta hai.
- Phone ka sign-in 8 ghante, sirf memory me.
- Emergency Lock aur Unlink usi pal app band karte hain. Lock ke dauraan na entry banti hai na Checking hoti hai.
- Naya: phone ka sign-in ab sirf in 7 types ki entry aur Checking ke kaam kar sakta hai. Website ki koi doosri cheez (Settings, edit, delete) nahi.

## User flow
1. App khulta hai → Darshan parda → PIN → Home (pehle jaisa).
2. Home par upar "Create" button aur Checking ki ginti, neeche 35 reports group me, sabse neeche "Aur reports".
3. Report par tap → website jaise filter → levels me neeche jaana → PDF / Excel jahan website deti hai → "Report check" OK.
4. **Create** → type chuno (sirf jinka haq hai) → form bharo → photo lagao → **Jaanch** → **Save** → "Entry ban gayi, Checking me gayi" aur entry number.
5. **Checking** → list → entry kholo (detail + photo) → Check / Flag / Reject → agli entry.
6. Kisi doosre ki save ke baad Home aur reports ke number naye aate hain, purane nahi.

## UI/UX feel
- Saaf aur halka: bade tap-area, ek haath se chale, dhoop me padhne layak.
- Har report aur form ek jaisa dikhta hai (ek hi drawing aur form code). Seekhna ek baar.
- Galti ki line seedhi aur website wale shabdon me, "Try again" ke saath. Kabhi galat ya adhoora number nahi.
- Save ke baad turant saaf hara sandesh aur entry number. Network gaya to bhara hua form bana rehta hai.
- App ke dikhne ke rang aur dhang App Agent guide ke niyam se banata hai. Yahan sirf pipeline aur guide.

## Implementation phases

### Phase 1: MVP (abhi). Chhoti, alag pockets
Har pocket sirf apna hissa chhuti hai aur alag jaanchi jaati hai. Website ki koi screen, number, report ya purana niyam nahi badalta.

| Pocket | Kaam |
|---|---|
| 1 | Home ki suchi: 35 badi reports group aur kram me, baaki "Aur reports" me (kuch hataya nahi) |
| 2 | Paise ke register: Bills, Payments, Govt Receipts, Other Income |
| 3 | Cash aur site ke register: Daily Kharch, Site Transfer, Supplier Challan |
| 4 | Logon ke register: Salary, Labour, Fee |
| 5 | Maal aur gaadi ke register: Kiraya, Trip, Stock Ledger |
| 6 | Create ki neev: form ka dhaancha, Jaanch, website ke raaste save, ek-hi-baar save, haq, history me "App se" |
| 7 | Photo: camera / gallery se, website ke photo store me, entry ke saath |
| 8 | Create: Payment, Daily Kharch |
| 9 | Create: Supplier Challan, Individual Bill |
| 10 | Create: Govt Receipt (RA) |
| 11 | Create: P2 New Deal, P2 Receipt |
| 12 | Checking website jaisa: kholna, Check / Flag / Reject, dobara check |
| 13 | Guide v4 (App Agent ke liye): Create, form, photo, Checking, naye register, namoone. Phir poori jaanch: purani 60 reports ke number wahi, website wahi |

Har naye register aur form ki jaanch sirf test companies (ST7301 / WA2606) me, Preview me. Har number website se paisa-paisa milta hai.

### Phase 2: aapke saath baat ke baad
- Baaki Create types, kul 12 tak (jaise Wallet transfer, Other Income, GRN, Consumption, Site Transfer, Labour, PC). List aapke saath final.
- Bina internet: phone par entry rakhna aur network aane par bhejna, bina doosri baar bane.
- App se apni unchecked entry sudhaarna (Flag hui entry ka jawab).
- Checking ki sooch phone par (Flag / Reject hui entry ki khabar).

### Phase 3: Settings aur aage
- App me Settings: logon ko jodna aur haq, Android app aur Security ke panne.
- Home par chhoti ginti aur aaj ka saar.
- Aur reports Home par, aapki pasand se.

## Assumptions (bina pooche liye faisle)
- "धर्म" app khud App Agent banata hai. Yeh project pipeline, naye pate aur guide banata hai, jaise pehle.
- 35 ki suchi upar wali hai. Jo reports bahar rahin (Loan & Interest, Audit CA, Lender Statements, P2 Summary / Pending, PC ki baaki, Subcontract, Tax Summary, Salary TDS baaki, Employee Tracking, Global History) "Aur reports" me chalti rahti hain.
- Supplier ka maal sirf Challan se. Bill sirf non-supplier individuals ke liye. Supplier bill app ke Create me nahi.
- App se sirf **nayi** entry banti hai. Edit, delete aur cancel website se (Phase 2 me Flag ka jawab app se).
- Create aur Checking ka haq har insaan ka website wala hi. Koi naya haq nahi bana.
- Photo: har entry par 10 tak, phone par chhoti karke. Website ka maujooda photo store hi.
- Phase 1 me internet zaroori hai. Network jaye to form bhara rehta hai aur dobara bhejne par entry ek hi baar banti hai.
- App se bani entry par website ke saare niyam: Checking, history, Tally / CA, wallet aur dues ke number. Inme kuch alag nahi.
- Phone ka sign-in ab entry aur Checking kar sakta hai, sirf in 7 types aur Checking ke liye. Lock, Unlink aur 8 ghante ka niyam waisa hi.
- Settings sab Phase 3 me. Koi nayi paid seva, SMS ya push Phase 1 me nahi.
- Jaanch sirf Preview me, test companies me. Live par sirf jab aap Publish karein. Koi data delete nahi.
