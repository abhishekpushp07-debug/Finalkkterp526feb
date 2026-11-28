# (Poora ho chuka plan — 14 pockets. Naya TDS plan aane se pehle /app/plan/plan.md me yahi tha; jyon-ka-tyon yahan rakha hai.)

# SitePe — Budget ki purani tareekh, FD / BG ka haal, Dues & Advance Book, bachi jaanch aur inactive site ki photos

SitePe construction company ka roz ka ERP hai: sites, challan, bill, payment, wallet, kharch, salary, loan, FD / BG, checking aur reports.
Yeh plan owner ki bachi hui list ko chhote pockets me poora karta hai: Budget, FD / BG ka haal, ek nayi Dues & Advance Book, paanch poori jaanch, aur inactive site ki photos (7 din me delete, 120 din ka archive).

## Who it's for

- **Owner / Super Admin:** Budget ko kisi bhi tareekh par dekhta hai, FD / BG ka haal padhta hai, ek click me Dues & Advance Book leta hai, inactive site ki photos Restore ya Delete karta hai.
- **Accounts team:** Budget me purana kharcha bharti hai, Govt Receipt, P2 aur TDS jama ki entries karti hai, party ka baaki dekhti hai.
- **Checker:** P2 ki har entry check karta hai.
- **Site staff:** jo haq mile usi ke hisaab se sirf apni sites ka hisaab dekhta hai.

## Core features and experience

### 1. Hamesha lagu niyam

1. Naya banate hue purana kuch nahi toot'ta. Koi maujooda number, formula ya purani entry nahi badalti, jab tak is plan me saaf na likha ho.
2. Kaam chhote pockets me hota hai. Ek pocket poora test ho, tabhi agla shuru hota hai.
3. Kaam Preview me hota hai. Live par tabhi jata hai jab owner deploy kare.
4. Test entries sirf test companies me, "TEST" naam ke saath.
5. Koi data delete nahi hota (data delete wali baat radd hai). Sirf inactive site ki photos mit'ti hain, aur woh bhi alag switch aur owner ki alag haan ke baad (section 11).
6. Ek number har jagah ek hi dikhta hai.
7. Kisi screen ko kholne ka samay nahi badhta.
8. Har pocket ke ant me chhota seedha note: kya bana, kahan hai, kya jaancha, kya khula hai. Jo saabit nahi hua, woh "ho gaya" nahi likha jata.
9. Is plan me koi naya kharch (paid service) nahi judta.

### 2. Aaj ki haalat (app padh kar likhi gayi)

| Maanga gaya | Aaj | Is plan me |
|---|---|---|
| Budget me date range | **Bana hai.** Budget → "Date range" tab: do tareekhon ke beech budget aur kharcha, Excel / PDF ke saath. | Poori jaanch. |
| Budget me back-date | **Aadha.** Kisi bhi purane mahine ka budget diya ja sakta hai. Purani tareekh ka Special Expense dala ja sakta hai, par sirf un heads par jinka apna feature nahi. Month tab hamesha aaj ke hisaab se "Till Yesterday / Today" dikhata hai; kisi purani tareekh par nahi dekha ja sakta. Salaries, Daily Kharch, PC, P2 Commissions aur site heads par haath ka kharcha nahi dalta. | Dono naye kaam (section 3). |
| FD / BG ka current status | List ke upar chaar button (Ongoing FD, FD to be broken, Ongoing BG, BG to be broken) aur har chalti FD / BG par Ongoing / To be broken ka switch **bane hain**. "Kitne din baaki" ya "tareekh nikal gayi" nahi dikhta. Current Status card par FD / BG nahi hai. | List me poora haal + card par jaankari ka block (section 4). |
| Har individual ka dues status | Company Insights ke "Total Party Dues" card ke andar hai (type → party → site, Excel / PDF). Universal Book me "Dues and advances" chapter hai. Sidebar me apni alag book nahi hai. | Nayi Dues & Advance Book (section 5). |
| Aggregate All me date range | **Bana hai.** "Aggregate All Expense" popup me From–To tareekh aur Excel / PDF. | Poori jaanch (section 6). |
| Govt Receipt save | Form ke niyam pehle theek hue the (cheque rakam ho to bank aur reference zaroori; server ka asli sandesh dikhta hai). Shuru se aakhir tak ki jaanch darj nahi hai. | Poori jaanch (section 7). |
| P2 poori tarah Checking me | P2 deal aur P2 collection Checking me aate hain. Deal cancel, collection ka sudhaar aur commission ka record poori tarah parkhe nahi gaye. | Jaanch + kami theek (section 8). |
| "TDS deposited" | Audit (CA) me khaana hai. Test data me ek bhi asli TDS jama entry nahi thi, isliye kabhi parkha nahi gaya. | Ek TEST entry se jaanch (section 9). |
| Inactive site ka saboot | "Pehle = Baad" saboot bana hai aur usme rok hai (koi report na padhi ja sake to status nahi badalta). Uska pass hua test darj nahi hai. | Teen darj test (section 10). |
| Inactive site ki photos: 7 din + Restore | **Nahi bana.** Screen par likha hai ki photos abhi rakhi hain. Photo storage me asli "delete" abhi bana hi nahi. | Section 11. |
| 120-din archive | **Nahi bana.** | Section 12. |
| Baaki reports par Excel / PDF + date | — | Owner ke kehne par, baad me (Phase 2). |
| "Dildol" site | — | Chhod diya (owner: ignore). |

