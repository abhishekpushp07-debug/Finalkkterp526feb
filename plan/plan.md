# SitePe Client Portal: client company ki sites ki reports, unki apni website par

Entry SitePe me hamari company me hi hogi. Har site aur har Individual par likha hoga ki woh kis client company (jaise "ABC Realty Pvt Ltd") ka hai.
Client ki booking website par ek button se SitePe ke halke, sirf-padhne wale report pages khulenge. Unme sirf usi client ka live data hoga, aur sirf wahi reports jo Owner ne tick ki hain.

## Kiske liye
- **Owner aur Super Admin (SitePe me):**
  - client banana;
  - sites aur Individuals par client ka tag lagana;
  - reports tick karna;
  - client ki nazar se khud dekhna;
  - key dena, badalna aur band karna;
  - log aur Check dekhna.
- **Client company ke log (jaise ABC Realty ke owner aur staff):** apni booking website se apni sites ka haal dekhna. Sirf padhna.
- **Booking website ka Emergent agent:** wahan sirf ek button aur ek chhota server step banana. Screens wahan nahi banengi.

## Neev ka niyam (sabse zaroori)
- **Client = sirf-padhne wala site-limited vyakti:** client ko theek wahi dikhega jo hamare us staff ko dikhta jise sirf un sites ka aur sirf reports padhne ka haq ho.
  - Yeh site-limited niyam SitePe me pehle se bana hai, har report me laga hai aur jaancha hua hai.
  - Iska anjaan raasta apne aap band rehta hai. Kisi report ka data padhne ka niyam tay na ho, to woh data nahi deta, poori company ka bhi nahi.
- **Portal ka koi apna hisaab nahi:** portal koi naya hisaab ya formula nahi banata. Woh wahi pipeline padhta hai jo Android app padhta hai.
- **Upar ke sirf teen client wale niyam:**
  1. Client ki site aur bahar ki kisi site ke beech ka transfer, doosri site ke naam ke saath (aapki pasand).
  2. Jo staff client se juda nahi, uska naam kabhi nahi.
  3. Andar ki baatein kabhi nahi (niche list).

## Core features aur experience

### 1. Client Companies master (Data Masters → Client Companies)
- **Har client ki line:**
  - naam;
  - portal par dikhne wala naam;
  - contact vyakti aur phone;
  - status: Active ya Band. Band karte hi uska portal bhi band.
- Add, Edit aur Delete, poori history ke saath.
- Jis client se koi site ya Individual juda hai, woh delete nahi hoga.

### 2. Site par client ka tag
- Site add/edit form me naya khana **"Client company"** hoga. Pehle se **"None (apni site)"** chuna rahega.
- Ek site ek hi client ki hogi.
- Sites list me client ka naam dikhega aur client ke hisaab se filter hoga.
- Tag lagana aur badalna sirf Owner aur Super Admin kar sakte hain. Har badlav history me jayega.

### 3. Har Individual par client ka tag
- Har Individual type (Staff, Supplier, Labour Contractor, Subcontractor aur baaki sab) ke form me naya khana **"Client company"** hoga. Pehle se "None" chuna rahega.
- Individuals list me client ka naam dikhega aur client ke hisaab se filter hoga.
- **Staff par asar (Phase 1):**
  - **Juda hua staff:** uska naam aur salary client ko dikhega.
    - Yeh tab, jab uski salary poori client ki sites par lagi ho.
    - Agar salary client ki site aur hamari kisi doosri site me bati hai, to us staff ki salary slip client ko nahi dikhegi. Yeh SitePe ka maujooda niyam hai. Us salary ka client ki site wala hissa site ke kul kharche me juda rahega.
  - **Bina tag wala staff:** naam kabhi nahi dikhega.
    - Uski jagah **"Other staff"** likha aayega: table, wallet ke naam, ya kisi line ke beech me bhi.
    - Rakam wahi rahegi, taaki site ka kharcha sahi rahe.
- **Baaki Individuals par asar (Phase 2):**
  - Party reports me juda hua Individual apni bina-site entries bhi client ko dikhayega, jaise opening balance ya bina site ka advance.
  - Phase 1 me in par tag lagaya ja sakta hai, par asar Phase 2 se hoga.

### 4. Client ko kya kabhi nahi dikhega
- **Doosri sites:** hamari koi doosri site, ya kisi doosre client ki koi cheez. Akela apvaad: transfer ki line me doosri site ka naam, par us site me andar jaane ka raasta nahi.
- **Poori company ke hisaab:** bank balance, loan, FD/BG, office kharcha, CA audit aur TDS. Yeh tabhi aa sakte hain jab aap kabhi kahen, aur unka apna pocket bane.
- **Hamare logon ki pehchaan:**
  - bina tag wale staff ka naam;
  - entry kisne banayi, kisne check ya reject ki.
