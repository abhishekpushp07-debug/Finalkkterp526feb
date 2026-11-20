# SitePe — Inactive Sites, Photo Shelves (7-din delete · 120-din archive), Morning Email aur Report se Checking

> Yeh pehle manzoor hua plan hai (2026-11-19), jyon-ka-tyon rakha gaya. Nayi guideline `plan.md` mein teen baatein badli hain, baaki sab faisle waise hi hain:
> 1. **Kram:** inactive site ki bachi jaanch pehle (Step 8); photos, archive aur subah ka email sabse aakhir mein (Step 22–26).
> 2. **Section 5 ka taala ("sirf purana hisaab") lagu nahi hai.** Owner ke baad ke niyam se inactive site par entry khuli rehti hai aur sirf nayi photo band hoti hai. Isliye section 4 ki "rok", section 7 ka "inactive ke baad ki entries" register aur section 9 ki "inactive site par baad mein lagi photo" wali line usi niyam ke hisaab se padhi jayein.
> 3. **Report se checking** ab Checking ke sab entry types par (yahan paanch likhe hain).

Site ko inactive karna bina kisi ledger ya total ko chhue: uska paisa har report mein gina jata rahe, aur sirf uski photos 7 din baad har jagah se hamesha ke liye mit jayein (7 din tak Restore).
Saath mein: 120 din se purani photos alag archive shelf par jo sirf maangne par aayein, roz subah ka Control email, report se seedha checking (30-second rule), aur Inactive Party ki had 1800 din.

## Who it's for

- **Owner:** site inactive / reactivate karna, photos Restore ya Delete karna, storage dekhna, subah ka email, report se checking.
- **Accounts team:** inactive site ka purana hisaab chukana (payment, retention, govt receipt, advance).
- **Checker / senior checker:** Approval Workflow report se seedha checking.
- **Site users:** inactive site ka poora itihaas padhna; us par naya kharcha nahi.

## Core features and experience

### 1. Aaj ke code ki jaanch — nau baatein jin par yeh strategy tiki hai

Yeh andaaza nahi hai; app ka maujooda code padh kar mila hai.

1. **Paisa gayab hota hai.** Current Status (aur usi se banne wale Insights) sirf "active" sites ginta hai. Site inactive karte hi uski poori income aur kharcha company ke total se nikal jata hai. Yahi "hisaab kharab hona" hai.
2. **Site list sirf active sites deti hai.** Inactive site sidebar ke site chooser se, aur un sab filters se jo yeh list use karte hain, gayab ho jati hai.
3. **Status badalne ke do alag raaste hain, dono ek click ke.** Koi jaanch nahi, wajah apne aap bhar di jati hai, aur ek raasta Office site ko bhi inactive kar sakta hai.
4. **Taala "sab ya kuch nahi" hai.** Jahan laga hai wahan purane bill ka payment bhi ruk jata hai. Aur har module ko use khud lagana padta hai, isliye kahin chhoot bhi sakta hai.
5. **Photo ka "Remove" asli delete nahi hai.** File storage mein padi rehti hai, bas chhup jati hai.
6. **Built-in storage se file kabhi nahi mit'ti.** Platform ka likhit niyam hai: "uploaded files are permanent". Supabase abhi juda nahi hai, isliye ab tak ki saari photos wahin hain. Supabase wala hissa app mein bana hua hai, par usme bhi "delete" abhi likha nahi gaya.
7. **Attachments teen peedhi ki hain.** Naya photo register (party + site + date tag ke saath), usse pehle ka upload, aur sabse purani server-disk files. Tag sirf nayi wali par hain.
8. **Tag upload ke din ka hota hai.** Entry baad mein doosri site par chali jaye to tag purana reh jata hai. Isliye sirf tag dekh kar mitana khatarnak hai.
9. **Backup mein photo hoti hi nahi.** Phir bhi Remove ki screen kehti hai "copy backup mein rahegi". Yeh line galat hai aur theek hogi.

### 2. Paanch pakke vaade

