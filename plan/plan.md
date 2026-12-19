# SitePe Liquid Glass — naya roop

SitePe ko Apple jaisa "liquid glass" roop: aar-paar dikhte frosted panel, chamakdar paani ki boond jaisa selection, aur halki aurora roshni. Night aur Day, dono roop.
Sirf dikhawat badlegi. Har figure, niyam, haq, report aur phone app bilkul waise hi rahenge.

## Kiske liye
- **Dharm (Owner):** roz sabse zyada khulne wali screens dekhte hain.
- **Office aur site staff:** har page par sidebar, upar ki patti aur popup istemaal karte hain.
- **Pehli baar SitePe dekhne wale log** (demo, competition): pehli screen se hi "wow" lagna chahiye.

## Mukhya features aur anubhav
**Glass sirf yahan lagega:**
- Login page
- Sidebar
- Upar ki patti (top bar)
- Popup: dialog, menu, dropdown, date picker, side sheet, toast, tooltip
- Cards: neeche ki screens ke summary aur KPI tiles
- Home
- Company Status
- Company Insights
- Saari Books: Dues & Advance, Cash Day, Bank, Audit, Universal Book

**Jo har jagah thos aur saaf rahega:**
- Tables, entry forms, lamba text aur print / download hone wali files.
- Numbers hamesha shaant, lagbhag thos parat par rahenge, taaki ₹ ke figure tez aur saaf dikhein.
- Baaki ~130 data pages andar se aaj jaise hi rahenge. Unhe sirf naya sidebar, top bar aur popup milega.

**Khaas pehchaan:**
- **Paani ki boond (droplet lens):** chuna hua item (sidebar item, tabs, period chips) ek chamakdar gol ya pill boond se chihnit hoga. Agle chunav par boond halki spring ke saath phisal kar pahunchegi. Neeche ka label thoda bada dikhega, aur kinare par halki rainbow chamak hogi.
- **Aurora background:**
  - Night: gehra neela, dheemi teal, neeli aur baingani roshni.
  - Day: moti jaisa safed, halki aasmani aur lilac roshni.
- **Teen gehraai ka glass:** patti (halka), card (mota, upar chamak, halki rainbow kinara), popup (sabse zyada blur, peeche ka sab dhundhla).
- **Gel pills:** laal "Important", hara "OK / Paid", peela "Pending", neela "Info". Matlab wahi jo aaj hain.
- **Bubble icons:** Home ke shortcut gol glass bubble me.
- **Rangeen glass (Company Status aur Insights me khaas):** ek-rang ka roop nahi. Har tarah ki raqam ka apna rang hai, aur woh har screen par ek jaisa rehta hai:
  - Kamai / Revenue: teal-cyan
  - Kharcha: coral-gulabi
  - Profit: emerald hara; Loss: ruby laal
  - Dues / baaki: amber-sunehra
  - Bank / Cash: aasmani neela
  - Salary / staff: baingani (violet)
  - Tax / Govt (TDS, GST): indigo
  - Stock / maal: lime-hara
  - FD / BG / Loan: rose-gold
- **Rang kaise lagega:**
  - Har card us rang ka halka rangeen glass hoga, jaise rangeen kaanch.
  - Card ke peeche us rang ki dheemi aurora chamak hogi.
  - Card ke upar ek patli rangeen roshni ki lakeer hogi.
  - Icon bubble usi rang ki hogi.
  - Selection wali boond bhi us section ke rang me chamkegi.
- **Rangeen site cards:** Company Status me har site card ka apna halka rang hoga, taaki kai sites ek nazar me alag pehchaani jaayein. Grand Total card me saare rang ek saath (multi-colour aurora) honge.
- **Rangeen Insights sections:** har section (Kamai, Kharcha, Profit, Dues, Finance, Tax, Stock, Salary) ka apna rang hoga, tabs se lekar cards aur popup ke kinare tak. Charts me bhi wahi rang.
- **Padhne ki gaaranti:** rang sirf glass, kinare, roshni aur icon par hoga. Numbers hamesha saaf, tez contrast me. Matlab sirf rang par nahi tikega: label aur nishaan (↑ ↓, +/−) saath rahenge. Day roop me rang thode gehre honge, taaki safed par bhi saaf dikhein.
- **Chamakdar buttons aur saaf glass fields:** field par click karne par boond jaisi chamak; galti hamesha saaf laal dikhegi.

**Roop ka chunav:**
- Settings me Night aur Day ke card, live preview ke saath.
- Chunav turant lagta hai aur us device par yaad rehta hai.
- Shuru me Night.
- Purana roop nahi rahega.