- **Andar ka kaam:** Checking ka haal, andar ke remarks, edit history aur Global History.
- **Files aur number:** photos aur attachments; phone, PAN, Aadhaar aur bank khata number.
- **Filters ki list:**
  - Site list me sirf client ki sites.
  - Individual list me sirf woh log jo upar ke niyam se dikh sakte hain.
  - Item list me sirf client ki sites par aaye items.

### 5. Suraksha: chaar deewar
1. **Dayra:** client ka pravesh sirf uski sites aur ticked reports tak hai. Yeh SitePe ka maujooda site-limited niyam lagata hai.
2. **Sirf padhna:** client ka session sirf portal ke padhne wale raste khol sakta hai. Entry, edit, approve, delete aur settings ke raste nahi. Iske upar client ke paas sirf report padhne ka haq hai.
3. **Bhejne se pehle jaanch:** har page client ko jaane se pehle jaancha jaata hai.
   - **Bina tag wala staff:** naam "Other staff" se badal diya jaata hai.
   - **Bahar ki site:** transfer ki line ke alawa kahin aaye, to page nahi jaata. Client ko "Yeh page abhi nahi khul sakta" dikhta hai aur Owner ko laal alert.
4. **Apne aap ruk jaana:** chhupi cheez kisi page me pakdi jaaye (bahar ki site ya bina tag staff ka naam), to woh report us client ke liye turant ruk jaati hai, jab tak Owner use theek karke dobara On na kare.

### 6. Client Portal settings (Settings → Client Portal, sirf Owner aur Super Admin)
- **Switch:** poori company ka Client Portal On/Off, aur har client ka On/Off.
- **Reports tick list:**
  - Android app wali report list, unhi groups me.
  - **Tick sirf client-ready report par:** wahi report tick hoti hai jiska client wala pocket ban kar jaanch ho chuka hai.
  - Baaki reports dhundhli dikhengi: "Client ke liye abhi taiyaar nahi" ya "Poori company ki report".
- **Downloads:** har client ke liye On/Off. Pehle se On.
- **Website address:** page frame me sirf client ki likhi website par khulta hai.
- **Secret key:**
  - **Create:** key sirf ek baar dikhti hai.
  - **Rotate:** nayi key banti hai, purani 24 ghante aur chalti hai.
  - **Revoke:** key turant band.
  - Key history me kabhi nahi aati.
- **Client ki nazar se dekho:** Owner ek click me wahi portal kholta hai jo client dekhega.
- **Check:** har ticked report ke liye ✔ ya ✖. Isme yeh jaanch hai:
  1. Portal ke number = website ke number (client ki nazar se), paise tak.
  2. Koi bahar ki site nahi aati (transfer ki line chhod kar).
  3. Bina tag staff ka koi naam nahi aata. Hidden column (remarks, kisne banaya, Checking) nahi aate.
  4. **Farq ki wajah (sirf Owner ko):** client ke number hamari usi sites wali report se kahan alag hain, kitni rakam aur kyon. Jaise: bati hui salary ki slip list me nahi, ya bina-site entry.
- **Check kab chalta hai:**
  - Har raat apne aap.
  - Jab kisi report me badlav aaye, to us report ka Check bhi apne aap. Android app ke liye kisi report me badlav aaya, to client ke liye uski jaanch bhi ho jaati hai.
  - Jaanch 2 ya 3 fail ho, to report ruk jaati hai. Jaanch 1 fail ho, to Owner ko laal nishaan dikhta hai.
- **Access log:**
  - kab khula, kis staff ne (jo naam client ki website bheje), kaunsi report, kaunse filter, kaunsa download;
  - yahi Global History me "Client Portal" nishaan ke saath bhi dikhta hai;
  - client kabhi SitePe ka user nahi banta. Users list, staff list, Employee Tracking aur ginti me nahi aata.

### 7. Client Portal pages (SitePe par, sirf padhna)
- **Halka page:** alag, poora SitePe app load nahi hota. Isliye frame aur phone me bhi tez.
- **Upar:**
  - client ka portal naam aur "Prepared by <hamari company>";
  - "Read only";
  - "Live: abhi ka data".
- **Report list:** sirf ticked reports, Android app jaise groups me.
- **Report page:** isme hoga:
  - filters (sites, tareekh, aur report ke apne filters);
  - tiles, tables aur cards;
  - andar jaana (Company → Site → Entry);
  - search aur paging.
  Rakam paise tak, hamari website jaisi.
- **Downloads (agar On):**
  - har table ka Excel;
  - page ka PDF;
  - report ki apni PDF (jaise Subcontractor Statement).
  Inme wahi aata hai jo client ko screen par dikh raha hai.