### 3. Budget

**A. Budget ko kisi purani tareekh par dekhna**

- Month tab par naya khaana **"Kis tareekh par dekhna hai"**. Pehle se aaj ki tareekh.
- Purani tareekh chunne par us tareekh ka mahina khulta hai aur columns ban jate hain: **"Us din se pehle tak"**, **"Us din"**, Special Exp. (us din tak) aur **Budget Left (us din ka)**.
- Ginti entry ki apni tareekh se hoti hai, bharne ke din se nahi. Aaj bhari gayi pichhle hafte ki Daily Kharch us hafte me dikhti hai.
- Yeh view sirf padhne ka hai. Upar patti: "Aap 12 Nov 2026 ka budget dekh rahe hain". Edit ke box band rehte hain.
- "Till Yesterday / Today" me haath se badla gaya number (override) kisi tareekh se bandha nahi hota, isliye purani tareekh ke view me nahi lagta. Wahan apne aap ka number dikhta hai aur ek line batati hai ki is mahine me override laga hua hai.
- Month tab par **Excel / PDF** bhi isi pocket me judta hai, taaki yeh screen dobara na chhuni pade.

**B. Apne aap wale heads par haath se purana kharcha**

- Special Expense tab ki head list me ab sab heads aate hain, do group me: **"Haath wale heads"** (aaj jaise) aur **"Apne aap wale heads"** (Salaries, Daily Kharch, PC, P2 Commissions, har Site head).
- Entry: tareekh (purani chalti hai, aage ki nahi), head, rakam, note. Apne aap wale head par note zaroori hai.
- Bharte waqt chetavni: "Is head ka kharcha app se apne aap aata hai. Yahan sirf woh kharcha likhiye jo app me kahin aur nahi bhara, warna budget me do baar ginega."
- Yeh rakam us head ki **"Special Exp." column** me dikhti hai (Month, Date range aur purani tareekh, teenon view me) aur Budget Left se ghatti hai.
- Yeh kabhi "Till Yesterday / Today" (apne aap ka kharcha) me nahi milti. Current Status, site card aur Company Insights ke Total Expense me nahi judti; Aggregate All Expense me aaj ki tarah "Special Expense (alag se)" block me dikhti hai.
- Badalne par purani value itihaas me rehti hai. Hatane par entry "removed" ho jati hai, mit'ti nahi.

**C. Jo pehle se bana hai, uski poori jaanch**

Date range tab; purane mahine ka budget dena; purani tareekh ka Special Expense; purani tareekh ki asli entry (Daily Kharch, salary payment, PC) sahi mahine aur sahi din me aana; override lagana aur hatana; site tak seemit staff ko sirf uski sites ke heads.

### 4. FD aur BG ka abhi ka haal

**FD list aur BG list me**

- Har FD / BG par naya column **"Abhi ka haal"**:

| Haal | Kab | Rang |
|---|---|---|
| Ongoing · 42 din baaki | chalu hai, tareekh aage hai | hara |
| To be broken · 12 Dec | owner ne todne ka nishaan lagaya hai | amber |
| Tareekh nikal gayi · 9 din | maturity / expiry nikal chuki, par abhi band nahi ki | laal |
| Band: Matured / Broken / Closed · tareekh | band ho chuki | grey |

