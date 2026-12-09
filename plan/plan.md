# SitePe: 10 lakh staff ek saath, 10,000 companies — tez, halka, airtight (11 Dec 2026)

SitePe ko is tarah taiyaar karna hai ki 10,000 companies ke 10 lakh staff ek hi waqt mein kaam karein aur har screen tez rahe. Kisi company ka hisaab ek paisa na bigde, aur kisi company ka data doosri ko kabhi na dikhe.
Ye kaam chhote, alag pockets mein hoga. Jo bana hai wo bilkul waisa hi chalta rahega. Saath mein CA module ke bache kaam aur poore app ka look bhi nikhara jaayega.

## Kiske liye
- **Owner (aap):** aapko har phase ke baad Hinglish report milegi: kya naapa, kya theek hua aur kitne bojh tak saboot hai. Aapka kaam sirf "Aapke aane par" list ki cheezein dena hai.
- **Staff (10,000 companies × 100):**
  - entry, list, ledger, Checking aur report har waqt tez chalengi
  - subah 9 baje ki bheed ho ya mahine ka aakhri din, speed wahi rahegi
- **CA:** Tally file aur CA Master Book sahi aur surakshit rahenge.

## Lakshya: "perfect" ka naap
"Perfect" ka matlab ye number hain. Har number saboot se pass hoga.

| Kya | Lakshya |
|---|---|
| Ek saath kaam karte staff | 10 lakh (10,000 companies × 100) |
| Bojh | Har active staff ~15 second mein ek request. Yani ~70,000 request/second aam waqt, aur bheed mein 2–3 guna (~2 lakh/second) tak ki taiyaari. |
| Roz ki screen (list, ledger, dashboard) | Server par 95% request 150 ms ke andar |
| Save (entry, payment, receipt) | Server par 95% request 300 ms ke andar |
| Bhaari report / export / Tally file | Background mein banegi. Screen kabhi nahi atkegi, tayyar hone par suchna. |
| Galti (error) | 0.1% se kam |
| Hisaab | ST7301 / WA2606 ke "sone ke number" ek paisa bhi nahi badlenge |
| Company ka data alag | Ek bhi aisa route nahi jo doosri company ka data de sake |
| Phone par pehli baar app khulna | 4G par 2.5 second ke andar. Doosri baar 1 second ke andar. |
| Ek company ka bhaari kaam | Doosri company ki speed par koi asar nahi |
| Data ka badhna | Saalon ke arabon (billions) records par bhi wahi speed |

**Do sacchi baatein:**
- **Server ka 150 ms India ki doori ke alawa hai.** Server America mein hai, isliye India ke user ko har request par 200–300 ms aur lagte hain. Isliye har screen 1–2 request mein khulegi. India region milne par ye 200–300 ms bhi khatam honge.
- **Preview mein 10 lakh ka asli test nahi ho sakta.** Preview chhota hai aur uska gateway bhaari bojh rok deta hai. Isliye saboot do hisson mein milega:
  1. Preview mein har request ka asli kharcha aur ek server ki kshamata naapi jaayegi. Usse hisaab nikalega ki 10 lakh ke liye kitne server aur database chahiye.
  2. Production jaisi jagah par 1,000 → 10,000 → 1 lakh → 10 lakh ka asli test hoga.

## Kaam ka tareeka (diamond aur golden rules)
- **Pockets:** har pocket ek hi kaam karega. Wo sirf apni jagah chhuyega aur doosre pocket ko nahi. Ek pocket poora sahi hone ke baad hi agla shuru hoga.
- **Jaanch:** har pocket mein 3–6 jaanch hongi. Jo jaanch 3 baar fail ho, wo wahin rukegi aur kaam agle pocket par chalega.
- **Har pocket ke baad teen milaan honge.** Ek bhi fail hua to pocket pass nahi hoga.
  1. sone ke number, ek paisa farq nahi
  2. speed, koi screen pehle se dheemi nahi
  3. pehle ki saari jaanch-scripts