- **Session:** usi tab me refresh par chalta rehta hai.
- **Saaf sandesh:**
  - "Session khatam. Apni website se dobara kholiye."
  - "Portal abhi band hai."
  - "Thoda ruk kar kholiye."
  - "Yeh report abhi uplabdh nahi."
  - "Abhi aapki koi site nahi."

### 8. Phase 1 ki reports: har report me client ko kya milega
- **Current Status:**
  - client ki har site ka card, aur unka jod company card ki jagah;
  - har tab ki entries;
  - bahar ki site se transfer doosri site ke naam ke saath.
  - FD/BG wala hissa nahi hoga.
- **Site Cost:** client ki ek site: kharid ka kharcha, bacha stock, fuel.
- **Cash Day Book:**
  - client ki sites ki cash entries;
  - wallet ka opening aur closing nahi hoga, kyunki woh poore wallet ka hota hai aur usme doosri sites ka cash bhi hota hai;
  - bina tag staff wala wallet "Other staff" ke naam se dikhega.
- **Subcontract:**
  - Subcontract Report, ek subcontractor ka hisaab aur Subcontract cards;
  - Subcontractor Statement PDF, sirf client ki sites ke saath.
  - Subcontractor ka paid aur balance sirf client ki sites ke bills aur payments se.

### 9. Client ki booking website par kya banana hai (bahut chhota)
- Key wahan ke server me secret ke roop me rakhi jaati hai. Browser me kabhi nahi.
- **"Site Reports" button:**
  1. Wahan ka server SitePe se ek kholne ka link maangta hai. Saath me apne staff ka naam bhi bhej sakta hai.
  2. Link 5 minute me ek hi baar khulta hai.
  3. Page frame me khulta hai. Frame na chale to naye tab me.
- Button kise dikhe, yeh wahan ki website tay karegi.
- **Guide zip:** us project ke agent ke liye. Usme hoga:
  - exact steps;
  - Preview aur Live ke address;
  - test ka tareeka;
  - har error ka matlab.

## User flow
1. **Owner:** Data Masters → Client Companies → "ABC Realty Pvt Ltd" jodta hai.
2. **Owner, sites:** ABC ki 3 sites par Client company "ABC Realty" lagata hai.
3. **Owner, Individuals:** ABC ke liye rakhe 2 staff par bhi "ABC Realty" lagata hai.
4. **Owner, settings:** Settings → Client Portal → ABC Realty:
   - Current Status, Site Cost, Cash Day Book aur Subcontract tick karta hai;
   - website address daalta hai.
5. **Owner, jaanch:**
   - **Client ki nazar se dekho:** sirf 3 sites dikhti hain. ABC ke 2 staff naam se dikhte hain, baaki "Other staff".
   - **Check:** sab ✔. "Farq ki wajah" me ek bati hui salary ka hissa dikhta hai.
6. **Owner:** **Create key** dabata hai, key aur guide zip booking website ke project me deta hai, aur **On** karta hai.
7. **ABC ka staff:**
   - apni website par **Site Reports** dabata hai;
   - Current Status me 3 sites dekhta hai;
   - ek site ki entries kholta hai aur PDF leta hai.
8. **Nayi entry:** supervisor ABC ki site par entry daalta hai. ABC ka staff agli baar kholta hai, to entry wahan dikhti hai.
9. **Owner, nigrani:** Access log aur raat ka Check dekhta hai. Kuch galat pakda jaaye to report khud ruki milti hai, laal nishaan ke saath.
10. **Band karna:** Owner Off ya Revoke dabata hai. ABC ki website par agli click par "Portal abhi band hai" dikhta hai.

## UI/UX feel
- Halka, tez aur saaf, SitePe aur Android app jaisa hi andaaz. Pehle tiles, phir table.
- Rakam paise tak, seedhi line me, kahin kati nahi.
- Client ka naam aur "Read only" hamesha upar.
- Phone par ek kolam aur badi tappable lines. Frame me bhi scroll theek.
- **Settings:**
  - har client ka ek card: On/Off, ticks, key, Check ka nateeja, ruki hui reports, log;
  - khatre wale kaam (Off, Rotate, Revoke) par bada Yes/No box: Yes laal, No saada.
- Saare labels English me, chhote Hinglish hint ke saath.

## Implementation phases
Har pocket alag hai aur pichla pocket poora jaanch ke baad hi agla banega.

**Kya waise hi rahega:**
- entries aur hisaab;
- sign-in (company code + phone + PIN, phone link);
- staff ke rights aur site-limited niyam;
- Android app;
- website ki maujooda screens aur reports.