- FD par: roki hui rakam (BG ke peeche), khuli rakam, judi BG ke number. BG par: judi FD ya "FD nahi: seedhi", aur ab tak ke charges.
- List ke upar ek patti: "Agle 30 din me: 3 FD poori hongi · 2 BG ki miyaad khatm · Tareekh nikal chuki: 1". Patti par tap karne se wahi records chhan kar dikhte hain.
- "Din baaki" ke hisaab se list sort hoti hai.
- Maujooda chaar button aur Ongoing / To be broken switch jaise hain waise rehte hain.

**Current Status card par (company card aur har site card)**

- Naya block **"FD / BG (sirf jaankari)"**:

| Line | Kya |
|---|---|
| Chalu FD | ginti · rakam (roki / khuli) |
| Chalu BG | ginti · rakam |
| To be broken | FD kitni · BG kitni |
| Agle 30 din me poori / khatm | ginti |

- Block par tap → us card ki har FD / BG ki list: number, bank, rakam, shuru, maturity / expiry, din baaki, haal, judi FD / BG; Excel / PDF ke saath.
- Yeh block kisi jod, Status ya profit / loss me nahi judta. Card ka koi maujooda number, kram ya formula nahi badalta.
- Jis site par koi FD / BG nahi, wahan block nahi dikhta. Card ke apne Excel / PDF me bhi yahi block aata hai.

### 5. Dues & Advance Book (naya sidebar section)

Ek click me ek book: kis individual ko kitna dena hai, kis se kitna lena hai, site-wise.

**Upar hamesha likha rehta hai (screen par aur book ke har panne par)**

- **DUES = humein dena hai.**
- **ADVANCE = unse lena hai** (hamara paisa unke paas hai).
- **SETTLED = hisaab barabar.**

**Dhaancha: type → individual → site**

- Har individual type ka apna hissa: Supplier, Subcontractor (Petidar), Labour contractor, Staff, Lender, aur owner ke banaye type.
- Har individual ka apna segment. Pehli line poore hisaab ki (All sites), uske neeche har site ki line, wahi paanch column:

| Bechan · Supplier | Bill bana | Payment hua | Baaki | Status |
|---|---|---|---|---|
| **All sites** | 5,00,000 | 3,80,000 | 1,20,000 | DUES |
| ↳ Puran Devi | 3,00,000 | 2,00,000 | 1,00,000 | DUES |
| ↳ Site B | 2,00,000 | 1,80,000 | 20,000 | DUES |

- Screen par site ki lines individual par tap karne se khulti hain (drill-down). Site ki line par tap karne se us individual ki ledger usi site ke liye khulti hai.
- Har type ke neeche us type ka jod. Sabse upar **Saar**: Kul Dues (humein dena hai), Kul Advance (unse lena hai), kitne individuals par dues, aur type-wise table.
- Book me bill ya payment ki entries ki list nahi hoti; sirf yeh ki hisaab kahan khada hai.

**"Bill bana" aur "Payment hua" me kya ginta hai**

Wahi jo us individual ki ledger aaj ginti hai; is book ke liye koi naya niyam nahi banta. Bill bana: bills, opening baaki, staff ki salary jo bani, lender ka mool aur byaaj. Payment hua: bank / cash / wallet se diya paisa, TDS ki entry, advance, salary se recovery, opening advance. Book ke aakhri panne par yahi soochi chhapti hai.

**Filter (sab pehle se "Select all")**

- **Individual type:** ek hi list, har type par tick, upar "Select all". Tabs nahi.
- **Individual:** naam ki list, search aur "Select all" ke saath; chune hue types ke hisaab se chhoti ho jati hai.
- **Site:** wahi universal site filter.
- **Tareekh:** wahi universal date filter (This FY, This Month, All Time, ya do tareekhein). Pehle se **"Shuru se aaj tak"**.
- **Dikhana:** Sab / sirf Dues / sirf Advance; "Settled chhupao" ka tick.
- Pehli tareekh chunne par har individual ki ek aur line / column aati hai: **"Pehle ka baaki"**, taaki "Baaki" hamesha poora sach rahe, sirf us period ka nahi.
- Kuch hi sites chunne par individual ki pehli line "Chuni hui sites" kehlati hai.

**Book**