- **Naya kaam band switch ke peeche aata hai.** Pehle "band", phir chupchaap saath chalna aur milaan, phir kuch hisse par, aur phir poora chalu. Koi gadbad ho to switch band karte hi purana tareeka turant wapas.
- **Kabhi rukna nahi:** jo sirf aap de sakte hain wo "Aapke aane par" list mein jaayega. Kaam agle pocket par chalega, aur wo bhi na ho sake to agle phase par.
- **Saar:** har pocket ke baad 2–4 line ka saar milega.
- **Kuch hatana:** koi feature ya asli data hatane se pehle aapko bataya jaayega. Akela apwaad: is plan ka nakli LOADTEST data.
- **Kahan kaam hoga:** sirf Preview par. Live, publish aur cron ko haath nahi lagega.
- **Kharcha:** aapki manzoori ke bina koi kharcha nahi hoga.
- **Aapka business logic nahi badlega:**
  - Dashboard, KPI, Profit, Ledgers, Checking aur Dues Book
  - Govt receipt ki income (gross − retention)
  - TDS/GST katauti ko kharcha maanna
  - retention aane par income
  - tax payment ko turant kharcha maanna
  - Tax Office ke figures
- **CA ka hisaab:** sirf CA Master Book aur Tally file ka alag nazariya rahega.

## Core features aur experience

### A. Suraksha jaal: badhiya banate-banate kharab na ho
- **Sone ke number:** ST7301 aur WA2606 ke ye number ek baar likhe jaayenge, aur har pocket ke baad dobara milaye jaayenge:
  - Dashboard KPI aur Profit
  - har ledger ka total aur closing
  - Checking ki ginti
  - Dues Book
  - bank book
  - GST sheet
  - CA Master Book
  - Tally file ki pehchaan
- **Speed ka hisaab-kitaab:** har zaroori screen aur API ka aaj ka samay likha jaayega, aur har pocket ke baad dobara naapa jaayega.
- **Company-alag jaanch:** ek company ka login doosri company ki har cheez maange. Jawab hamesha "nahi" hona chahiye.

### B. Scale jaanch (sirf padhna, koi badlaav nahi)
Poore app ki line-dar-line jaanch hogi. Har baat ka nateeja "theek hai / sudhaar chahiye" ke saath milega:

- **Har request ka kharcha:**
  - kitni der lagi
  - database se kitni baar poocha
  - kitna data aaya-gaya
  - kahin ek ke baad ek bahut saare chhote sawaal to nahi
- **Har khoj company se shuru:** har khoj company se shuru hoti ho aur uska sahi index ho. Bina seema wali khoj roz ki screen par kahin na ho.
- **Lambi list:** hamesha pages mein aaye, aur page agla/pichhla "nishaan" se chale. "Page 5000" jaisi dheemi ginti na ho.
- **Ek company, kai staff:** dekhna hai ki ek company ke 100 staff ek saath save karein to ek-ek karke line mein to nahi lagte. Aaj kuch save poori company ke liye ek lock lete hain. Isse paisa sahi rehta hai, par lock ka daayra entry, party ya site tak chhota kiya ja sakta hai ya nahi, ye jaancha jaayega.
- **Ek company ka bojh doosri par:**
  - Pichhli jaanch mein bank ka cache sab companies ke liye ek tha. Kisi ek company ka save sab companies ka cache tod deta tha.
  - App ke andar ki yaad (memory cache) kai server par kaam nahi karti.
  - Dono baatein dekhi jaayengi.
- **Database ko kai hisson mein baantne ki taiyaari (sharding):**
  - 10 lakh ke liye database ko company ke hisaab se kai machinon mein baantna padega.
  - Iske liye har "ek hi ho" wala niyam (jaise bill number) company se shuru hona chahiye.
  - Jo cheezein sab companies mein ek hon (company code, login, share link), unki alag jagah chahiye.
- **Login ki bheed:** subah ek saath hazaaron login hon to PIN jaanch aur har request ki pehchaan-jaanch kitni bhaari hai.
- **Bhaari kaam:** kaun-sa kaam screen ke saath chalta hai aur kaun-sa background mein. Background ka kaam aaj ek saath sirf 2 chalte hain, aur companies ki baari barabar nahi hai.
- **Badhta data:** saalon mein history, photos aur jobs ka data kaise badhega, aur purana data kahan jaayega. Entries hamesha rahengi.
- **Phone aur browser:**
  - app ka download size
  - pehli screen ka samay
  - lambi list ka scroll
  - kahan bina zaroorat bada code ek saath aata hai
