# SitePe — "धर्म" owner app ke liye Report Pipeline, App Agent Guide, phone jodna / hatana aur Emergency Lock

Website entry ki jagah rehti hai; ek alag Android app "धर्म" owner ko wahi reports, wahi filters aur wahi number sirf padhne ke liye dikhata hai.
Is plan me website ki taraf ka kaam banta hai: ek hi report pipeline, App Agent ke liye poora guide, phone ko jodne / hatane ka tareeka, aur ek emergency taala jo poori company ko safed kar deta hai.

(Pichhla plan — Salary TDS, Slip PDF, Labour deals, speed — Preview me poora ho chuka hai; uska record `memory/POCKET_PROGRESS.md` me hai. Us plan ki "baaki kaam" wali list is plan ka hissa nahi.)

## Who it's for

- **Owner:** phone par roz company ki reports dekhta hai; phone approve karta hai; zaroorat par poori company ko lock aur phir open karta hai.
- **Partner:** owner ke approve kiye phone par app chalata hai; PIN pata hona zaroori hai.
- **App Agent (alag agent):** sirf guide padh kar Android app banata hai; koi hisaab khud nahi lagata.
- **Website ke baaki log (staff, munshi, checker, accountant):** Phase 1 aur 2 me unke liye kuch nahi badalta. Lock lagne par unki screen safed ho jaati hai.
- **CA:** lock ke dauraan CA ka link bhi safed.

## Core features and experience

### 1. Golden rules (owner ke shabd — guide me har phase ke baad dobara likhe jaate hain)

> Always work in small and perfect pockets. Work in a way such that editing or working in a packet will not effect or disturb another packsts. Do not rush. Give your best. Be very, very sensitive to what we have already built. We have done great work. We are at the last phase of our application platform, so be very, very sensitive. Remember, we are building the world's lightest, most efficient, more importantly, most powerful, ultra-capable platform for my needs, and that must be perfect.

In par chalne ke niyam:

1. Ek samay par ek hi pocket. Agla tabhi shuru jab pichhla alag se jaanch kar pass ho.
2. Har pocket sirf apne hisse ko chhuta hai.
3. Phase 1 aur Phase 2 me website ki koi screen, koi number, koi haq, koi entry nahi badalti. Pipeline sirf padhta hai; kuch likhta ya delete nahi karta.
4. Agar pipeline ka number website ke number se alag nikle, woh pocket rukti hai aur farq "Findings" me likha jaata hai; baaki kaam chalta rehta hai. Website ka number "theek" karne ki koshish is plan me nahi hoti.
5. Sign-in ko chhune wala kaam (phone jodna, lock) sabse aakhir me, akela, Phase 3 me.
6. Jo pocket surakshit tareeke se nahi ban paati, use pehle jaisa karke "Nahi bani" list me likha jaata hai.
7. Jaanch sirf test company me, Preview me. Live par tabhi jab owner deploy kare.
8. **Owner ka hukm: phases ke beech rukna nahi.** Har phase ke ant me alag se testing hoti hai; pass hote hi agla phase apne-aap shuru hota hai. Beech me owner ki "Go" nahi maangi jaati.
9. Owner ko report sirf ek baar: jab teeno phase ban chuke hon aur sab kuch dobara jaancha ja chuka ho. Owner 12 ghante tak intezaar ke liye taiyaar hai; jaldi nahi.
10. Sawaal nahi pooche jaate; faisle khud liye jaate hain aur aakhri report me likhe jaate hain. Jis pocket ka jawab sirf owner de sakta hai, woh pocket nahi banti: "Nahi bani" list me wajah ke saath jaati hai, aur kaam agli pocket par badhta hai. Jo pockets us par tiki hain, woh bhi usi list me jaati hain.
11. Bahut zaroori ho to poore kaam me zyada se zyada ek baar sawaal bheja ja sakta hai (us ek baar me kai sawaal ho sakte hain); tab bhi baaki pockets ka kaam chalta rehta hai.
12. Phase ki testing me jo fail ho, pehle wahi theek hota hai. Jo theek na ho sake use pehle jaisa karke "Nahi bani" list me likha jaata hai; kaam rukta nahi.

