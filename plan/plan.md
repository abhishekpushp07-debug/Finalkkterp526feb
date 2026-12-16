# Purani tareekh ki entry: 72 ghante ki khidki, aur Wallet report mein naam + narration dono

Website aur धर्म app mein har entry ab aaj ke saath pichhle 3 din ki tareekh par bhi ho sakegi. Owner aur Super Admin par koi seema nahi.
Wallet report mein har line par paane wale ka naam upar dikhega aur narration uske neeche chhote akshar mein. Ab dono mein se koi gayab nahi hoga.

## Kiske liye
- **Site / office staff:** chalan, bill ya report der se aaye to bhi entry sahi tareekh par kar sakein. Woh tareekh 3 din tak purani ho sakti hai.
- **Owner aur Super Admin:** kisi bhi purani tareekh ki entry kar sakein. Galti theek karne ya purana hisaab daalne ke liye.
- **Checker:** use pata chale ki kaun si entry baad mein likhi gayi (Phase 2).
- **Wallet dekhne wale:** har kharche mein dikhe kisko diya aur kis kaam ke liye.

## Core features aur experience

### 1. 72 ghante ki khidki (Phase 1)
- **Kaun se din:** aaj aur usse pehle ke 3 din. Udaharan: aaj 16 December hai to 13, 14, 15 aur 16 chun sakte hain. 12 ya usse purani tareekh nahi chalegi.
  Din raat 12 baje (India time) badalta hai.
- **Kahan:** har us entry par jo kisi ek din ki hoti hai, puri website par. Isme yeh sab hain:
  - Chalan, Bill, Payment (Tax, P2, PC samet), aamdani aur RA receipt
  - Wallet ka kharcha, transfer aur adjustment; Daily Kharch aur doosre kharche
  - Labour register / haazri, Subcontract ka kaam
  - Stock: material aana, jaana, kharch hona; site transfer, wapsi
  - Staff advance aur uska hisaab
  - Loan, FD aur BG ki entries; salary ka bhugtaan
- **Edit:** kisi entry ki tareekh badli jaye to nayi tareekh bhi isi khidki mein honi chahiye. Edit ke baaki niyam jaise hain waise rahenge.
- **Owner aur Super Admin:** inke liye koi seema nahi.
- **Server khud jaanchega:** yeh niyam sirf screen par nahi, save karte waqt server par lagega. Isliye website, phone app ya kisi aur raaste se khidki se purani entry nahi ho sakegi.
- **Saaf sandesh:** khidki se bahar ki tareekh par save ruk jayega aur yeh sandesh aayega:
  "Sirf aaj aur pichhle 3 din (13–16 Dec) ki entry ho sakti hai. Isse purani entry Owner kar sakte hain."

### 2. Tareekh chunna aasaan (Phase 1)
- Har form ke tareekh box mein sirf allowed din khulenge. Baaki din halke (grey) dikhenge.
- Box ke paas chhote button: **Aaj · Kal · Parson · 3 din pehle**. Ek tap mein tareekh lag jayegi.
- Purani tareekh chuni ho to box ke neeche ek halki line: "Yeh entry 2 din purani tareekh par jayegi".
- Owner ke form mein buttons wahi rahenge, aur calendar mein koi bhi purani tareekh chuni ja sakegi.

### 3. Wallet report: naam upar, narration neeche (Phase 1)
- **Har line par:**
  - Upar paane wale ka naam (mota akshar): jise paisa diya, ya party, ya staff.
  - Neeche narration (chhote, halke akshar).
  - Sirf ek hi likha ho to wahi dikhega. Naam aur narration ek jaise hon to ek hi baar.
- **Kahan:**
  - Website ka Wallet ledger
  - Roznamcha / wallet ki doosri reports
  - In reports ki Excel / PDF: ek hi khaane mein do lines
- **Purani entries:** naam entry ya uske mool kharche/payment mein save hai, to purani entries mein bhi dikhega. Koi purani entry dobara likhi ya badli nahi jayegi.

### 4. Checking mein "baad mein likhi" ki pehchaan (Phase 2)
- Jo entry apni tareekh ke baad wale din likhi gayi, uske saath Checking mein chhota tag dikhega, jaise **"2 din baad likhi"**. Saath mein asli likhne ka samay bhi.
- Checker ka kaam pehle jaisa: Check / Flag / Reject.

### 5. धर्म phone app (Phase 2)
- **Phase 1 se:** server pichhle 3 din ki tareekh phone se bhi le lega.
- **Phase 2 mein:**
  - Phone ke Create forms mein wahi allowed din aur Aaj / Kal / Parson buttons.
  - Wallet ledger mein naam aur narration dono.
  - Checking mein "baad mein likhi" tag.
  - App agent ke liye guide 5.3: allowed din kahan se milte hain, sandesh, aur naam-narration ka roop.