- **Tally / CA ke naye hisse:** naye Tally register ke index abhi pehli request par bante hain. Niyam hai ki index sirf index-tool se bane, isliye ye bhi theek hoga.

Nateeja: ek **Scale report**, jismein sabse badi rukawatein number ke saath hongi aur har rukawat ka ek chhota sudhaar pocket.

### C. Kshamata ka hisaab (capacity model)
- Scale jaanch aur LOADTEST ke number se hisaab banega ki 10 lakh staff ke liye kya chahiye:
  - kitne app server
  - database kitne hisson mein, aur har hisse ka size
  - kitna Redis
  - background ke kitne worker
  - mahine ka andaazan kharcha
- Ye Phase 3 ka naksha hoga, aur aapko ek hi baar seedhe number ke saath milega.

### D. Nakli bojh (LOADTEST), sirf Preview mein
- "LOADTEST" naam aur tag ke saath asli jaisi nakli companies banengi:
  - kuch chhoti, kuch bahut badi
  - kuch mein 100 staff
  - saalon jitna data
- Bojh Preview ke andar se chalaya jaayega. Naap aisi hogi: 1, 10, 50, 100, 200 companies ek saath, padhna aur save dono.
- Har stage par dekha jaayega:
  - speed
  - galtiyan
  - database ka bojh
  - har save sahi likha gaya ya nahi
- **Naap ke baad saara LOADTEST data hata diya jaayega.** Pehle aur baad ki ginti saboot ke saath milegi.
- ST7301, WA2606 aur baaki companies ko haath nahi lagega. Pichhli baar ki load company LO2600 jaisi hai waisi rahegi.

### E. Sudhaar pockets (Scale report ke hisaab se, ek pocket mein ek)
Jo jaanch mein mila, wahi theek hoga. Bina naap ke koi badlaav nahi hoga. Sambhavit sudhaar ye hain:
- **Index:** har khoj ka company se shuru hone wala index, index-tool ke zariye.
- **Lambi list:** "nishaan" se chalne wale pages, aur har list ki seema.
- **Roz ki screens:** pehle se tayyar saar (summary) padhein. Dashboard ke liye ye pehle se hai, ledger aur Dues Book ke liye bhi dekha jaayega.
- **Cache:** har company ka apna. Ek company ka save sirf usi company ka cache tode.
- **Ek company ke kai staff:** lock ka daayra chhota (entry / party / site), par paisa hamesha sahi.
- **Background kaam:**
  - companies ki baari barabar
  - har company ki seema
  - bhaari report, export, GST sheet aur Tally file hamesha background mein
- **Login aur pehchaan-jaanch:** halki aur tez. Galat PIN ki baar-baar koshish par roak.
- **Bheed mein surakshit jawab:** ek company had se zyada request bheje to use "thoda ruk kar" ka jawab mile, aur doosri companies par asar na pade.
- **Phone par:** sirf zaroori code pehle aaye, baaki screen kholne par. Lambi list smooth scroll ho.
- **Database ko baantne ki taiyaari:** sab "ek hi ho" niyam company se shuru hon. Sab companies wali cheezein alag rahein.
- **Review ki do baatein:**
  - Refund ka save dobara hone par entry do baar na bane.
  - Tally batch banate waqt aadha likha hua na reh jaaye.

### F. Redis aur doosre server ke liye taiyaari
- **Redis:** app mein Redis pehle se jud sakta hai, par aaj wala bahut door hai (215 ms), isliye app MongoDB par chalti hai.
- **Region:** naap kar region bataya jaayega. Pichhli jaankari ke hisaab se server America West (Oregon) mein hai aur database us-central1 mein.
- **Redis aane par:**
  - har company ka cache
  - lock
  - bheed ki seema (rate limit)
  - background ki line

  Ye sab Redis par chalenge. Redis band ho to app aaj jaisi MongoDB par chalegi.
- **Padhne wala doosra database (replica):** bhaari reports wahan se padhi jaayengi. Iska design pehle se bana hai, aur ye switch ke peeche rahega.
- **Ek niyam hamesha:** save ke turant baad agli screen par wahi naya number dikhega. Purana cache ya replica kabhi purana hisaab nahi dikhayega.