**Naye pockets ka asar:**
- Naye tag aur settings kisi aur jagah asar nahi karte. Unhe sirf portal padhta hai.
- Client ka darwaza naya aur alag hai. Purane sign-in ke raste nahi badalte.
- Sirf ek pocket (bahar ki site ka transfer) SitePe ke padhne ke niyam ko chhuta hai. Woh bhi sirf client ke liye.
  - Uski shart: hamare har site-limited staff ki har report badlav se pehle aur baad me bilkul ek jaisi rahe.

- **Phase 1 (MVP, abhi banega), 12 pockets:**
  1. Client Companies master; site aur Individual par client tag; history.
  2. Client Portal settings: switch, ticks, Downloads, website address, key Create/Rotate/Revoke.
  3. **Client ka darwaza:**
     - 5 minute ka ek-baar ka link;
     - sirf-padhne wala session;
     - client ka dayra (sites aur ticked reports);
     - client user nahi banta.
  4. **Portal pages:** halka page, filters, levels, downloads, frame aur phone.
  5. **Bhejne se pehle jaanch:** "Other staff", hidden column, bahar ki site ka pehra, apne aap rukna, khulne ki seema.
  6. **Check:** chaaron jaanch, raat ki aur badlav ke baad wali jaanch, Access log, aur Global History ka nishaan.
  7. **Bahar ki site ka transfer:** naam ke saath, sirf client ke liye.
  8. Current Status (client wala roop).
  9. Site Cost (client wala roop).
  10. Cash Day Book (client wala roop).
  11. Subcontract: report, ek subcontractor, cards aur Statement PDF (client wala roop).
  12. Booking website ke agent ke liye guide zip.
- **Phase 2:**
  - **Party reports, har ek apna pocket:** Total Party Dues, Dues & Advance Book, Individual ledgers, Company Insights ke site aur party wale hisse. Saath me jude hue Individuals ki bina-site entries ka niyam.
  - **Naye pipeline reports:** Real Stock Status (bahar ki site ke stock transfer ke saath) aur Work Programme. Yeh client portal aur Android app dono me aayenge.
  - **Client Universal Book:** sirf client ki sites aur Individuals ki books.
- **Phase 3:**
  - client ka logo aur rang;
  - har mahine apne aap PDF pack (email ya WhatsApp);
  - client ke andar alag log ke liye alag reports;
  - photos aur attachments ka On/Off;
  - Owner ki website aur Android app me "Client company" filter aur Client Portal ka log;
  - aap kahen to Bank, Loan, CA jaisi reports ke client wale pocket.

## Assumptions (bina pooche liye gaye faisle)
- **Pages Android app jaise honge,** hamari website ki screens nahi. Website ki screens par Edit, Delete, Checking jaise kaam ke button hain. Unhe client ke liye chhupana jokhim hai, isliye wahi pipeline aur ek halka page.
- **Number:**
  - Client ke number hamari website ke usi niyam se aate hain jo site-limited staff par lagta hai.
  - Hamari site-filter wali report se kahin farq ho, to Owner ko Check me har farq rakam aur wajah ke saath dikhta hai.
- **Bati hui salary:** jis staff ki salary client ki site aur hamari doosri site me bati hai, uski slip client ko nahi dikhti. Uska hissa site ke kul kharche me rehta hai. Yeh SitePe ka aaj ka niyam hai aur badla nahi ja raha.
- **Checking:** check baaki wali entries bhi dikhti hain (aapki pasand), par Checking ka koi nishaan nahi. Final reject hui entry har jagah se hat jaati hai, jaise website par.
- **Remarks:** andar ke remarks client ko nahi jaate. Yahi niyam Subcontractor Statement PDF me pehle se hai.
- **Tag badalne ka asar:**
  - Site ya Individual ka client badalte hi uski poori purani history naye client ko dikhti hai, aur purane se turant hat jaati hai.
  - Tag hatane par dikhna band.
- **Band site:** client ki band (inactive) site "Band" nishaan ke saath dikhti hai.
- **Projects master** se alag: client company naya master hai.
- **Live padhna, copy nahi:** client ke server par hamara data jama nahi hota. Off ya Revoke karte hi sab band.
- **Session:** 60 minute kuch na karne par, ya 12 ghante baad, band.
- **Seema:** ek client ek minute me 60 report khol sakta hai.
- **Client ke staff ka naam** wahi likha jaata hai jo unki website bheje. Hum use jaanch nahi sakte.
- **Pvt Ltd ko SitePe login nahi milega.**
- **Kaun sambhalega:** client, tags, ticks, key aur ruki report ko dobara On karna, sab sirf Owner aur Super Admin.
- **Feature sabke liye:** har SitePe company me hoga, par tab tak band rahega jab tak Owner koi client na banaye.
- **Preview aur Live alag:** sab Preview me banega. Live par Owner ke deploy ke baad jayega. Live ki key Live SitePe me hi banegi.