1. **Entry kabhi nahi mit'ti, kabhi nahi badalti.** Inactive karne ya photo mitane se kisi bill, payment, challan, kharcha, salary, stock ya ledger ka paisa, tareekh, number ya checking-status nahi badalta. Sirf photo ka khaana badalta hai.
2. **Inactive site ka paisa har total mein hamesha gina jayega.** Site ka status sirf yeh tay karta hai ki us par naya kaam ho sakta hai ya nahi — hisaab mein ginti par uska koi asar nahi.
3. **Ek darwaza, ek taala.** Site inactive karne ka ek hi raasta, aur inactive site par entry rokne ka ek hi taala — poore app ke liye.
4. **Photo tabhi mit'ti hai jab uski entry kehti hai ki woh inactive site ki hai.** Zara bhi shak ho to photo rukti hai aur aapse poocha jata hai.
5. **Har wapas-na-hone-wale kaam ka saboot.** Jo sach mein nahi hua, woh "ho gaya" nahi dikhega.

### 3. "Inactive Sites" — sidebar mein alag screen

Sidebar mein naya item **Inactive Sites** (sirf owner ko dikhta hai). Ek hi screen:

- **Storage patti (upar):** Working shelf (pichhle 120 din) kitna, Archive shelf kitna, ab tak kitni jagah khali hui.
- **Active sites:** naam, aakhri entry ki tareekh, khula paisa, photos ki ginti aur size, button **Make inactive**.
- **Inactive sites:** kab aur kisne inactive ki, wajah, abhi khula paisa, inactive hone ke baad ki entries, seal ki haalat, aur photos ka chip:
  - "Deleting in 5 days" + button **Restore photos**
  - "Photos kept" + button **Delete photos**
  - "Photos deleted · 12 Mar" + certificate
  - Buttons: **Reactivate**, **Site statement**.
- **Itihaas:** har inactive / reactivate / restore / delete ka record.

Sites screen ki purani "Deactivate / Archive" buttons aur doosra chhupa raasta, dono band honge. Site inactive karne ka sirf yahi ek raasta rahega.

### 4. Site inactive karna — jaanch, confirm, saboot

**Kadam 1 — Jaanch (kuch nahi badalta).** Screen live numbers dikhati hai; har line apni report kholti hai.

Rok — pehle theek karna hoga:

- Office site kabhi inactive nahi hoti.
- Is site ki TARAF koi stock transfer raaste mein hai.
- Jin staff ki salary is site par lagti hai (warna agle mahine ki salary inactive site par naya kharcha banati) — pehle unhe doosri site par karein.
- Is site par lage vehicle / equipment — pehle hatayein.

Chetavni — dekh kar tick, rok nahi:

- Khula paisa: supplier / thekedar ka baaki, roka hua retention, jama karna baaki TDS, adjust na hue advance, salary baaki, govt se aana baaki.
- Jo entries abhi check nahi hui, flagged ya rejected hain: "inki photos bhi 7 din mein hat jayengi — pehle check kar lein".
- Bina bill ke challan, is site SE raaste mein transfer, pending stock count, draft opening.
- Bacha stock (keemat) aur site wallet ka cash.
- Is site par khule loan / BG / FD: "byaaj aur charge is site ke kharche mein judte rahenge jab tak yeh band na hon".
- Jo users sirf isi site ke hain (woh sirf padh payenge).
- Photos: "1,240 photos · 1.1 GB — 19 Mar ko hamesha ke liye hat jayengi".

**Kadam 2 — Confirm.** Wajah likhein aur site ka naam poora type karein.

**Kadam 3 — Saboot ("Pehle = Baad" card).** System inactive karne se theek pehle aur theek baad yeh numbers nikaal kar milata hai:

- Company ka Current Status total: income, kharcha, status
- Is site ki apni Current Status line
- Sab parties ka kul baaki: abhi dena, roka retention, TDS, advance
- Bank aur cash balance
- Stock ki keemat: poori company aur yeh site
- Salary baaki; loan ka mool aur chadha byaaj; govt se aana baaki
- Is site ki har tarah ki entry ki ginti aur kul rakam
- Is site ki har entry ka fingerprint (badli hui entries = 0)