### 2. Kaun kya banata hai

| Kaam | Kaun |
|---|---|
| Report pipeline, global lists, number ka milaan, error check | Yeh project (website wala agent) — App Agent se pehle |
| App Agent ka guide (GitHub me) | Yeh project |
| Website me "Android app" aur "Security" settings; lock / open | Yeh project (Phase 3) |
| Android app "धर्म": Darshan parda, PIN, Home, report screens, filters | App Agent, guide ke hisaab se |

### 3. Report pipeline (ek hi darwaza)

App saari reports ek hi jagah se padhta hai. Is darwaze ke 5 hisse:

1. **Report list:** har report ka naam, group, matlab, uske filters aur uske levels.
2. **Global lists:** filter me chunne wali har list (section 6).
3. **Report ka data:** har jawab me — report ka naam, lage hue filters shabdon me, tareekh ("from–to" ya "as of"), number, aur neeche utarne ke levels: company → site → Individual type → Individual → entry.
4. **Report check:** har report ke liye — khul rahi hai ya nahi, uska jod apne source se mil raha hai ya nahi, aur error ho to saaf shabdon me kya.
5. **Guide ka version:** pipeline batata hai ki woh guide ke kis version se mel khata hai.

Niyam:
- Pipeline website ke usi hisaab se number leta hai jisse website ki screen leti hai. Koi doosra formula nahi banta.
- App koi jod, ghatav ya percentage khud nahi nikalta; jo number pipeline deta hai wahi dikhata hai.
- Har report me wahi filters jo website par us report me hain — "website jaisa".
- Number hamesha taaza; koi purana rakha hua (cache) number nahi.
- Lambi list 50-50 karke aati hai (search ke saath); lambi table 100-100 rows me — jaise website par.
- Haq wahi jo website par: jis user ko website par jo report nahi dikhti, pipeline bhi nahi deta. Site-limited user ko sirf apni sites.

### 4. Har report ke 10 point (guide me har report isi dhaanche me)

1. **Naam** (website par jo likha hai).
2. **Pata:** website par kahan khulti hai, aur pipeline me uska pata.
3. **Pipeline kaun banata hai:** yeh project, App Agent se pehle; bani hai ya abhi baaki.
4. **Matlab:** report kya batati hai.
5. **Iraada:** owner ise kyun dekhta hai.
6. **Filters:** kaun-kaun se, aur har filter kis global list se bharta hai.
7. **Kya samajhna hai:** number padh kar owner ko kya pata chalna chahiye; kaun sa number kis se judta hai.
8. **Global lists aur levels:** is report me supplier / har type ke Individual / item / site ki poori list filter me aa rahi hai ya nahi (haan / nahi), aur company → site → type → Individual tak utarna hota hai ya nahi.
9. **Number ka milaan:** website ka number = pipeline ka number, kis filter par, kis test company me — saboot ke saath.
10. **Error check:** kya jaancha jaata hai, aur report na khule to app kya dikhaye.

### 5. Report groups (owner ki list)

| Group | Andar kya | Phase |
|---|---|---|
| Current Status | Company card, har site ka card, saari sites ek saath | 1 |
| Total Party Dues | Card → type → Individual; dues aur advance alag; lender me principal aur interest alag | 1 |
| Company Insights | Har card aur har card ka drill-down | 2 |
| Universal Report | Paanchon books: Whole-company, Finance, Site, Stock, Party. 14 chapters. Saare filters: sites, party types, parties, item categories, items, Due / Advance / Settled, "due above", "not paid for N days", tareekh, comparison (month / quarter / year / chosen dates), unit (Auto / Cr / Lakh / Exact), chapters ka chunaav aur kram, site cards. Website par bane saved views. PDF aur Excel. | 2 |
| Books | Dues & Advance Book, Bank Book, aur website par jo bhi book hai | 2 |
| Individual ledgers | Har type ke Individual ka ledger: Supplier, Contractor, Lender, Staff aur baaki har type | 2 |
| P2 reports | Website par jitni hain, sab | 2 |
| PC reports | Website par jitni hain, sab | 2 |
| Government money | TDS Register (bill, payment, Salary TDS), Tax report, GST, "TDS with Govt", Govt ko dena baaki — poore detail me, site ke total ke saath | 2 |
| Employee tracking | Website jaisa | 2 |
| Global history | Website jaisa | 2 |
| Checking dashboard | Sirf dekhna: ginti aur list. App se Pass / Flag nahi hota. | 2 |