**Suraksha ke vaade:**
- Hisaab, kharcha niyam, dues, salary, profit, haq, report ki saamagri, data aur phone API me koi badlav nahi.
- Report ki setup files, jo phone ko bhi chalati hain, unhe chhua nahi jaayega.
- Home, Company Status, Insights aur Books ka har figure badlav se pehle aur baad me same rahega.

**Halka aur tez:**
- Blur sirf kuch bade parton par, tables aur lists ke andar kabhi nahi.
- Motion me sirf halki, smooth chaal.
- Jahan device ya browser blur nahi chala sakta, wahan saaf rangin roop.
- "Reduce motion" chalu ho to phisalna aur behna band.

## User flow
1. SitePe kholein: login page par aurora ka nazara aur glass sign-in card. Company code, phone aur PIN bilkul aaj jaise chalte hain. Neeche Privacy aur Delete account links rahenge.
2. Sign in karke Home par:
   - tareekh ke saath namaste,
   - bubble shortcuts ki ek line,
   - glass KPI cards jo dheere se upar uthte hain.
3. Sidebar me item chunein: boond wahan phisal kar jaati hai aur page khul jaata hai. Data pages naye frame me andar se aaj jaise dikhte hain.
4. Company Status:
   - glass site cards, boond wale tabs (Bill, Expense, Status…),
   - tab dabane par glass popup me thos entries table,
   - sirf-jaankari wali lines par saaf "total me nahi" pill.
5. Company Insights:
   - boond wale section tabs aur glass KPI cards,
   - detail aur drill-down glass popup me.
6. Books: filters aur period chips ke saath glass header, glass summary tiles, aur book ki table thos sheet par. Excel aur PDF files waise hi.
7. Settings → Look: Night ya Day chunein aur turant badla hua dekhein.

## UI/UX ka ehsaas
- **Shaant, premium, Apple jaisa.** Khuli jagah, halki gehraai, kuch bhi chubhne wala nahi.
- **Chamakdar aur smooth:**
  - har glass panel ke upar ke kinare par roshni padti hai,
  - chunav aise lagta hai jaise paani ki boond apni jagah phisal kar baith gayi,
  - dabane par halki si sikudan,
  - pointer le jaane par halki chamak.
- **Saafi sabse pehle:**
  - har number par tez contrast,
  - profit aur loss saaf hare aur laal gel rang me,
  - Hindi aur Hinglish labels waise hi.
- **Bahurangi, par saleeke se:** Company Status aur Insights rangeen kaanch ki tarah chamakte hain. Har section ka apna rang, har site ka apna halka rang. Rang kabhi shor nahi machate, aur har jagah ek hi matlab rakhte hain.
- **Har jagah ek hi parivaar:** kono ki golai ka ek scale, ek shadow style, ek icon parivaar, ek sundar typeface. Numbers ke ank barabar chaudai ke, taaki columns seedhe rahein.
- **Phone par:**
  - sidebar glass drawer ban jaata hai,
  - Home do column ke bubble aur card grid me, reference jaisa,
  - buttons keyboard ke upar pahunch me rahte hain.

## Implementation phases
Approval ke baad paanchon phase ek ke baad ek chalenge. Har phase me 25 chhoti pockets hain, jo ek doosre ko nahi chhooti. Har phase ke ant me jaanch ka darwaza (gate) hai, uske baad hi agla phase.

### Phase 1 — Glass ki bhasha, roop ka chunav, Login (sabse pehle)
1. Dono roop ke liye ek design sheet: rang, aurora, typeface, jagah, golai, shadow. Saath me raqam ke har prakar ka rang (Kamai, Kharcha, Profit/Loss, Dues, Bank/Cash, Salary, Tax, Stock, FD/BG/Loan), Night aur Day dono ke liye.
2. Night aurora background.
3. Day frosted background.
4. Glass gehraai 1 (patti aur sidebar).
5. Glass gehraai 2 (card: upar chamak, andar ki roshni, halki rainbow kinara). Har card kisi bhi rang me rangeen kaanch ban sake: tint, peeche ki chamak aur upar ki rangeen lakeer.
6. Glass gehraai 3 (popup: sabse zyada blur, peeche ka sab dhundhla).
7. Paani ki boond ka aakaar (chamak, highlight, rainbow kinara).
8. Boond ka phisalna (halki spring, thoda bada label, phir thehrna).
9. Gel pills (Important, OK, Pending, Info).
10. Bubble icon.
11. Chamakdar buttons: mukhya, saaf glass, khatra (laal).
12. Glass input fields, boond jaisi focus chamak aur saaf galti wala haal.
13. Glass par text aur numbers padhne ke niyam.
14. Bina-blur wala saaf roop (fallback).
15. "Reduce motion" ka vyavahaar.
16. Halkepan ke niyam: blur kahan lag sakta hai aur kahan nahi.
17. Settings → Look: Night / Day card, live preview ke saath.
18. Roop turant badle, kholte waqt galat roop ki jhalak na aaye.
19. Login: aurora ka nazara.
20. Login: glass card, boond jaisi focus, chamakdar Sign-in.
21. Login: galti ke sandesh, PIN ke kadam, join aur demo links, loading — kaam wahi, roop naya.
22. Login: Privacy aur Delete account links rahein aur saaf padhe jaayein.
23. Chhote phone par Login (keyboard button ko kabhi na chhupaye).
24. Day roop me Login.
25. Gate: building blocks aur Login, desktop aur phone dono par, dono roop me; aur kuch nahi badla.