Sab barabar → site inactive, card hara. **Ek bhi number hila → site apne aap wapas active, kuch nahi badla, photo ki ginti shuru nahi hoti**, aur screen batati hai kaun-sa number hila.

Usi pal ka **Site statement** (Excel / PDF) hamesha ke liye save ho jata hai, aur Audit Trail mein darj hota hai.

### 5. Inactive site par kya chalega — "sirf purana hisaab chukana"

| Module | Chalega | Nahi chalega |
|---|---|---|
| Challan / Bill | Purane challan ka bill banana | Naya challan, naya seedha bill |
| Payment | Purane bill / baaki ka payment, retention wapsi, TDS jama, advance ko bill se adjust | Naya advance |
| Daily Kharch, Other Expenses, Roznamcha kharcha | — | Sab naya kharcha |
| Govt Receipts, Other Income, P2 collection | Paisa aana — sab | Naya P2 deal |
| Salary | Purani slip ka bhugtan | Nayi slip, staff ko is site par lagana |
| Staff advance | Wapsi / adjust | Naya advance |
| Stock | Doosri site ko bhejna, supplier ko lautana | Maal andar lena, consumption, fuel issue |
| Wallet cash | Bacha cash wapas bhejna | Wallet mein paisa daalna, wallet se kharcha |
| Loan / FD / BG | Kist, byaaj, release, band karna, purane BG ka charge | Naya loan / FD / BG |
| Checking | Pass / Reject / Flag | — |
| Budget, Work Programme, Opening | Padhna | Nayi entry |
| Purani entry | Padhna, chhapna, export | Badalna, cancel, delete |

- **Bhooli hui purani entry ya sudhaar?** Reactivate → kaam → dobara inactive. Jo photos mit chuki hain woh wapas nahi aatin.
- Nayi entry ke site-chunav mein inactive site sirf upar ke "chalega" wale kaam mein dikhti hai.
- **Taala kaise kaam karta hai:** app ka har save pehle se ek "save register" se guzarta hai, jo company ki deewar lagata hai. Inactive site ka taala usi ek jagah lagega. Isse bills, payments, salary jaise protected modules ka andar ka code nahi chhua jata, aur koi raasta — purana ya aage banne wala — bina taale ke nahi bachta. Jo raasta pehchana nahi gaya, woh inactive site par apne aap band rehta hai.
- Rukne par saaf sandesh: "Yeh site inactive hai — sirf purana hisaab chukaya ja sakta hai."

### 6. Reports mein inactive sites — usi list mein, sabse neeche, alag segment

- Har site-wise list mein pehle active sites, phir sabse neeche heading **"Inactive sites"**, aur uske neeche har inactive site apni poori line / card ke saath — poore numbers, drilldown, export sab.
- Teen jod saaf: **Active sites ka jod + Inactive sites ka jod = Company total.**
- Site chunne ke har dropdown aur sidebar ke site chooser mein bhi yahi kram: active upar, "Inactive sites" neeche.
- Ledgers, registers aur exports mein inactive site ka naam hamesha sahi dikhega, saath mein chhota "Inactive" chip.
- **Formula ek bhi nahi badalta.** Sirf yeh badalta hai ki kaun-si sites gini jati hain: ab sab.
- **Seedhi baat:** jin companies mein pehle se inactive sites hain, unka Current Status total is sudhaar ke baad badlega, kyunki chhupa hua paisa wapas gina jayega. Sudhaar se pehle aur baad ka site-wise farq aapko dikhaya jayega.
- Low-stock alert, agle mahine ka budget aur work-programme planning mein inactive site nahi aati — yeh rozmarra ka kaam hai, hisaab nahi.

### 7. Seal — roz ki jaanch ki hisaab waisa hi hai