Guide ki poori report list Phase 1 me hi banti hai (har report ke 10 point), chahe uski pipeline Phase 2 me bane.

### 6. Global lists (owner ka point 2)

Pipeline yeh lists deta hai, har ek search ke saath aur poori (chahe 5,000 naam hon):

- Sites
- Individual types
- Individuals — har type ke alag (Supplier, Contractor, Lender, Staff, aur baaki har type) aur sab ek saath
- Items aur Item categories
- Budget heads
- Bank / cash accounts
- Staff / users (Employee tracking aur history ke liye)
- Modules (Global history aur Checking ke liye)

Guide me ek alag table "Global list check": har report × har filter → kaun si list, website par poori aa rahi hai (haan / nahi), pipeline me poori aa rahi hai (haan / nahi).
Jahan website ki kisi report me koi zaroori global list filter me nahi hai, woh "Findings" me naam ke saath likha jaata hai. Use chupchaap joda nahi jaata, taaki website aur app ka number hamesha ek rahe; jodna hai ya nahi, yeh owner aakhri report dekh kar tay karta hai.

### 7. Number ka milaan aur error check (owner ke point 9 aur 10)

- Har report ke liye test companies me: website wala number aur pipeline wala number, ek hi filter aur ek hi tareekh par, paisa-paisa barabar. Yeh saboot guide ke point 9 me likha jaata hai.
- Milaan har level par: company ka jod = sites ka jod = types ka jod = Individuals ka jod, jahan website par bhi aisa hai.
- Report na khule to pipeline saaf jawab deta hai ("This report could not be read: …"); app wahi line dikhata hai, aadha ya andaze ka number nahi.
- Poora "Report check" har phase ke ant me, aur sab ke ant me ek baar phir, chalaya jaata hai; nateeja aakhri report me lagta hai. App ke andar owner ek-ek report ka check maang sakta hai.
- Website par koi nayi screen nahi banti.

### 8. App Agent ka guide

- Jagah: isi project ke GitHub me ek alag folder `docs/owner-app/`. "Save to GitHub" se GitHub par pahunchta hai. Alag branch nahi; alag folder.
- Andar:
  - Kaise kaam hoga + Golden rules (har phase ke hisse ke baad dobara).
  - Poori report list, har report ke 10 point.
  - Global list check ki table.
  - Pipeline ka har pata, har filter, aur test company se asli namoone ke jawab.
  - App ke niyam: koi hisaab nahi; phone par koi data bacha kar nahi rakhna; labels English; number Indian dhang me; Darshan parda; PIN; Unlink; Lock ke waqt kya dikhana.
  - Version aur badlaav ki list.
- Guide me koi PIN, code, phone number ya asli company ka data nahi likha jaata.

### 9. "धर्म" app ka pehla parda aur PIN (owner ka faisla)

- App ka naam: **धर्म**.
- App khulte hi poori screen par sirf **श्री राम दरबार**. Na koi logo, na button, na "login", na company ka naam.
- Daayein-baayein swipe se 20 sundar photos:
  1. श्री राम दरबार (hamesha pehla) 2. हनुमान जी 3. शिव जी 4. शिव–पार्वती 5. शिव परिवार 6. माँ दुर्गा 7. श्री कृष्ण 8. राधा–कृष्ण 9. माँ काली 10. ब्रह्मा जी 11. विष्णु जी 12. ब्रह्मा–विष्णु–महेश 13. गणेश जी 14. माँ लक्ष्मी 15. माँ सरस्वती 16. लक्ष्मी–नारायण 17. सीता–राम 18. बाल गोपाल 19. कार्तिकेय जी 20. सूर्य देव