### Phase 2 — Sidebar, top bar, popup (har jagah)
1. Sidebar ka glass panel.
2. Sidebar ke group aur items naye roop me (wahi icons, wahi kram, wahi haq).
3. Chune hue item par boond, items ke beech phisalti hai.
4. Pointer ke neeche halki roshni.
5. Chhota (collapsed) sidebar bubble icons me, naam pointer le jaane par.
6. Phone: dhundhle peeche ke saath glass drawer.
7. Top bar glass, jab content uske neeche scroll ho tab bhi saaf padha jaaye.
8. Top bar ke items: company, site picker, search, alerts, profile.
9. Alert ki ginti laal gel pill me.
10. Profile menu glass popup me.
11. Dialog: glass frame, andar form ke field thos.
12. Dropdown aur select list: glass, chune option par boond.
13. Date picker: glass, tareekhein saaf.
14. Side sheet aur drawer: glass.
15. Toast: chhote glass pill (hara safal, laal galti).
16. Tooltip: chhote glass bubble.
17. Search / command popup (jahan hai): glass.
18. Lock aur status banner: chetavni ke rang wahi, kinare glass ke.
19. Loading: halke chamakte glass placeholder.
20. Data pages andar se bilkul aaj jaise roshan.
21. Night: gehra glass dhaancha. Day: halka glass dhaancha.
22. Har item par keyboard focus ring (boond jaisi chamak).
23. Lambe pages par glass dhaanche ke neeche smooth scroll.
24. Chhoti screen ka top bar aur drawer.
25. Gate: har page naye frame me khule; layout na toote, menu na chhupe.

### Phase 3 — Home
1. Home ka background (aurora / frosted).
2. Vyakti ke naam aur tareekh ke saath namaste.
3. Home ke maujooda kaamon ke bubble shortcuts.
4. KPI cards glass me, bada number shaant parat par.
5. Card par pointer se roshni ki lehar, dabane par sikudan.
6. Cards ka kram, figures aur links bilkul aaj jaise.
7. Home ke maujooda view aur period chunav ke liye boond wala switch.
8. Home ki lists glass frame me, rows thos.
9. Home ke charts glass frame me, dono roop ke rang, values wahi.
10. Home ki chetavniyan gel pills me.
11. Khaali haal par dostana glass sandesh.
12. Cards jaise aakaar ke loading placeholder.
13. Halki, ek-ek karke entry (har visit par ek baar).
14. Phone: do column ka bubble aur card grid.
15. Tablet layout.
16. Chaudi screen par khuli, asymmetric jagah.
17. Har role jo dekhta hai, wahi dekhe.
18. Pinned / quick links naye roop me (jahan Home par hain).
19. Day roop ki jaanch.
20. Night roop ki jaanch.
21. Har number par contrast ki jaanch.
22. Shaant motion ki jaanch.
23. Home aaj jitni hi tez khule.
24. Home ka har figure pehle aur baad me same.
25. Gate.

