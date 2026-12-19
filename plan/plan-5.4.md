# SitePe + धर्म — Agle 3 Phase (Reports, Files aur Account ki pakki suraksha)

SitePe website aur धर्म phone app ek hi account system hain. Saare figures company-wise website se aate hain.
In phases me naya kuch bada nahi banega. Jo ban chuka hai use pakka kiya jaayega: sahi Hindi PDF, purani files par haq ki jaanch, guide me sample answers, aur account band hone ka bharosemand tareeka.

## Kiske liye
- **Owner:** company ki reports, Checking aur staff accounts ka malik.
- **Staff (Checker, Supervisor, Accountant):** wahi dekhte hain jiska haq website ke Role me diya gaya hai.
- **App Agent:** dharm app banane wala. Use guide book me har report ka asli namoona chahiye.
- **Platform CEO:** saari companies sambhalta hai.

## Mukhya features aur anubhav

### 1. Haq hatne par purani Excel/PDF band
- Phone par bani Excel/PDF download karte waqt dobara jaancha jaayega:
  - report dekhne ka haq,
  - export ka haq,
  - us site ka haq,
  - paise/billing dekhne ka haq.
- Inme se koi bhi haq ab nahi hai to file nahi milegi. Saaf wajah dikhegi, jaise "Is site ka haq ab aapke paas nahi hai".
- Company ki books, entries ya history kuch nahi mitega.
- **"Purani copy" ka matlab:** har vyakti ke paas har type (Excel / PDF) ki sirf ek taiyar file rakhi jaati hai. Woh vyakti agli file banata hai to nayi file purani ki jagah le leti hai. Yeh sirf download wali copy hai, hisaab ka data nahi.
- Haq wapas milne par vyakti nayi file bana sakta hai.

### 2. Hindi shabdon ki sahi printing (PDF)
- Hindi naam, jaise "राम", "श्रीकृष्ण" aur matra wale shabd, PDF me jude hue aur sahi dikhenge, toote dabbe nahi.
- **Kya har report touch hogi? Nahi.** Phone ki saari reports ki PDF ek hi saajhe "PDF printer" se banti hain. Sirf us printer ka font aur akshar jodne ka tareeka badlega.
- Kisi report ka hisaab, rows, totals ya filter nahi chhue jaayenge.
- **Report tootegi? Nahi.** Har report ki PDF badlav se pehle aur baad me banakar milayi jaayegi. Rows ki ginti aur totals hubahu same hone chahiye, sirf akshar sudhrenge. Ek bhi report alag nikli to badlav wapas.
- Website ki PDF (ledger, salary slip waghera) alag printer se banti hain. Unhe Phase 2 me ek-ek karke, isi jaanch ke saath theek kiya jaayega.

### 3. Guide book me "Sample answers" page
- Guide book me naya page judega: 25 naye reports me se har ek ka chhota asli jawab, test company se.
- Har namoone me yeh dikhega:
  - kaunse filter bheje,
  - kya tiles, table aur total aaye,
  - agle page ki jaankari sahi.
- Phone number aur niji jaankari hata di jaayegi.
- Namoone ka "aur rows hain / kul rows" wala hissa asli report se mel khayega (review ki galti 586 theek).

### 4. Account band karne ki suraksha (review 33 ki bachi galtiyan)
Approval, cancel ya band karne ka kaam beech me atak jaaye, ya do log ek saath button dabayein, tab bhi aakhir me sahi haal hi bachega:
- **Staff ki band-request:** Owner ne manzoor ki to phone link aur PIN bhi band honge. Staff ne pehle wapas le li to account band nahi hoga. Dono ek saath hue to ek hi jeetega, saaf.
- **Owner ka company band karna:** cancel kiya to 30 din baad company band nahi hogi. Band karna chuna aur beech me atka, to company khulte hi baaki kaam pura ho jaayega.
- **Users screen:** band ho chuka account kisi purane click se dobara chalu nahi hoga.