- Section kholte hi book screen par khuli milti hai (sab type, sab individual, sab sites, shuru se aaj tak).
- **"Download PDF book"**: ek click. Universal Book jaisa roop: cover (company, tareekh, lage hue filter), Saar, har type ka chapter, har individual ka segment, aakhri panne par kul jod aur "kya ginta hai". Individual ka segment do panno me nahi toot'ta jahan tak ho sake.
- **"Download Excel"**: teen sheet — Saar, Individual-wise (ek line har individual), Site-wise (ek line har individual × site); poore rupaye.
- Bahut bade data par book Universal Book ki tarah taiyar hoti hai aur taiyar hone ka haal dikhata hai.

**Milaan**

- Book ka har number us individual ki ledger se aata hai, isliye Universal Book ke "Dues and advances" chapter se milta hai.
- Banate waqt ek baar "Total Party Dues" card aur Outstanding pages se milaan hota hai. Farq mile to wajah ke saath owner ko dikhaya jata hai; un purani screens ka koi number owner ki haan ke bina nahi badalta.

**Kaun dekhta hai**

Naya haq "Dues & Advance Book" (dekhna, export). Owner aur Super Admin ke paas pehle se. Baaki ko Role Access me tick dene par. Jo aadmi kuch hi sites dekh sakta hai, use sirf unhi sites ki lines aur unhi ka jod dikhta hai.

### 6. Aggregate All Expense — jaanch

- Popup me From–To tareekh aur Excel / PDF pehle se bane hain. Naya kuch nahi banta.
- Chaar period par (aaj, is mahine, pichhla saal, apni chuni tareekhein) har head ka number uski apni entries se milaya jata hai, aur heads ka jod = Total Expense.
- Jahan Aggregate ka total aur card ka Total Expense alag hon, wahan farq ki line likh kar di jati hai. Jo number galat nikle, wahi theek hota hai.

### 7. Govt Receipt — shuru se aakhir tak jaanch

Ek TEST receipt se: cheque ke saath save (bank + reference zaroori), katautiyon ke saath (TDS / GST / other / retention), net = gross − katautiyan. Phir har jagah milaan: Govt Receipts list, Bank Book (cheque rakam), Cash Day Book (sirf cheque rakam), Current Status (Gross Received, Cheque Received, katautiyan), Checking, Audit (CA). Badalne par wapas unchecked; reverse / adjust / refund; site tak seemit user; phone ki chaudai; har mana karne wala sandesh saaf. Jo fail ho, wahi theek hota hai.

### 8. P2 poori tarah Checking me

- P2 deal aur P2 collection (bank, UPI, cash wallet) Checking me aati hain, 30-second niyam aur Pass / Reject / Flag ke saath: dobara parkha jata hai.
- Deal cancel aur collection ka sudhaar / cancel bhi Checking me aata hai; check hui entry badle to wapas unchecked.
- Commission deal ki hi khidki me dikhta hai (bill, commission, net). Deal check hote hi commission bhi check maana jata hai; woh alag se pending nahi rehta.
- "Kisne kya check kiya", Control & Audit reports aur "Report se Checking" me P2 ki ginti Checking screen ki ginti se milti hai.

### 9. "TDS deposited" — asli entry se jaanch

- Test company me ek TEST supplier bill TDS ke saath, phir us TDS ki ek jama (deposit) entry, app ke maujooda raaste se.
- Milaan: Audit (CA) ka "TDS deposited", supplier ki ledger, Bank Book, CA ki Excel / Tally file.
- Agar TDS jama bharne ka raasta screen par na mile, to pocket wahin ruk kar owner ko bataya jata hai.

### 10. Inactive site ka saboot — darj test

Teen test jinka nateeja likha jata hai:
1. Saboot ke beech jaan-boojh kar ek number hilana → saboot fail, site apne aap wapas active.
2. Ek report ko na padhne dena → status badalta hi nahi.
3. Sab barabar → pass.

Saath me: ek bhari test site ko inactive karke har report pehle aur baad me milana, aur yeh jaanch ki site ka status badalne ka ek hi raasta khula hai.

### 11. Inactive site ki photos — 7 din Restore, phir hamesha ke liye delete

Niyam wahi jo owner pehle manzoor kar chuka hai (`plan_site_inactive_photos.md`):