### Phase 4 — Company Status aur Company Insights
1. Company Status ka background: bahurangi aurora (teal, coral, emerald, amber ki dheemi roshni).
2. Glass header patti: title, period, site filter; period chips par boond.
3. Grand Total card: sabse chamakdar glass, saare rangon wali aurora.
4. Site cards glass me, har site ka apna halka rang (Night aur Day dono me pehchaan); tabs ki line boond wale segmented control me.
5. Status figure saaf hare / laal gel rang me; card ke tabs ke numbers apne rang ki chhoti bindi ke saath (Bill = teal, Kharcha = coral, Dues = amber…).
6. Lock wale tabs (PC) par lock rahe, halka dhundhla.
7. Tab dabane par glass popup me thos entries table.
8. Sirf-jaankari lines (Supplier payment, Supplier advance) par "total me nahi" pill.
9. Phone par Company Status.
10. Company Status: dono roop aur contrast.
11. Insights ka background aur glass header; chune hue section ke rang ki aurora peeche dheere se badalti hai.
12. Insights ke section boond wale tabs me; har tab apne rang ka, aur boond usi rang me chamakti hai.
13. Insight KPI cards apne section ke rangeen kaanch me (Kamai teal, Kharcha coral, Profit emerald, Dues amber, Finance rose-gold, Tax indigo, Stock lime, Salary violet); formula aur detail glass popup me.
14. Insights drill-down: popup ka kinara section ke rang ka, andar thos tables.
15. Insight charts aur bars usi rang-bhasha me, dono roop ke liye.
16. Lamba insight text thos, padhne layak parat par.
17. Phone par Insights.
18. Insights: dono roop.
19. Export / Print buttons chamakdar; print aur PDF saada hi.
20. Loading aur galti ke haal.
21. Ek-ek karke entry aur shaant motion.
22. Kai sites ke saath bhi tez.
23. Dono screens ka har figure pehle aur baad me same (teen companies, sirf padh kar).
24. Site-limited log aaj jitna hi dekhein.
25. Gate.

### Phase 5 — Saari Books aur aakhri chamak
1. Books ka ek header pattern: glass title patti, filters, boond wale period chips.
2. Book ke summary tiles glass me.
3. Book tables thos sheet par, upar chipka header saaf.
4. Dues & Advance Book.
5. Cash Day Book.
6. Bank Book.
7. Audit Book.
8. Universal Book (chapters aur outline).
9. Book se khula ledger: glass frame, thos rows.
10. Book ke Excel / PDF buttons chamakdar; files khud waisi hi.
11. Book ke popup (entry detail, checking) glass me.
12. Phone par Books.
13. Books: dono roop.
14. Hazaron rows wali Books bhi smooth (rows me blur nahi).
15. Har Book figure pehle aur baad me same.
16. Ekroopta: saare glass hisson me golai, jagah aur shadow ek parivaar.
17. Icons: ek parivaar, ek motaai.
18. Typeface: headings, aur numbers ke barabar chaudai wale ank.
19. Chhoti harkatein: pointer, dabana, focus.
20. Accessibility: contrast, keyboard, screen-reader labels.
21. Purane / dheeme device aur bina-blur roop ki jaanch.
22. Print: chhape page saade aur saaf.
23. Phone app ki jaanch: app ko website ke jawab bilkul same.
24. Har glass hisse ki alag tester se poori jaanch, saath me reports ki regression.
25. Saral shabdon me release notes.

## Assumptions (bina pooche liye gaye faisle)
- **Default aur chunav:** Night aur Day dono honge. Shuru me Night. Har vyakti Settings me chune; chunav usi device par yaad rehta hai, isliye business data ke saath kuch save nahi hota.
- **Purana roop:** nahi rahega, aur wapas jaane ka koi switch nahi (jaisa chuna gaya).
- **Glass kahan:** sirf upar ki suchi wale hisse. Tables, entry forms aur baaki data pages ka andar ka hissa waisa hi. Un pages ko bhi naya sidebar, top bar aur popup milega.
- **"Cards" ka matlab:** Home, Company Status, Company Insights aur Books ke summary aur KPI cards, aur poore platform ke popup. Aam data pages ke andar ke cards nahi badlenge.
- **Rang:** Company Status aur Insights bahurangi honge (har raqam-prakar aur har site ka apna rang). Home aur Books me wahi rang-bhasha halke roop me, taaki poora platform ek jaisa lage. Sidebar aur top bar shaant rahenge, taaki rangeen cards ubhar kar dikhein.
- **Glass effect:** Apple ke liquid glass ka halka, tez roop (frost, chamak, boond, halki rainbow kinara), bhaari 3D refraction nahi, taaki purane phone aur laptop bhi smooth chalein.
- **Jo nahi badlega:** saare shabd, Hindi text, menu ka kram, haq aur har number. Reference photos aur videos sirf style ke liye hain, app ke andar nahi lagenge.
- **Phone app:** App Agent ka phone app is kaam se nahi badlega. Woh baad me yeh roop apna sakta hai.
- **Kaam ka kram:** paanchon phase bina sawaal ke rukave ke ek ke baad ek chalenge. Har phase ka apna jaanch gate hai.
- **Purana plan:** pichhla plan `/app/plan/plan-5.4.md` me rakha gaya hai.