- Photos app ke andar hi rehti hain (bina internet ke bhi dikhti hain). Owner koi bhi photo apni photo se badalwa sakta hai.
- **PIN:** photo par 2 second dabaye rakhne se phone ka number keypad khulta hai. Koi box nahi, koi dot nahi, kuch type hota hua nahi dikhta. Sahi 4-digit PIN ka chautha ank padte hi Home khulta hai. Company code nahi maanga jaata.
- Galat PIN par kuch nahi hota — na sandesh, na kampan. Bas Darshan chalta rehta hai.
- App band karke dobara kholne par, ya 2 minute se zyada peeche (background) rehne par, phir Darshan aur phir PIN.
- Lagataar 5 galat PIN: 15 minute tak PIN chupchaap nahi liya jaata; har baar yeh samay dugna. Ek din me 20 galat: phone apne-aap Unlink.
- Phone ke "recent apps" me bhi sirf Darshan ki photo dikhti hai, report nahi.

### 10. Phone jodna, Unlink, dobara jodna

- **Approve (website):** Settings → "Android app". Sirf Owner. Owner company ke kisi maujooda user ka phone number chunta hai aur Approve karta hai. Website ek baar ka 8-digit **Link code** dikhata hai: 10 minute chalta hai, ek hi baar kaam aata hai.
- **Jodna (app):** Darshan par keypad khol kar 8-digit Link code type hota hai (kuch dikhta nahi). App jud jaata hai. Uske baad har baar sirf PIN.
- **Kaun sa PIN:** us approve kiye user ka website wala 4-digit PIN. Website par PIN badle to app me bhi turant wahi.
- **Kya dikhega:** us user ko website par jo haq hain, app me wahi reports. Owner ka number approve ho to owner jaisa.
- **Partner:** owner partner ka apna number approve kare (partner apne PIN aur apne haq se dekhta hai), ya apna hi number partner ke phone ke liye dobara approve kare (tab partner ko owner ka PIN pata hona chahiye). Ek approve = ek phone. Ek company me zyada se zyada 5 jude phone.
- **Jude phone ki list (website):** kis user ka, kab juda, aakhri baar kab khula; har ek ke saamne "Unlink", aur "Unlink all".
- **Unlink:** app ki Settings se ya website se. Turant: app Darshan par laut aata hai, phone par rakha sab kuch mit jaata hai, PIN se kuch nahi khulta.
- **Dobara jodna:** website par naya Approve aur naya Link code. Purana code ya purana jodna kaam nahi aata.
- User website par band (disable) ho jaaye to uska app usi pal band.

### 11. Emergency Lock aur kholna (owner ka faisla)

- **Lock:** website ke sign-in parde par PIN wale box me **6-digit Lock code**. Company code aur phone number bharna optional hai; na bhare hon to system khud dhoondhta hai ki yeh code kis company ka hai.
- **Lock lagte hi:**
  - Us company ke har user ki screen **safed** — owner, partner, staff, Super Admin, CA ka link. Na logo, na sandesh, na error.
  - Jo pehle se andar hain: agle click par ya 1 minute ke andar safed.
  - Us company ke code se koi bhi sign-in kare (sahi ya galat PIN): safed.
  - Android app: sirf Darshan; PIN se kuch nahi khulta; phone par rakha sab mit jaata hai. Jude phone jude rehte hain.
  - Company ki mail, summary aur alert band. Raat ka backup chalta rehta hai.
  - Kuch delete nahi hota, kuch badalta nahi. Lock ke dauraan koi entry nahi ban sakti.
  - Doosri companies par koi asar nahi.