- **Kaun-si photos:** har photo / document jo aisi entry par lagi hai jiski site yahi inactive site hai, bill samet. Company-level entry ki photo nahi mit'ti. Wahi file kisi active site ki entry par bhi lagi ho to rehti hai. Zara bhi shak ho to photo "Ruki hui photos" ki soochi me aati hai aur owner tay karta hai.
- **7 din:** site card aur har judi entry par chip "Hatengi: 19 Mar". **Restore photos** ginti rok deta hai. Reactivate karne par ginti apne aap cancel. Baad me **Delete photos** dabane par nayi 7 din ki ginti.
- **7vin raat ke baad:** har photo mitane se theek pehle dobara jaanch; asli file aur preview mit'ti hain; storage se dobara padh kar pakka hota hai, tabhi "deleted" likha jata hai. Jo na mite, agli raat dobara; teen raat fail to "nahi mit saki" dikhta hai, jhootha "deleted" kabhi nahi. Chalti safai **Stop** se rukti hai.
- **Baad me:** photo ki jagah sleti tile "Photo hata di gayi — site inactive · tareekh". Entry ka paisa, tareekh, number aur checking status jyon-ke-tyon; "Pehle = Baad" card yahi saabit karta hai. **Delete certificate** (Excel / PDF) me har photo ki line.
- **Built-in storage ki seema:** wahan se file mitane ki ijazat platform nahi deta. Purani files pehle Supabase me laayi jati hain (copy → fingerprint milaan → tab pointer badalta hai). Jo wahan reh jaye use khaali file se badal diya jata hai; certificate par yeh saaf likha hota hai.
- **Do taale:** (1) poori rehearsal ek test site par pass ho: inactive → 7 din → har jagah se gayab → entries barabar; (2) uske baad owner har company me khud switch chalu kare, site ka naam type karke. Tab tak koi photo nahi mit'ti, Preview me bhi nahi, Live par bhi nahi.
- Jo sites pehle se inactive hain, unki ginti apne aap shuru nahi hoti; har site par owner khud "Delete photos" dabata hai.

### 12. 120-din archive

- Photo tab archive shelf par jati hai jab entry ki tareekh aur upload, dono 120 din se purane hon. Active sites ki photos bhi.
- Har raat chhote hisson me, storage ke andar hi ek shelf se doosri par. Move ke baad jaanch; fail ho to photo wahin rehti hai. "Pehle delete, phir copy" kabhi nahi.
- Purana bill kholne par preview tile turant dikhti hai, chhote "Archive" chip ke saath; tap karne par asli photo archive se aati hai.
- Photo Storage screen par patti: Working kitna, Archive kitna, site-wise.
- Archive ke liye Supabase zaroori hai; woh juda na ho to archive band rehta hai.

## User flow

**A. Budget purani tareekh par**
1. Budget → Month tab → "Kis tareekh par dekhna hai" → tareekh chuno.
2. Us din tak ka kharcha, us din ka kharcha aur us din ka Budget Left dikhta hai → Excel / PDF.

**B. Purana kharcha haath se**
1. Budget → Special Expense → head chuno (apne aap wala bhi) → purani tareekh → rakam → note → Save.
2. Us head ki "Special Exp." column me dikhta hai.

**C. FD / BG ka haal**
1. FD ya BG screen → "Abhi ka haal" column; upar "Agle 30 din me" patti.
2. Current Status → company ya site card → "FD / BG (sirf jaankari)" → tap → list → Excel / PDF.

**D. Dues & Advance Book, ek click**
1. Sidebar → Dues & Advance Book → book screen par khuli milti hai.
2. "Download PDF book" → book aa jati hai.

**E. Sirf suppliers ka dues**
1. Filter → Individual type me sirf Supplier → Dikhana: sirf Dues.
2. Kisi supplier par tap → uski sites → site par tap → ledger.

**F. P2 check karna**
1. Checking → filter "P2" → entry kholo → 30 second → tick → Pass / Reject / Flag.

**G. Inactive site ki photos**
1. Inactive Sites → site → "Delete photos" → ginti, size aur tareekh padho → site ka naam type karo.
2. 7 din tak "Restore photos". Kuch na karein to 7vin raat ke baad photos mit jati hain → certificate.

**H. Purani photo dekhna**
1. 120 din se purana bill kholo → preview turant, "Archive" chip → tap → asli photo.

## UI/UX feel