- Inactive hote hi site ki har tarah ki entry ki ginti, kul rakam aur fingerprint **seal** ho jate hain.
- Uske baad jo bhi chukane wali entry hoti hai, woh site ke **"inactive ke baad ki entries"** register mein apne aap judti hai. Owner ek nazar mein dekhta hai ki site band hone ke baad us par kya-kya hua.
- Har raat jaanch: **Seal + register ki entries = aaj ki haalat.** Zara bhi farq — kisi bhi raaste se — to Control Desk aur subah ke email mein laal alert: "Inactive site ka hisaab badla", saath mein kya badla.
- Reactivate karne par seal khatm; itihaas bana rehta hai.

### 8. Photo storage — do shelf, ek register

- **Main storage aapka Supabase account** (jaisa aapne kaha). Built-in storage sirf tab chalta hai jab Supabase juda na ho.
- Supabase judte hi ab tak ki saari photos built-in storage se Supabase mein laayi jayengi: copy → fingerprint milaan → tab pointer badlega. Koi photo beech mein gum nahi ho sakti.
- **Do private shelf:**
  - **Working shelf** — pichhle 120 din ki photos, aur sab active photos ki chhoti preview.
  - **Archive shelf** — 120 din se purani asli photos; sirf maangne par aati hain.
- Teenon peedhi ki attachments isi ek register mein gini jayengi, taaki delete aur archive ka ek hi raasta ho.
- **Built-in storage ki seema (seedhi baat):** wahan se file mitane ki ijazat platform deta hi nahi. Jo purani file wahan reh jayegi, use ek khaali file se badal diya jayega — photo padhne layak nahi rahegi. Platform ka counter is se ghatega ya nahi, yeh platform ke haath mein hai; certificate par yeh saaf likha hoga.
- **Agar Supabase juda nahi hai:** inactive site ki photos app se hat jayengi aur file khaali kar di jayegi, lekin "poori tarah mit gayi" ka certificate nahi milega, aur archive shelf band rahegi.
- **Jagah ka andaaza:** app har photo ko chhota karke lagbhag 1 MB mein rakhti hai. Supabase ka free plan 1 GB (lagbhag 1,000 photos) deta hai; Pro plan (US$25 / mahina) 100 GB (lagbhag 1 lakh photos), uske upar lagbhag US$0.02 per GB per mahina. Plan aur kharch aapka faisla hai.

### 9. Inactive site ki photos — 7 din Restore, phir har jagah se hamesha ke liye delete

**Ek hi niyam: inactive site ki koi photo 7 din se zyada nahi rehti — jab tak aap Restore na dabayein.**

- "Pehle = Baad" card hara hote hi 7 din ki ginti apne aap shuru.
- **7 din tak** photos poori tarah dikhti aur khulti hain. Site card par aur har judi entry ki photo patti par amber chip: "Hatengi: 19 Mar".
- **Restore photos** (7 din mein kabhi bhi): ginti ruk jati hai, photos rehti hain, site inactive hi rehti hai. Baad mein **Delete photos** dabane par nayi 7 din ki ginti.
- **Reactivate** karne par ginti apne aap cancel.
- Subah ke email aur Control Desk mein ulti ginti: "3 din baaki", "kal".

**Kaun-si photos mit'ti hain:** har photo aur document jo aisi entry par lagi hai jiski site yahi hai — har module, teenon peedhi, dono shelf, aur woh photos bhi jo kisi ne pehle "Remove" ki thi par file chhup kar padi hai.

**Kaun-si rukti hain:**

- Company-level entry ki photo — is raaste se kabhi nahi mit'ti.
- Wahi file kisi active site ki entry par bhi lagi hai — tab tak rehti hai.
- Tag aur entry mein farq hai — "Ruki hui photos" ki soochi mein aati hai; aap ek tap se tay karte hain.

**7vin raat ke baad, chhote hisson mein:**