- **Kholna:** usi sign-in parde par PIN wale box me **10-digit Open code**. Company code aur phone optional. Company khul jaati hai; aam sign-in parda aata hai; sab log apne PIN se dobara sign-in karte hain.
- Kholne ka koi doosra raasta app ke andar nahi: na Super Admin ka button, na "forgot code".
- Galat code par wahi hota hai jo aaj galat PIN par hota hai; kahin nahi dikhta ki lock naam ki koi cheez hai.
- Jab tak dono code set na hon, yeh suvidha band rehti hai aur sign-in bilkul aaj jaisa chalta hai.

### 12. Code ki suraksha (owner ka sawaal: "How can we protect this code?")

**Faisla: code Settings se set hota hai, secret key se nahi, aur chat me kabhi nahi diya jaata.**

Kyun secret key nahi: secret key saaf (padhne layak) roop me rakhi jaati hai, poore platform ki ek hi hoti hai (har company ki alag nahi), aur badalne ke liye dobara deploy karna padta hai.

Settings wala tareeka aise surakshit hai:
1. Code jaisa type hua waisa kahin save nahi hota. Sirf uski ek ulti-na-ho-sakne-wali chhaap rakhi jaati hai, jisme server ka ek gupt hissa mila hota hai jo database me nahi rehta.
2. Isliye jo sirf database padh le, backup khol le, ya Settings ko scrape kare, use code nahi milta.
3. Settings kabhi code wapas nahi dikhati: na "show" button, na history me, na Checking me, na log me.
4. Set / badalna: sirf Owner, Settings → "Security", apna PIN dobara type karke. Dono code saath me set hote hain (bina Open code ke Lock code nahi banta). Badalne ke liye purana Open code bhi chahiye.
5. Dono code poore platform me alag hone chahiye (kyunki code akela bhi chalta hai). Code pehle se kisi ke paas ho to Settings bas kehti hai "Choose a different code"; din me 3 se zyada koshish nahi.
6. Andaza rokne ke liye: 5 galat koshish ke baad us phone / computer se 15 minute tak koi code nahi liya jaata; har baar samay dugna.
7. Owner apne asli code khud Live par, apni asli company banne ke baad, type karta hai. Abhi sirf mechanism banta hai aur test company me test code se jaancha jaata hai.

Sachchi seemaayein:
- Lock sirf taala hai. 10-digit code sach me kho jaaye to data database me surakshit rehta hai, par use kholna app ke bahar ka haath ka kaam hai.
- Jiske paas database **aur** server ka gupt hissa dono hon, woh 6-digit ke 10 lakh jod aazma kar code nikaal sakta hai. Aisa vyakti pehle hi poore server ka maalik hai.
- 6-digit code andaze se lag jaaye (10 lakh me 1) to nuksaan sirf itna ki company lock ho jaati hai; data nahi jaata. Kholne ke liye 10-digit chahiye.
- Jo screen pehle se khuli hai us par dikhta data agle click ya 1 minute tak dikh sakta hai. Jo PDF / Excel pehle download ho chuki ya jo screenshot liya ja chuka, use lock wapas nahi la sakta.
- Phone number SMS se nahi jaancha jaata; suraksha Owner ke Approve, ek baar ke Link code aur PIN se hai.

## User flow

1. **Sab ban jaane par (owner):** ek hi aakhri report padhta hai, phir GitHub ke `docs/owner-app/` me guide: poori report list, har report ke 10 point, Global list check aur har report ka milaan.
2. **Phone jodna:** owner website par Settings → "Android app" → apna number → Approve → 8-digit Link code dikhta hai.
3. Owner phone par "धर्म" kholta hai: श्री राम दरबार. Photo dabaye rakhta hai, keypad aata hai, Link code type karta hai. App jud gaya; parde par kuch nahi badla.
4. **Roz:** app kholta hai → Darshan → photo dabaye rakh kar 4-digit PIN → Home.
5. Home par Current Status. Upar site chunta hai: us site ka total. "Total Party Dues" par tap → types → Lender → Lata: principal alag, interest alag.
6. Universal Report: book chunta hai (jaise Finance book), filters lagata hai (sites, party type, tareekh, comparison), chapters padhta hai, PDF WhatsApp par bhejta hai.
7. **Partner:** owner partner ka number approve karta hai; partner apne PIN se wahi reports dekhta hai jo use website par dikhti hain.
8. **Unlink:** app ki Settings → Unlink (ya website se). App Darshan par; PIN se kuch nahi khulta. Dobara chalane ke liye website par naya Approve.
9. **Emergency:** owner kisi bhi phone / computer ke browser me sign-in parda kholta hai, PIN wale box me 6-digit Lock code. Sab ki screen safed; app me sirf Darshan.
10. **Kholna:** usi parde par 10-digit Open code. Company khul jaati hai; sab apne PIN se dobara andar.