- SitePe ka aaj ka roop: shaant cards, saaf numbers; laal aur amber sirf asli chetavni ke liye.
- **Dues & Advance Book Universal Book jaisi:** gehra neela cover, serif sheershak, sunehri line, upar tiles, phir chapters. DUES gulaabi-laal, ADVANCE teal-hara, SETTLED sleti. Rakam daayin taraf, ek seedh me.
- "DUES = humein dena hai · ADVANCE = unse lena hai" ki patti hamesha upar; padhne wale ko sochna na pade.
- Individual ka segment ek card: upar poora hisaab mota, neeche sites halke rang me.
- Filter ek hi panel me; tabs nahi. Har list me search aur "Select all".
- FD / BG ka haal ek chip me: hara / amber / laal / grey.
- Card ka FD / BG block halke rang aur dashed border me, "Sirf jaankari" ke nishaan ke saath, taaki koi ise kharcha ya income na samjhe.
- Purani tareekh ka Budget view upar amber patti ke saath, taaki koi ise aaj ka na samjhe.
- Wapas-na-hone-wala kaam (photo delete) alag dikhta hai: gehra laal button, site ka naam type karna, pehle ginti aur size saamne.
- Sab kuch phone ki chaudai par poora chalta hai; table side me scroll hoti hai, book ke segments ek ke neeche ek aate hain.

## Implementation phases

### Phase 1 — abhi banega (14 pockets, isi kram me)

| Pocket | Kaam | Pass hone ka matlab |
|---|---|---|
| 1 | Budget: purani tareekh par dekhna + Month tab ka Excel / PDF | Kisi bhi tareekh ka view us din tak ki entries ke jod se milta hai; aaj ka view jaisa tha waisa. |
| 2 | Budget: apne aap wale heads par haath ka purana kharcha + budget ki poori jaanch | Rakam sirf Special Exp. column me; Total Expense, card aur Insights me koi farq nahi. |
| 3 | FD / BG list ka "Abhi ka haal" | Har FD / BG ka haal aur din sahi; chaaron button ka jod = sab chalti FD / BG; koi balance nahi hila. |
| 4 | Current Status card par FD / BG block | Company block = sab site blocks ka jod; card ka har purana number pehle = baad. |
| 5 | Dues & Advance Book: numbers, screen, filter, drill-down | Har individual = uski sites ka jod; har type = uske individuals ka jod; har number ledger se milta hai. |
| 6 | Dues & Advance Book: PDF book, Excel, haq, phone | PDF = Excel = screen; seemit staff ko sirf uski sites; ek click me book. |
| 7 | Aggregate All Expense ki jaanch | Chaar period par har head apni entries se milta hai. |
| 8 | Govt Receipt ki poori jaanch | Ek receipt har jagah ek hi rakam se dikhti hai. |
| 9 | P2 poori tarah Checking me | P2 ki har tarah ki entry Checking me aati, pass / reject / flag hoti aur ginti me milti hai. |
| 10 | "TDS deposited" ki jaanch | Jama ki rakam Audit (CA), ledger aur Bank Book me ek hi. |
| 11 | Inactive site ka saboot | Teenon test ka nateeja darj; ek hi raasta khula. |
| 12 | Photo ki asli delete ki buniyaad | Test file: save → padhna → delete → dobara padhne par "nahi hai"; purani files Supabase me, ginti aur size pehle = baad. |
| 13 | Inactive site ki photos: 7 din, Restore, Stop, delete, certificate | Test site par poori rehearsal pass; entries barabar; switch band. |
| 14 | 120-din archive + storage patti | Move hui photo archive se khulti hai; fail hua move photo ko wahin chhodta hai. |

Pocket 7 se 11 jaanch ke pockets hain: jo fail ho wahi theek hota hai. Agar theek karne se koi maujooda number badle, to pehle owner ko pehle / baad dikhaya jata hai.

### Phase 2 — iske baad (owner ke kehne par)

- Baaki reports par Excel / PDF aur date options; roop owner batayega.
- Dues & Advance Book: saved filter, mahine ki apne aap bani book aur email, "kitne din se baaki", Copy link.
- FD / BG block Universal Book ke site cards me.
- Asli photo ka seedha 2-minute private link; archive ko saste storage par le jana.
- Pichhle kaam ki chhoti bachi jaanch: Cash Day Book "All Time" ka dobara test, salary slip Pay me wallet chunna, CA Master Book ke buttons screen par, subah aur haazri ke email ka asli send.

### Phase 3 — aage