1. Har photo ko mitane se theek pehle dobara jaanch: site ab bhi inactive hai, Restore nahi daba, entry ab bhi isi site ki hai.
2. Asli file aur preview mitayi jati hain — jis shelf par bhi hon.
3. Storage se dobara padh kar pakka kiya jata hai ki file sach mein gayi. Tabhi record par "deleted" likha jata hai.
4. Jo na mit sake, agli raat dobara koshish; teen raat fail to "nahi mit saki" dikhti hai — kabhi jhootha "deleted" nahi.
5. Chalti safai ko **Stop** se rok sakte hain; bachi photos bach jati hain, jo ja chuki woh nahi lautengi.
6. Beech mein ruk jaye to agli raat wahin se aage; koi photo do baar nahi ginti.

**Kahan-kahan se mit'ti hai:**

| Jagah | Kya hota hai |
|---|---|
| Working shelf ki asli photo | Mit'ti hai, padh kar pakka |
| Archive shelf ki asli photo | Mit'ti hai, padh kar pakka |
| Chhoti preview | Mit'ti hai |
| ERP server ki yaad mein rakhi preview | Turant saaf |
| Upload ke adhoore tukde | Saaf (waise bhi 24 ghante mein khud hat'te hain) |
| Purani peedhi ki attachments | Mit'ti hain |
| Built-in storage mein reh gayi purani file | Khaali file se badli jati hai (platform ki seema) |
| Backup | Usme photo hoti hi nahi |
| App ke bas ke bahar | Jo copy kisi ne phone / computer mein download kar li; browser mein zyada se zyada 24 ghante |

**Baad mein kya dikhta hai:** photo ki jagah sleti tile — "Photo hata di gayi — site inactive · 19 Mar 2027", saath mein file ka naam, upload ki tareekh aur size. Yahi note entry ke page, Checking ki khidki aur photo viewer mein. Koi tooti tasveer nahi.

**Saboot:**

- **"Pehle = Baad" card:** site ki har entry mein photo ke khaane ke alawa sab kuch pehle aur baad mein milaya jata hai; ginti aur rakam barabar. Farq mile to safai turant rukti hai aur laal alert aata hai.
- **Delete certificate (Excel / PDF, hamesha rakha jata hai):** har photo ki line — entry ka type aur number, party, tareekh, file ka naam, size, fingerprint, kis jagah se mit'i.
- Audit Trail mein har kadam.

**Inactive site par baad mein lagi photo** (jaise retention payment ki slip): upload ke 7 din baad apne aap mit jati hai. Tile par likha rehta hai "7 din mein hat jayegi".

**Backup restore:** mit'i hui photos ka register restore se kabhi peeche nahi jata. Purana backup wapas aaye to entries laut aati hain, photos nahi — wahi note dobara lag jata hai.

### 10. 120-din archive — active sites ke liye bhi

- **Niyam:** photo tab archive shelf par jati hai jab entry ki tareekh aur upload, dono 120 din se purane ho jayein.
- Har raat, chhote hisson mein. Photo storage ke andar hi ek shelf se doosri par jati hai — ERP server ke raaste nahi guzarti.
- Move ke baad jaanch; move fail ho to photo working shelf par hi rehti hai. "Pehle delete, phir copy" kabhi nahi.
- **Dekhne ka anubhav:** purana bill kholne par preview tiles turant dikhti hain (preview working shelf par rehti hai), tile par chhota "Archive" chip. Tap karte hi asli photo seedhe archive se aati hai. Download, Checking ki khidki aur photo viewer — sab jagah yahi.
- Inactive site ki photos Restore ki gayi hon to woh bhi isi niyam se archive hoti hain.
- Storage patti dikhati hai: Working kitna, Archive kitna, site-wise.

### 11. Speed ka sach — seedhi baat

- **Photos ERP ke database mein nahi hain.** Bill, ledger ya report kholne par koi photo load nahi hoti — sirf ginti. Isliye lakhon purani photos pade rehne se entry ya report dheemi nahi hoti, aaj bhi nahi.
- Photos ka asli bojh teen jagah hai: (a) har photo dekhte waqt ERP server use storage se utha kar aage bhejta hai, (b) upload ERP ke database se guzarta hai, (c) storage ka quota aur bill.
- **Is plan mein:** asli photo — working ho ya archive — ab seedhe storage se ek private, 2-minute ke link se khulegi. ERP server sirf ijazat dega; photo ka wazan us par nahi aayega. Storage ka bojh 7-din delete aur archive se ghatega.
- **Jo nahi badlega:** archive banne se reports ki raftaar nahi badhegi, kyunki woh photos par nirbhar thi hi nahi. Archive ka asli fayda hai saaf-suthra working storage aur aage chal kar sasti jagah par le jaane ki suvidha.

### 12. Morning Control Email

- **Kab:** roz subah 7:00 baje (IST). **Kise:** owner ke zyada se zyada 3 email pate. Login phone se hota hai, isliye owner Control Desk par "Morning email" mein pata likhta hai; us pate par ek baar confirm link jata hai; confirm ke baad hi roz ka email shuru hota hai.
- **Andar** (wahi numbers jo us pal Control Desk par hain):
  - chhe bade number: Waiting for a decision, Waiting for checker (rakam ke saath), Waiting 30+ days, Rejected not corrected, Exceptions, Checked this year %;
  - aaj ke laal alert, har ek ginti ke saath; amber alert ki sirf ginti;
  - inactive sites: photos ki ulti ginti, "delete poora", ya laal "hisaab badla" alert;
  - archive ya delete mein koi atki hui photo;
  - button "Open Control Desk" (login zaroori).
- Party ke naam, entry ki detail ya attachment email mein nahi hoti.
- Laal alert na ho to bhi email jata hai — hari line ke saath, taaki email na aaye to pata chale kuch gadbad hai.
- Har email mein "Yeh email band karo" link; settings mein "Test email bhejo" aur "aakhri email kab gaya / kyun nahi gaya".
- Alag email account ya key nahi chahiye; email account ke Emergent credits se chalta hai. Credits khatm hon to email rukta hai aur Control Desk par notice aata hai.

### 13. Approve From Report — report se seedha checking

- Approval Workflow report mein jo rows "checking" ya "senior review" par hain (bill, challan, payment, other expense, govt receipt), unke aage button **Check**.
- Wahi checking khidki report ke upar khulti hai: poori detail aur photos, **30-second ki ghadi** (server ginta hai; refresh ya dobara kholne se nahi toot'ti), "Maine jaanch li" ka tick, phir **Pass / Reject (wajah zaroori) / Flag for senior (wajah zaroori)**.
- Faisle ke baad row hat jati hai, upar ke number turant badalte hain, aur agli row par ja sakte hain.
- **Ek-ek karke hi** — "sab pass karo" button nahi banega.
- Wahi log kar sakte hain jinke paas Checking screen ka haq hai. Inactive site ki entries par bhi chalta hai.
- Baaki rows pehle ki tarah asli entry kholti hain.

### 14. Inactive Parties — 1800 din

"Inactive Parties" report mein party tab inactive gini jayegi jab 1800 din se koi entry na ho (pehle 180). Report ka sheershak, tile aur samjhaane wali line bhi 1800 dikhayegi. Baaki reports ke din-niyam waise hi rahenge.

## User flow

**A. Site inactive karna**
1. Sidebar → Inactive Sites → site ke aage "Make inactive".
2. Jaanch padhein: rok ho to pehle nipatayein; chetavniyon par tick.
3. Wajah likhein, site ka naam type karein → Confirm.
4. "Pehle = Baad" card hara → site "Inactive sites" segment mein; photos par 7 din ki ginti shuru.

**B. Photos — Restore ya jaane dena**
1. 7 din mein kabhi bhi "Restore photos" → photos rehti hain.
2. Kuch na karein → 7vin raat ke baad photos har jagah se mit jati hain → certificate.
3. Restore ke baad kabhi "Delete photos" → nayi 7 din ki ginti.

**C. Inactive site ka purana hisaab**
1. Accounts wala payment / receipt form kholta hai; inactive site sirf chukane wale kaam mein chuni ja sakti hai.
2. Naye kharche ki koshish par saaf sandesh.
3. Bhooli entry: owner Reactivate karta hai → entry → dobara inactive.

**D. Reports**
1. Current Status ya koi site-wise report kholein → active sites upar, "Inactive sites" segment neeche, teen jod.

**E. Purani photo dekhna**
1. 120 din se purana bill kholein → preview tiles turant, "Archive" chip.
2. Tap → asli photo archive se khulti hai.

**F. Subah ka email**
1. Control Desk → "Morning email" → pata likhein → inbox mein confirm link.
2. Agli subah 7 baje se roz email.

**G. Report se checking**
1. Reports → Control & Audit → Approval Workflow → row par "Check".
2. 30 second dekhein → tick → Pass / Reject / Flag → agli row.

## UI/UX feel

- SitePe ka maujooda roop: shaant cards, saaf numbers; laal aur amber sirf asli khatre ke liye.
- **Pehle number, phir faisla:** har wapas-na-hone-wale button se pehle ginti, size aur tareekh saamne.
- "Pehle = Baad" card hare rang mein, do barabar column — ek nazar mein bharosa.
- Ulti ginti ek chip mein ("5 din baaki") aur uske paas hamesha "Restore photos".
- Inactive segment halke sleti rang mein, par numbers utne hi saaf — chhupa hua nahi, alag rakha hua.
- Mit'i photo ki tile shaant sleti — galti jaisi nahi, darj kiye gaye faisle jaisi.
- Archive photo ka chhota chip; kholte waqt halka "Archive se la rahe hain".
- Wapas-na-hone-wala kaam alag dikhta hai: gehra laal button, site ka naam type karna, saaf shabd.
- Sab kuch mobile par poora chalta hai; lambi soochiyan 50-50 karke khulti hain.

## Implementation phases

### Phase 1 — MVP (abhi banega)

- **Safe Inactive:** Inactive Sites screen; jaanch → confirm → "Pehle = Baad"; ek darwaza aur ek taala; "sirf purana hisaab"; seal aur raat ki jaanch; Site statement.
- **Reports ka sudhaar:** inactive site ka paisa har total mein; Current Status, site-wise comparisons aur har site dropdown mein neeche "Inactive sites" segment; baaki reports mein inactive site apni line par "Inactive" chip ke saath.
- **Photo storage:** Supabase main storage, asli delete, purani photos ka Supabase mein aana, do shelf, ek register.
- **7-din delete:** apne aap ginti, Restore, Stop, har jagah se delete, note tile, "Pehle = Baad", certificate, backup-restore ke baad bhi note.
- **120-din archive:** raat ka move, maangne par seedha archive se, storage patti.
- **Seedha photo link:** asli photos ERP server ke raaste nahi.
- **Morning Control Email**, **Approve From Report**, **Inactive Parties 1800 din**.

Teen taale — jab tak saboot na mile, button band rahega:

1. **"Make inactive"** tabhi khulega jab test company par ek bhari site ko inactive karke har report, dashboard, ledger aur export pehle aur baad mein milaya ja chuka ho — farq sirf label aur segment ka.
2. **Photo delete** tabhi khulega jab Supabase juda ho aur ek test site par poori rehearsal pass ho: inactive → 7 din → delete → har jagah se gayab → entries barabar.
3. **Archive move** tabhi khulega jab test photos ka move aur archive se kholna pass ho.

### Phase 2 — baad mein

- "Inactive sites" ka neeche wala segment bachi hui sab site-wise report tables mein.
- Archive shelf ko ek alag, saste storage account par le jaane ka vikalp.
- Upload bhi seedhe storage mein, ERP database se guzre bina.
- Active sites par bhi user ki hatayi photo: 7 din Restore, phir asli delete.
- Sujhaav: "in sites par 12 mahine se koi entry nahi — inactive karne par sochein."
- Email ke vikalp (samay, site in-charge ko uski site ka email); report se checking ko Roznamcha, salary slip aur staff advance tak badhana.

### Phase 3 — aage

- Poore project ko ek saath inactive karna.
- Poori tarah chukti site ko hamesha ke liye lock karna, final statement ke saath.
- Storage ka anumaan: kis raftaar se bhar raha hai, kab plan badalna hoga.
- Subah ka saar WhatsApp / SMS par.

## Assumptions

1. Site inactive / reactivate, photos Restore / Delete / Stop — **sirf owner**. Inactive Sites screen bhi sirf owner ko dikhti hai.
2. Rok sirf chaar: Office site, site ki taraf raaste mein transfer, is site par lagi staff salary, is site par lage vehicle / equipment. Baaki sab chetavni.
3. "Purana hisaab" mein yeh gina gaya hai: purane challan ka bill, paisa aana (govt receipt, other income, P2 collection), purani slip ka bhugtan, stock / cash bahar bhejna, purane loan / FD / BG ke kaam aur charge, checking ke faisle.
4. Inactive site ki purani entry badalna / cancel / delete — sirf Reactivate karke.
5. Jo sites aaj pehle se inactive hain, unki photos par ginti **apne aap shuru nahi hogi** — har site par aap khud "Delete photos" dabayenge. Aaj ki "Archived" sites inactive dikhengi, ek "Locked" chip ke saath (un par pehle ki tarah koi entry nahi).
6. Jin companies mein pehle se inactive sites hain, unke Current Status aur Insights ke total sudhaar ke baad badlenge; farq pehle dikhaya jayega. Current Status protected hai — yeh badlaav aapki manzoori se, formula chhue bina.
7. Photo kis site ki hai, yeh uski entry tay karti hai; tag se milaan hota hai. Farq ho to photo rukti hai.
8. Aapke chunav ke mutabik: inactive hote hi ginti, har type ki photo (bill samet), entry par sirf note, koi copy nahi. Confirm screen par ek line ki tax chetavni rahegi (bill ka record 6–8 saal rakhna hota hai — kaagaz ke asli bill sambhal kar rakhein); yeh rok nahi hai.
9. Restore ginti rokta hai aur site inactive rakhta hai; delete shuru hone ke baad sirf Stop bachi photos bachata hai.
10. Inactive site par baad mein lagi photo upload ke 7 din baad mit'ti hai.
11. Archive usi Supabase account mein, alag private hisse mein; preview working shelf par rehti hai; 120 din fixed; ginti entry ki tareekh aur upload mein se jo baad ki ho, usse.
12. Asli photo ka seedha link 2 minute chalta hai aur har baar ijazat jaanch kar banta hai.
13. Supabase ka account, plan aur kharch aapka. Aapko do cheezein ek secure card mein daalni hongi (Project URL aur service key) — chat mein kabhi nahi.
14. Supabase juda na ho to: delete "app se hatana + file khaali karna" tak seemit, archive band.
15. Delete aur archive raat mein chalte hain, chhote hisson mein.
16. Backup restore: mit'i photos ka register peeche nahi jata; site ka status backup ke din wala ho jata hai, aur screen yeh batati hai.
17. Low-stock alert, budget aur work-programme planning mein inactive site nahi aati; pending checking mein aati hai.
18. Project ka status is plan mein nahi chhua jata.
19. Email: subah 7:00 IST, roz, zyada se zyada 3 confirm kiye pate, poori company ke numbers, bhejne wale ka naam "SitePe".
20. Report se checking: sirf "checking" aur "senior review" rows, paanch entry-type, ek-ek karke, wahi haq jo Checking screen ka.
21. Inactive Party: 1800 din; kisi aur report ka din-niyam nahi badla.
22. Screens ke label app ki tarah English mein.
23. Banane wale ke liye code ki jaanch ke notes `site_inactive_annex.md` mein; pehle ka report-logic plan `plan_report_logic_161.md` mein jyon-ka-tyon.