## UI/UX feel

**Website**
- Phase 1 aur 2: kuch nahi badalta — na screen, na rang, na button.
- Phase 3: Settings me do naye hisse, aaj ke rang-dhang me: "Android app" (Approve, Link code, Linked phones, Unlink, Unlink all) aur "Security" (Lock code, Open code). Sign-in parda bilkul aaj jaisa dikhta hai; PIN wala box bas lamba code bhi le leta hai.
- Lock ke waqt: khaali safed page. Aur kuch nahi.
- Naye labels English me.

**App "धर्म" (guide me likha jaata hai; App Agent banata hai)**
- Pehla parda: poori screen ki shaant, sundar, ek hi dhang ki 20 photos; halka swipe. Kuch aur nahi.
- Home: company ka naam, aaj ki tareekh, Current Status ke card, neeche report groups ki saaf list. Upar site chunne ki jagah.
- Report: upar ek line me lage hue filters aur tareekh; number Indian dhang me (₹1,63,415.00); number par tap se neeche ka level.
- Filters neeche se khulne wale panel me; har global list me search aur "Show more".
- Website jaisa rang-dhang aur wahi English labels, taaki dono ek hi cheez lagen.
- Halka: har screen sirf wahi maangti hai jo use dikhana hai. Phone par kuch bacha kar nahi rakha jaata.
- Report na khule to ek saaf line aur "Try again"; khaali ya galat number nahi.

## Implementation phases

Owner ka hukm: teeno phase ek ke baad ek, bina ruke. Phase 1 sabse pehle banta hai; uski testing pass hote hi Phase 2, phir Phase 3. Report ek hi baar, sab ke ant me.

### Phase 1 — sabse pehle banta hai: Guide + poori report list + pipeline ki neev + pehla report group

| Pocket | Kaam | Pass hone ka matlab |
|---|---|---|
| G0 | "Kaise kaam hoga" + Golden rules guide me | Guide ka pehla hissa likha hai; har phase ke hisse ke baad rules dobara. |
| G1 | Poori report list: website ki har report, 10 point me; Global list check; Findings | Section 5 ka har group list me hai. Kuch badla nahi; sirf padha aur likha gaya. |
| P1 | Report list ka pata (pipeline) | App ko har report ka naam, group, filters aur levels milte hain. Haq website jaise. |
| P2 | Global lists | Section 6 ki har list poori aati hai, search ke saath; ginti website ki ginti ke barabar. |
| P3 | Current Status | Company card, har site ka card, saari sites ek saath: website ke number se paisa-paisa barabar, site filter aur tareekh ke saath. |
| P4 | Total Party Dues | Card = types ka jod = Individuals ka jod = Dues & Advance Book; lender ka principal / interest alag; website ke barabar. |
| P5 | Report check + milaan ka saboot | P3 aur P4 ka check "OK"; jaan-boojh kar todi gayi maang par saaf error. Test companies me pehle-baad: website ka koi number nahi hila. |
| G2 | App Agent guide v1 | Pipeline ke pate, asli namoone, app ke niyam, Darshan / PIN / Unlink / Lock ka likha hua design ("Phase 3 me banega" ke nishaan ke saath). |

Phase 1 me pipeline website ke aaj ke sign-in se jaancha jaata hai. Sign-in, Settings aur kisi purani screen ko haath nahi lagta.
Ant me: alag se testing aur Golden rules. Pass hote hi Phase 2 shuru; "Go" ka intezaar nahi.