- Item chain (Category → Unit → Item → Party), purani Mappings hatana, unit ke hisaab se stock.
- Audit Book ke bache sujhaav, backup restore ke poore saboot samet.
- Bahut zyada users ke load ka naapa hua saboot.
- WhatsApp / SMS.

## Assumptions

1. Kram owner ki list ka hi hai. Photo ka kaam sabse aakhir me, kyunki sirf wahi wapas nahi hota.
2. Budget ka purani tareekh wala view sirf padhne ka hai; haath ke override us view me nahi lagte.
3. Budget me ginti entry ki apni tareekh se hoti hai, bharne ke din se nahi.
4. Apne aap wale heads par haath ka kharcha "Special Expense" hi hai: alag column, Budget Left se ghatta hai, kisi Total Expense me nahi judta. Note zaroori, aage ki tareekh nahi, aur aaj ki tarah sirf poori company dekhne wale log bhar sakte hain.
5. Site head par dala gaya haath ka kharcha us site ke card me nahi judta.
6. Month tab ka Excel / PDF maanga nahi gaya tha; isliye joda ki screen ek hi baar chhui jaye.
7. FD / BG par "Tareekh nikal gayi" sirf nishaan hai. Status khud nahi badalta; band karna aaj ki tarah Close se hi hota hai.
8. "Agle 30 din" ki had fixed hai.
9. Card ka FD / BG block sirf jaankari hai aur sirf unhe dikhta hai jinke paas FD / BG dekhne ka haq hai.
10. "Record only" FD ginti me aati hai, rakam ke jod me nahi, jaisa FD screen aaj karti hai.
11. Naam "Dues & Advance Book"; sidebar me apna section.
12. Book ke numbers ledger wale hain. "Total Party Dues" card aur Outstanding pages nahi chhue jate; sirf ek baar milaan hota hai.
13. Book pehle se sab kuch dikhati hai: sab type, sab individual, sab sites, shuru se aaj tak, settled bhi. Jin individuals ki koi entry hi nahi, woh nahi aate.
14. Pehli tareekh chunne par "Pehle ka baaki" ki line aati hai, taaki Baaki poora sach rahe. Yeh owner ke "paanch column" me ek jod hai.
15. Govt Officers (PC) type is book me nahi aata.
16. Har type ke andar sabse bada dues sabse upar; A–Z ka vikalp.
17. "Dikhana: Sab / sirf Dues / sirf Advance" aur "Settled chhupao" maange nahi gaye the; filter ka chhota jod hain.
18. Book ka haq naya hai. Owner aur Super Admin ke paas pehle se; purane roles ko apne aap nahi milta. Live par jane ke baad owner ko tick dena hoga.
19. Aggregate popup me dues ka block nahi banta (owner ne sidebar ki book chuni). Loan Aggregate "aaj ki position" hi rehta hai.
20. P2 commission deal ke saath hi check hota hai; alag se do baar nahi.
21. TDS jama ki entry app ke maujooda raaste se hi hoti hai; naya screen bina poochhe nahi banta.
22. Inactive site ka aaj ka niyam (sirf padhna; nayi entry aur nayi photo band) nahi badalta.
23. Photo ke pehle se manzoor niyam jyon-ke-tyon: har tarah ki photo (bill samet), entry par sirf note, koi copy nahi; confirm screen par ek line ki tax chetavni (kaagaz ke asli bill sambhal kar rakhein); backup restore se mit'i photos wapas nahi aatin.
24. Photo delete ka switch har company me band se shuru hota hai. Owner rehearsal ka nateeja dekh kar khud chalu karta hai; switch chalu hone ke baad naya inactive hone par ginti apne aap shuru hoti hai.
25. Raat ka photo kaam maujooda raat 2:30 baje wali run ke saath chalta hai. Platform par 5 schedule ki had poori ho chuki hai, isliye naya schedule nahi banta.
26. Supabase ka account, plan aur kharch owner ka hai. Supabase ki purani "service_role" key 2027 ki shuruaat me band ho rahi hai; uske pehle owner ko nayi secret key secure card me daalni hogi (chat me kabhi nahi). App dono key leti hai.
27. Screens ke label aaj ki tarah English me; book ke andar ki patti Hinglish me.
28. Baaki reports ka Excel / PDF aur "Dildol" site is plan me nahi chhue jate.
29. Kaam Preview me hota hai; Live par tabhi jata hai jab owner deploy kare.