## User flow
1. 16 Dec ko site supervisor Chalan form kholta hai. Tareekh mein aaj (16) laga hai. Kal, Parson aur 3 din pehle ke button hain.
2. Supplier ka chalan 14 tareekh ka hai. Woh "Parson" dabata hai, save karta hai, aur entry 14 tareekh ki ban jati hai.
3. Woh 12 tareekh likhne ki koshish kare to calendar mein 12 band dikhta hai. Seedha type kare to save par saaf sandesh aata hai.
4. Owner wahi form kholta hai. Use 10 November bhi chunne deta hai, entry ban jati hai.
5. 14 tareekh ki wallet report, khaate aur report mein woh entry apni jagah dikhti hai. Pichhle din ka balance usi hisaab se aage chalta hai.
6. Wallet ledger mein line aisi dikhti hai: upar **"Ramesh chai wala"**, neeche chhote akshar mein "5 log ki chai, site A".
7. (Phase 2) Checker ko Checking mein yeh entry "2 din baad likhi" tag ke saath dikhti hai.

## UI/UX feel
- Abhi jaisa hi roop. Koi naya page ya naya design nahi.
- Tareekh ke buttons chhote aur gol, website ke rang mein. Daba hua button ubhra hua.
- Khidki se bahar ki tareekh ka sandesh shaant rang mein, laal chetavni nahi. Ek line mein bataye kya chalega aur kaun kar sakta hai.
- Wallet line mein naam saaf aur mota; narration halke rang mein uske theek neeche. Table ki line thodi oonchi hogi, columns wahi rahenge.

## Implementation phases

### Phase 1: Face 1, 25 pockets (abhi banega)
- 72 ghante ka ek hi niyam: aaj + pichhle 3 din, India time. Server par lagega, har entry ke save aur tareekh-edit par.
- Owner aur Super Admin ke liye koi seema nahi.
- Website ke har entry form mein tareekh box: allowed din, Aaj / Kal / Parson / 3 din pehle buttons, purani tareekh ki line.
- Khidki se bahar par saaf sandesh, har form mein ek jaisa.
- Wallet ledger, Roznamcha / wallet reports aur unki Excel / PDF mein naam upar, narration neeche.
- Pockets ek-ek kaam ke hisaab se: pehle niyam, phir har form, phir wallet report. Har pocket alag rahega taaki ek ka kaam doosre ko na chhede.

### Phase 2: Face 2, 25 pockets (Phase 1 ke baad)
- Checking mein "baad mein likhi" tag (website).
- धर्म app: Create forms mein allowed din aur buttons, Wallet ledger mein naam + narration, Checking tag.
- App agent ke liye guide 5.3 aur nayi book.

### Phase 3: sirf Owner ke kehne par
- Owner settings se khidki chhoti ya badi karna (48 / 72 / 96 ghante).
- Kisi ek vyakti ko Owner ki taraf se zyada din ki chhoot.

## Assumptions
- **72 ghante ka matlab:** aaj + pichhle 3 poore din (calendar ke hisaab se, ghante gin kar nahi). Yeh aapke udaharan jaisa hai: 16 ko 13, 14, 15, 16.
  Din India time par raat 12 baje badalta hai.
- **"Owner" ka matlab:** company ka Owner aur Super Admin. Baaki sab, admin aur manager samet, 72 ghante ke niyam mein.
- **Aage ki tareekh:** aaj ke baad ki tareekh ka niyam jaisa abhi hai waisa rahega. Jaise TDS jama karne ki aage ki tareekh, jo pehle se chalti hai.
- **Jo tareekh entry ka din nahi:** in par niyam nahi lagega. Jaise due date, wapsi ki tareekh, FD maturity, cheque date, salary ka mahina.
  Opening balance / shuruaati setup ki tareekh bhi apne niyam par rahegi.
- **Jo form pehle se purani tareekh leta hai:** agar koi form abhi 3 din se purani tareekh leta hai, woh tang nahi kiya jayega, bina badle rahega.
  Build ke waqt aise forms ki suchi aapko di jayegi.
- **Band cheezein band hi rahengi:** band (inactive) site, lock ki hui salary slip aur Emergency Lock purani tareekh se bhi nahi khulenge.
- **Hisaab:** purani tareekh ki entry se us din ke baad ke balance aur reports apne aap sahi ho jayenge. Koi purani entry, koi number, koi calculation badla nahi jayega.
- **Checking:** nayi purani-tareekh wali entry baaki entries ki tarah Checking mein pending jayegi, chahe us din ki baaki entries check ho chuki hon.
- **Wallet:** naam wahi dikhega jo entry ya uske mool kharche/payment mein save hai. Naya data nahi banaya jayega.
- **Phone:** Phase 1 se server phone ki pichhle 3 din wali entry bhi le lega. Phone ki screen ka badlaav Phase 2 mein.