### Phase 2 — baaki saari reports pipeline me (Phase 1 pass hote hi, bina ruke)

Isi kram me, har ek apni pocket, har ek ka milaan:
R1 Company Insights → R2 Universal Report (paanchon books, saare filters, saved views, PDF / Excel) → R3 Books → R4 Individual ledgers (har type) → R5 P2 → R6 PC → R7 Government money → R8 Employee tracking → R9 Global history → R10 Checking dashboard (sirf dekhna) → R11 Guide v2 aur poori milaan-table.

Ant me: alag se testing aur Golden rules. Pass hote hi Phase 3 shuru; "Go" ka intezaar nahi.

### Phase 3 — phone jodna / hatana, Emergency Lock, guide ka aakhri roop (Phase 2 pass hote hi, bina ruke)

S1 Website "Android app": Approve, Link code, Linked phones → S2 App ka judna aur PIN ki jaanch, galat-PIN ke niyam → S3 Unlink (app aur website), dobara jodna → S4 "Security": Lock code aur Open code set karna → S5 Lock: sab safed, app Darshan, mail band → S6 Open: 10-digit se khulna, sab ka dobara sign-in → S7 Guide v3 GitHub ke liye taiyaar + App Agent ko dene ki checklist.

Har pocket ke baad purana sign-in poora dobara jaancha jaata hai (har role, har test company).
Ant me: alag se testing aur Golden rules.

### Aakhri jaanch aur ek hi report (teeno phase ke baad)

- Sab kuch ek baar phir, shuru se: har report ka milaan, har global list, har role ka sign-in, phone jodna / Unlink, Lock / Open — sirf test companies me.
- Test companies ke purane number pehle-baad: paisa-paisa wahi.
- Phir owner ko ek hi report, Hinglish me: kya bana, kya jaancha gaya, "Findings", "Nahi bani" list (wajah ke saath), khud liye gaye faisle, aur Live ke liye owner ko kya karna hai (deploy, "Save to GitHub", apne asli code daalna).
- Uske baad App Agent "धर्म" banana shuru karta hai.

## Assumptions

**Kram aur kaam ka dhang**
1. Pehla report group = Current Status + Total Party Dues (roz ka sabse zaroori; site ka total aur poora drill-down dono dikhte hain).
2. Sign-in ko chhune wala saara kaam Phase 3 me, taaki reports ke do phase me bani hui cheezon ko koi khatra na ho.
3. App Agent Phase 3 ke baad shuru hota hai, poore guide ke saath. Phase 1 aur 2 me pipeline website ke sign-in se jaancha jaata hai.
4. Owner ke hukm se na pockets ke beech "Go" maanga jaata hai, na phases ke beech. Report ek hi baar, sab ke ant me.
5. Android app is project me nahi banta; yahan sirf website ki taraf ka kaam aur guide.

**Pipeline**
6. Pipeline sirf padhne ke liye. App se koi entry, Pass / Flag, approve ya badlaav nahi.
7. Har report me wahi filters jo website par hain. Kami "Findings" me likhi jaati hai, chupchaap jodi nahi jaati.
8. Koi cache nahi; number hamesha taaza. Badi Universal book website ki tarah pehle banti hai, phir chapter-chapter padhi jaati hai.
9. Lists 50-50, tables 100-100 — website ke aaj ke niyam.
10. Website par bane saved views app me khulte hain; app se naya view save nahi hota.
11. PDF aur Excel sirf wahan jahan website par aaj hain; app unhe phone ke share box se bhejta hai.
12. Poora Report check phase ke ant me chalta hai; raat ka koi naya apne-aap chalne wala kaam nahi banta.
13. Website par pipeline ke liye koi nayi screen nahi.
14. Owner ka "Global, Asia" = global lists: supplier, har type ke Individual, item, site aadi ki poori list ka filter me aana.