### G. Look aur feel (sabse sundar, par halka)
- Har screen ek hi design-niyam se chalegi: rang, font, jagah, buttons aur khali-haalat. Pehle in niyamon ki jaanch hogi.
- Phir ek pocket mein ek screen ko nikhara jaayega:
  - naam, flow aur buttons ki jagah wahi rahegi
  - phone par pehle
  - padhne mein saaf
  - speed par koi asar nahi
- Har screen ka pehle/baad ka screenshot liya jaayega. Kuch bhi achha na lage to switch se purana look wapas.

### H. CA module ke bache kaam
- **CA period ki seema (suraksha):** share wale CA ke naye batch mein sirf usi ke period/site ke ulta voucher aayenge.
- **Batch ki entry list:**
  - Koi bhi purana batch kholo, har entry dikhegi: tareekh, section, number, party, rakam, voucher ID aur aaj ki haalat.
  - Excel download bhi milega.
- **A2 Tax jama aur refund:** "Party payments" se alag apna section hoga.
  - Income Tax → Advance Tax / Income Tax Paid (FY ke naam se)
  - GST challan → GST Electronic Cash Ledger
  - TDS jama → TDS Payable
  - Byaaj / late fee / penalty (agar alag likha ho) → Interest & Late Fee on Taxes
  - Refund mein ulta:
    - Income Tax refund → us FY ka Advance Tax
    - GST refund → GST Electronic Cash Ledger
    - deposit refund → us deposit ka ledger
    - refund ka byaaj → Interest on Refund (income)
- **A1 Govt receipt ki katautiyan:** har naam wali katauti apne ledger mein jaayegi.
  - Bank Dr (jo aaya)
  - TDS Receivable Dr
  - GST TDS Receivable Dr
  - Retention with Department Dr
  - Security Deposit with Department Dr
  - Labour Cess, Royalty Dr (Direct Expense)
  - Penalty / Time Extension Dr (Indirect Expense)
  - Baaki katauti Dr
  - Department (Debtor) Cr poore gross ka
  - Retention wapas mili to: Bank Dr / Retention with Department Cr
- **Phase 2:**
  - A3 Unregistered supplier ("ITC nahi milega")
  - A4 Contra (bank / cash / wallet)
  - A5 RA bill sale voucher (shuru mein band; sirf RA GST bhara ho tab)
  - site ko Tally Cost Centre ki tarah bhejna
  - purchase credit/debit note
  - nayi Tally company ke liye opening file
  - "tax due" sirf Payment dekhne ke haq walon ko
  - GST sheet ko download se pehle screen par dekhna
- **Pehle se ho chuka:** GST G1–G4 aur Tally T1–T6 (CHANGELOG, 10 Dec).

## User flow
1. **Aapke liye:** kuch nahi badlega, app waise hi chalegi. Har phase ke baad Hinglish report milegi. Usmein hoga:
   - pehle aur baad ki speed
   - kya theek hua
   - kitne bojh ka saboot hai
   - aage kya chahiye
2. **"Aapke aane par" list:** sirf wo cheezein jo aap hi de sakte hain. Kaam uska intezaar nahi karega. Jaise:
   - sahi region ka Redis
   - Phase 3 ka hosting faisla
   - production jaisi jagah par bhaari test ki ijazat
3. **Staff ke liye:** wahi screens, bas tez. Bhaari report ke liye "ban rahi hai, tayyar hone par batayenge" dikhega. Lambi list turant khulegi.
4. **CA ke liye:**
   - Tally settings mein "Tax jama aur refund" section
   - purane batch par "Entries dekho"
   - Govt katautiyan apne ledger mein

## UI/UX feel
- Aaj ke naam, flow aur aadatein wahi rahengi. Bas har jagah ek jaisa saaf look hoga:
  - shant rang aur saaf font
  - zaroori number bade aur saaf
  - phone par aaram se chalne wale bade button
- Speed dikhni chahiye:
  - screen turant khule, data aate hi bhar jaaye
  - save ke baad turant "ho gaya"
  - bhaari kaam ki progress saaf dikhe
- Halkapan: koi bhaari animation ya bina zaroorat ki tasveer nahi, jo phone ko dheema kare.

## Implementation phases