## User flow
1. Staff phone par report kholta hai → Excel/PDF banata hai → download karta hai.
2. Owner website par us staff ka haq ya site hata deta hai.
3. Staff purani file kholta hai → "haq nahi hai" wajah dikhti hai, file nahi milti.
4. Hindi naam wali report ki PDF → naam sahi jude hue dikhte hain, numbers pehle jaise.
5. App Agent guide kholta hai → Sample answers page par har naye report ka asli jawab dekhta hai.
6. Staff band-request bhejta hai → Owner manzoor ya mana karta hai → sahi haal turant aur pakka.

## UI/UX ka ehsaas
- Koi naya screen design nahi. Jo screens hain wahi rahenge, sirf saaf Hinglish sandesh judenge.
- PDF ka look aaj jaisa hi rahega. Bas Hindi akshar sahi honge.
- Har mana kiye gaye kaam par ek line ki wajah aur aage kya karein, jaise "Owner se site ka haq maangiye".

## Implementation phases

### Phase 1 — MVP (abhi banega)
Har pocket alag aur chhoti hogi, aur dusri pocket ko nahi chhuegi:
1. **Purani file par haq jaanch:** report, export, site aur paise dekhne ka haq, download ke waqt.
2. **Hindi PDF:** sirf phone reports ka saajha PDF printer. Har report ka pehle/baad ka milaan.
3. **Guide "Sample answers" page:** 25 naye reports. Pagination jaankari sahi.
4. **Account band suraksha:** staff approve/withdraw, Owner cancel/30-din, Users screen dobara chalu na ho.

### Phase 2 — Sign-out aur background kaam ki pakki
- Sign out ke kone wale haalat:
  - token purana ho to galat "sab jagah sign out" na dikhe,
  - CEO Logout par chetavni,
  - server atke to bhi device se sign out ho jaaye.
- Background kaam:
  - progress kabhi peeche na jaaye,
  - double tap par do kaam na banein,
  - Excel aur PDF alag filter se ek doosre ko na mitayein,
  - haq badle to Check ka summary bhi naya ho,
  - progress tez rahe.
- Website ki PDF me Hindi: ek-ek printer, har ek ka pehle/baad milaan.
- Android settings page me guide version (5.4.1) dikhe.

### Phase 3 — Purane khule hisaab ke mudde
- Purani company me Daily Kharch category pehli save par na khoye (R-BUG-477).
- Stock ka naam badalne par purani khareed ka naam na khoye (R-BUG-465/440).
- Opening TDS ka ₹120 farq.
- Tareekh filter par Checking ke counters bhi filter ho.
- Sirf "late" entries wala Checking filter.
- Aadhi raat ke baad ~60 second ki deri.
- Purani entry badalte waqt tareekh ki chhoot.
- P2 / loan remarks.
- Mobile entry forms tab tak shuru nahi honge jab tak Owner na kahe.

## Assumptions (bina pooche liye gaye faisle)
- **Phase 1:** chaaron pockets abhi banengi. Account-band suraksha bhi isme hai, kyunki yeh Play Store ke liye zaroori aur ban chuke feature ki sachchai hai.
- **Hindi PDF:** Phase 1 me sirf phone report PDF. Website PDF Phase 2 me, taaki ek saath kai printer na badlein.
- **Hindi font:** Hindi ke liye ek muft, khula font (Noto Sans Devanagari jaisa) PDF me lagega. English ka look nahi badlega.
- **Purani file:** sirf download band hoga, koi file turant mitai nahi jaayegi. Agli file banne par purani khud badal jaati hai, jaise aaj hota hai.
- **Haq ki jaanch:** jo haq file ke andar ka data dikhata hai woh har bar dobara dekha jaayega. Ismein report, export, site aur paise/billing ka haq shaamil hai.
- **Sample answers:** test company (ST7301) ke asli jawab honge, phone number aur niji jaankari ke bina. Sirf 25 naye reports. Create forms ke namoone nahi, kyunki mobile entry abhi nahi.
- **Pichhle niyam lagu rahenge:**
  - kuch hard-delete nahi hoga,
  - preview me likhna sirf ST7301 aur WA2606 me,
  - FU1750, LO2600 aur JO2026 sirf padhne ke liye,
  - koi raat ka (cron) kaam nahi,
  - salary ke purane niyam jaise the,
  - koi file badhegi nahi.
- **Version:** Guide aur version 5.4.1 hi rahega. Phase 1 ke baad changes note me "5.4.2" likha jaayega.