**Guide**
15. Guide isi project ke GitHub me `docs/owner-app/` folder me; alag branch nahi. GitHub par "Save to GitHub" se jaata hai.
16. Guide English labels aur saral Hinglish samjhaav me; koi PIN, code, phone ya asli data nahi.

**App "धर्म"**
17. Owner ke do jawab mila kar padhe gaye: company code + judna sirf pehli baar; uske baad **har baar** app khulne par Darshan aur 4-digit PIN.
18. Keypad photo ko 2 second dabaye rakhne se khulta hai; type hota hua kuch nahi dikhta.
19. 2 minute se zyada peeche rehne par phir Darshan.
20. 5 galat PIN → 15 minute ki chupchaap rok (har baar dugni); din me 20 galat → phone Unlink.
21. 20 photos ki list section 9 jaisi; "शिव जी पर शिव" ko शिव–पार्वती maana gaya; list ke baaki naam jode gaye. Photos App Agent banata / lagata hai, ek hi sundar dhang me; owner koi bhi badalwa sakta hai.
22. App ka icon bhi dharmik (jaise ॐ ya diya); company ka naam ya logo bahar kahin nahi.
23. Screenshot liya ja sakta hai (owner ko report bhejni ho); "recent apps" me sirf Darshan.
24. Phone par koi report bacha kar nahi rakhi jaati; bina internet ke sirf Darshan chalta hai.

**Phone jodna**
25. Koi naya login system nahi. App usi company ke maujooda users aur unke PIN par chalta hai.
26. Approve sirf Owner karta hai. Phone number SMS / OTP se nahi jaancha jaata (koi naya kharcha ya nayi seva nahi).
27. Link code 8-digit, 10 minute, ek baar. Ek approve = ek phone. Ek company me 5 phone tak.
28. Partner ke phone par wahi reports jo us approve kiye user ko website par dikhti hain.
29. Lock lagne par jude phone jude rehte hain; Unlink alag cheez hai.

**Emergency Lock**
30. Lock aur Open sirf website ke sign-in parde se (kisi bhi phone ke browser me chalta hai). App ke Darshan parde se nahi.
31. Lock code 6-digit, Open code 10-digit; company code aur phone optional; isliye dono code poore platform me alag.
32. Safed sab ke liye: owner, partner, staff, Super Admin, CA link. App me safed ki jagah sirf Darshan.
33. Khuli screen agle click ya 1 minute me safed (har minute ek bahut halka check).
34. Lock me mail / summary / alert band; raat ka backup chalta rehta hai; kuch delete nahi.
35. Kholne ka app ke andar koi doosra raasta nahi (owner ne kaha: bhoolne ki chinta nahi).
36. Code Settings se set hote hain, secret key se nahi; kabhi chat me nahi; kabhi wapas dikhaye nahi jaate. Dono saath me set hote hain; badalne ke liye PIN aur purana Open code.
37. Asli code owner khud Live par dalta hai, asli company banne ke baad. Tab tak suvidha band; test sirf test company me.
38. Lock / Open kab hua (tareekh, samay) sirf Owner ko "Security" me dikhta hai; Record history ya Checking me nahi.

**Sab par**
39. Kaam Preview me, jaanch test company me. Live par owner ke deploy karne par; Live par sign-in karke kuch nahi jaancha jaata.
40. Pichhle plan ki bachi list (BG / FD minimum %, bill TDS cancel, Deep API Audit aadi) is plan me nahi.
41. "Ek sawaal, ek baar" ka matlab: poore kaam me zyada se zyada ek baar sawaal, jisme kai sawaal ho sakte hain; koshish yahi ki woh bhi na bheja jaaye.
42. Jo pocket chhodi jaati hai, us par tiki pockets bhi chhodi jaati hain aur list me likhi jaati hain; baaki kaam chalta rehta hai.
43. Bina ruke banne ke baad bhi sab kuch sirf Preview me rehta hai. Live par tabhi jab owner aakhri report dekh kar deploy kare; Emergency Lock tab tak band rehta hai jab tak owner khud dono code na daale.