### Phase 1 (abhi banega): code ko 10 lakh ke liye taiyaar karna (sab Preview mein)
- **Suraksha jaal:** sone ke number, speed baseline aur company-alag jaanch.
- **Scale jaanch** (sirf padhna) aur Scale report.
- **LOADTEST:** banana, 1 → 200 companies ka naap, phir poora saaf karna (ginti ke saboot ke saath).
- **Kshamata ka hisaab:** 10 lakh ke liye server, database aur kharche ka naksha.
- **Sudhaar pockets:** Scale report ki rukawatein, ek pocket mein ek. Inmein ye bhi shamil hain:
  - index
  - pages
  - company-wise cache
  - lock ka daayra
  - background ki barabar baari
  - bheed ki seema
  - login
  - phone par halka code
  - database baantne ki taiyaari
- **Review ki do baatein:** refund ka dobara save, aur Tally batch ka poora-ya-kuch-nahi likhna.
- **Redis ki taiyaari aur sahi region ki report.** Redis aate hi switch ke peeche chalu hoga.
- **CA ke 4 kaam:** CA period ki seema, batch ki entry list, A2 Tax jama, A1 Govt katauti ledgers.

### Phase 2: tez se aur tez, aur sundar
- **Redis chalu:** Redis milte hi switch ke peeche chalu hoga, pehle chupchaap milaan, phir poora.
- **Bhaari reports doosre database (replica) se,** switch ke peeche.
- **Owner ke liye "System health" screen:**
  - sabse dheemi screens
  - galtiyan
  - har company ka bojh
  - background ki line
- **Look aur feel:** design-niyam ki jaanch, phir ek-ek screen ko nikhaarna.
- **CA:** A3, A4, A5 aur CA ke baaki Phase 2 kaam.

### Phase 3: 10 lakh ka asli saboot
- **Hosting:** kshamata ke hisaab ke mutabik production taiyaar hoga. Aapki manzoori ke saath, Emergent Enterprise ya apni hosting par:
  - kai app server jo bojh ke saath apne aap badhein
  - company ke hisaab se baanta hua database, har hisse ke saath replica
  - Redis cluster
  - phone/browser ke liye CDN
  - India region
- **Asli bojh test:** 1,000 → 10,000 → 1 lakh → 10 lakh staff, padhna aur save dono. Har stage par hisaab ki jaanch hogi.
- **Aafat ki taiyaari:** backup se wapsi ka abhyaas, purane data ka archive (entries hamesha rahengi), monitoring aur alert.
- **CA:** Tally Trial Balance milaan, state-wise IGST aur rate-wise GST saar.

## Assumptions
- 10 lakh staff ek saath active maane gaye hain. Har active staff ~15 second mein ek request bhejega, aur bheed mein 2–3 guna bojh hoga.
- Server ka samay India ki doori (200–300 ms) se alag ginaa gaya hai. India region Phase 3 mein aayega.
- Preview mein ek server ki kshamata saabit hogi. 10 lakh ka asli saboot sirf production jaisi jagah par, Phase 3 mein milega.
- Hosting, Enterprise, India region ya Redis ka koi kharcha aapki haan ke bina nahi hoga. Tab tak baaki kaam chalta rahega.
- LOADTEST data sirf Preview mein banega aur naap ke baad poora hataya jaayega. LO2600 ko haath nahi lagega.
- **Redis:** jab tak sahi region ka Redis na mile, app MongoDB par hi chalegi. Redis band ho to bhi app chalti rahegi.
- **Save ke baad turant sahi number:** kahin bhi purana cache ya replica nahi dikhega.
- **Paisa pehle, speed baad mein:** lock chhota karne se paisa bigadne ka zara bhi khatra ho, to lock waisa hi rahega.
- **Look:** naya look sirf saaf-safai aur ek jaisa-pan hai. Naam, flow aur buttons ki jagah wahi rahegi.
- **Diamond rules:** inhe memory mein likhe Golden aur Absolute rules maana gaya hai. Wo saare lagu rahenge.
- **CA ke niyam pichhle plan jaise:**
  - Bihar ke andar ka department maana gaya hai, isliye CGST + SGST aadha-aadha. Doosra state ho to IGST.
  - Tax ka jitna hissa app mein alag likha hai, utna hi alag ledger mein jaayega.
  - Tally voucher kabhi alter ya delete nahi hoga.
  - File sirf CA Master Book se niklegi.
- **Asli entries:** 1 January 2027 se shuru hongi. Scheduled kaam ki jaanch 2 January 2027 ko hogi.
