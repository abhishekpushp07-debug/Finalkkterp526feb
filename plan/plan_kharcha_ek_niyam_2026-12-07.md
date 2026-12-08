# Kharcha ka Ek Niyam + Har Type ka Apna Hisaab (model by model, pocket by pocket)

(Owner ka manzoor kiya hua plan, 7 Dec 2026. Master list /app/plan/plan.md isi file ke niyam maanti hai.)

SitePe mein kharcha, baaki, advance aur jama ek hi saaf niyam se chalenge. Supplier ka kharcha sirf uska challan / bill hai. Baaki har individual ka kharcha woh payment hai jo use diya gaya; lender ke case mein sirf diya hua byaaj.
Har party type ka "dena hai" uske apne module mein, apne fields ke saath banega: maal, kaam, trip, kiraya, fees, sarkari, salary, loan. Card, ledger, dues, Insights aur reports mein ek hi number aayega; Cumulative kharcha aur Jama (wapas lena hai) alag se dikhenge.

## Kiske liye
- **Owner:** dekhta hai aaj ka asli kharcha kitna hua, har individual ka kitna baaki hai, kahan-kahan jama pada hai jo wapas lena hai, aur Cumulative kharcha kitna hai. Har jagah ek hi number.
- **Site / office staff:** har type ki entry uske apne form mein karte hain. Wahan wahi fields hote hain jo us kaam mein lagte hain.
- **Checkers:** har "dena hai", har payment aur wallet ka har kharch Checking se guzarta hai.
- **Accountant / CA:** ledger, Dues & Advance Book, lender ka mool / byaaj aur jama, sab saaf alag-alag milta hai.

## Core features aur experience

### 1. Kharcha ka niyam (final, owner 7 Dec)
- **Supplier:**
  - Kharcha sirf challan ki rakam hai, bill banne ke baad bill ki rakam.
  - Supplier ki koi bhi payment kharcha nahi: bank ya wallet, advance ya jama. Sab Payment list mein dikhenge, aur advance "sirf jaankari" ki tarah.
- **Baaki har individual** (contractor, subcontractor, transporter, kiraye wala, consultant, govt, bank, staff, naye types):
  - Jo bhi payment diya, wahi kharcha hai: payment, advance, aur jama (security deposit, EMD, kiraye ka jama). Jis din diya, usi din.
  - Bill chahe zero ho ya kuch bhi.
  - Unka bill / "dena hai" sirf baaki ka hisaab hai.
- **Lender (party ya bank):**
  - Kharcha sirf woh byaaj hai jo diya gaya.
  - Mool ki wapsi kabhi kharcha nahi. Loan liya kabhi income nahi.
- **Wapas aaya paisa** (advance ya jama ki wapsi): usi din minus kharcha. Yeh Other Income nahi hai.
- **TDS:**
  - Contractor wagairah ki "Payment + Individual TDS" ki poori rakam kharcha hai (party ka hissa + govt ka hissa). TDS jama dobara nahi judta.
  - Salary ka TDS jo govt ko alag se jama hua, woh staff ka kharcha hai, kyunki woh salary ka hi hissa hai.
- **Payment ke do raaste:** bank ke liye Payment module, cash ke liye Wallet. Dono Payment list mein, Checking mein aur party ke ledger mein jaate hain.
- **Aaj jaisa rahega:** Daily Kharch, wallet ka category kharch, PC, P2 commission, BG charges, govt ki receipt se kati katautiyan, site transfer.
- **Udaharan (koi rakam do baar nahi):**
  - **Supplier:** challan ₹50,000, edit ke baad bill ₹52,000, payment ₹70,000 → kharcha ₹52,000. ₹18,000 advance sirf dikhega.
  - **Contractor:** bill ₹1,00,000; payment ₹99,000 + TDS ₹1,000 → kharcha ₹1,00,000.
  - **Staff:** advance ₹10,000 (usi din kharcha). Salary ₹30,000 bani; advance kata, ₹18,000 diya, ₹2,000 TDS govt ko → kul ₹30,000.
  - **Lender:** loan liya ₹5,00,000 (na kharcha, na income). Wapas diya ₹5,00,000 mool + ₹50,000 byaaj → kharcha sirf ₹50,000.
  - **Kiraya:** godam ka jama ₹1,00,000 (usi din kharcha, aur "Jama: wapas lena hai" mein). 2 saal baad wapas aaya → usi din −₹1,00,000.

### 2. Har type ka apna hisaab (model by model)

Har type ki entry uske apne form mein hoti hai. Saath mein yeh sab niyam har type par lagte hain:
- Har entry ka apna number hota hai, aur har entry Checking mein jaati hai. Checking ke niyam: maker aur checker alag, 30 second, pehla Reject → 2nd Opinion, final Rejected kahin nahi ginta.
- Edit karne par entry wajah aur itihaas ke saath wapas Checking mein jaati hai. Cancel bhi wajah ke saath hota hai. Delete kabhi nahi.
- Bill ban jaane ke baad us bill ki entry nahi badalti.
- Kharcha hamesha payment se ginta hai. Entry ya bill sirf baaki banata hai.

| # | Type | Entry kahan aur kaun-se fields | "Dena hai" (bill) kaise banta hai | Kharcha |
|---|---|---|---|---|
| M1 | **Supplier** (maal) | Challan: item × matra × rate, GST, transport charge, gaadi no, photo. Stock badhta hai | Challan → Convert to bill (poora ya hisson mein), Kai challan ek invoice. Seedha bill kabhi nahi | Challan / bill ki rakam |
| M2 | **Labour contractor, subcontractor** (kaam) | Labour Register: haazri (service × ginti × rate) aur kaam (service × matra × unit × rate). Deal (rate ya Fixed kist), Subcontract theka | Register se bill, Kist ka bill, Subcontract bill (aaj jaisa) | Har payment |
| M3 | **Transporter** (gaadi bhaada) | **Trip register:** tareekh, site, gaadi no, kahan se → kahan, kya maal, supplier challan no (agar supplier ka maal), unit (trip / ton / km / din / ghanta), matra × rate (har transporter ka rate list), katauti line (diesel humne diya, nuksaan) | **Trip se bill:** ek transporter ki kai trips tick karo → ek bill. Transporter ka bill no likha jaata hai | Har payment |
| M4 | **Kiraya** (machine, gaadi, shuttering, office, godam) | (a) **Kiraya register**, istemal ke hisaab se: tareekh, site, kya cheez, unit (ghanta / din / mahina), meter shuru-band (machine par), matra × rate, katauti line. (b) **Kiraya agreement**, fix mahina: party, site, kya cheez, mahine ki rakam, shuru ki tareekh, band ki tareekh | (a) Register se bill. (b) **Har mahine apne aap** ek "dena hai", agreement ki tareekh par; Edit button ke saath | Har payment, jama samet |
| M5 | **Consultant** (fees) | (a) **Fee entry:** tareekh, site, kaam / stage / visit, rakam, GST, TDS. (b) **Fee agreement**, fix mahina: mahine ki fees, shuru / band ki tareekh | (a) Fee entry khud hi bill hai. (b) Har mahine apne aap, Edit button ke saath | Har payment |
| M6 | **Govt** (sarkari dena) | **Govt demand:** tareekh, site, kis cheez ka (Royalty / Labour cess / Fees, License / Penalty / Stamp duty / EMD, Security / Doosra), demand ya challan no, rakam, aakhri tareekh | Demand khud hi bill hai | Har payment (EMD / security bhi) |
| M7 | **Staff** (salary) | Salary module: slip (bani, katautiyan, advance ki wapsi), advance form, wallet se staff ko | Salary slip | Salary jo di + advance + wallet se diya + salary ka TDS jama |
| M8 | **Lender** (party ya bank) | Loans module: loan liya (party ya bank), byaaj ka schedule, payment mein mool aur byaaj alag | Mool baaki + byaaj bana | Sirf diya hua byaaj |
| M9 | **Bank** | Bank loan → M8. BG charges, FD → FD/BG module (aaj jaisa) | Alag bill page nahi | BG charges, FD ka nuksaan (aaj jaisa); bank party ko koi payment ho to woh |
| M10 | **Naye types** (owner banaye) | Type banate waqt owner chunta hai ki yeh kis jaisa chalega: Kaam (M2), Trip (M3), Kiraya (M4), Fees (M5), Govt (M6). Phir usi ka form aur fields | Chune hue model jaisa | Har payment |

**Kuch zaroori baatein:**
- **Katauti line:** diesel ya maal humne diya aur unke bill se kata. Hamara diesel pehle hi kharcha mein gin chuka hai. Katauti se unka baaki kam hota hai, aur payment bhi kam hoti hai, isliye kharcha do baar nahi ginta.
- **Dohra bhaada:** trip par supplier challan no daala ho aur us challan mein pehle se transport charge ho, to entry par chetavani aayegi.
- **Govt ki katauti:** cess, royalty jaisi katauti receipt se pehle hi kati ho, to Govt demand form yaad dilayega, taaki wahi rakam dobara na likhi jaaye.
- **Apne aap banne wala mahina:**
  - Har mahine ka "dena hai" agreement ki shuru wali tareekh ko, poore mahine ka banta hai.
  - Edit button se us mahine ki rakam wajah ke saath badli ja sakti hai; woh wapas Checking mein jaata hai.
  - Agreement ki rakam aage ke mahino ke liye badli ja sakti hai, ya agreement band kiya ja sakta hai. Itihaas rehta hai.
  - Koi mahina do baar nahi banta. Kisi raat na bane, to agli baar bache hue mahine ban jaate hain.
- **Challan sirf Supplier ka banega.** Challan form mein party type sirf Supplier rahega.
- **Rate list:** cheez, service aur unit Masters → Services se aate hain, aur rate list har party ki alag hoti hai (aaj jaisa).

### 3. Payment ka prakar
- Non-supplier ki payment (Payment module ya Wallet) mein chunna hoga: **Payment / Advance / Jama (wapas milega)**. TDS wale prakar aaj jaise rahenge.
- Teeno prakar kharcha hain. Advance aur Jama apni alag list mein bhi dikhte hain, taaki pata rahe kitna wapas lena hai ya adjust hona hai.
- **Jama wapas aaya:** usi party ke ledger mein "Jama wapas" entry (bank mein paisa aaya). Woh Checking mein jaati hai, usi din minus kharcha hoti hai, aur "lena hai" se hat jaati hai.
- **Lender ko payment:** loan chunna aur mool / byaaj alag likhna zaroori hai (aaj bhi). Bina loan chune lender ko saadi payment nahi banegi.

### 4. Jama: wapas lena hai (Current Status aur Insights)
- **Card par ek line "Jama (wapas lena hai)",** sirf jaankari, Total Expense mein alag se nahi judti.
- **Drilldown:** har jama ki ek line: party, site, kis cheez ka (security, EMD, kiraye ka jama), kab diya, kitna wapas aaya, kitna baaki.
- **Saath mein, alag lines mein, aaj jaise ginte hain:** Retention (govt ke paas ruka) aur FD mein pada mool. Isse ek jagah dikh jaata hai ki kitna kahan se lena hai.
- **Insights mein bhi yahi:** type-wise aur party-wise.

### 5. Lender ka saaf hisaab
- **Loan liya:** Loans module mein har lender (party ya bank) ke saath juda rehta hai. Kabhi income nahi.
- **Ledger ke upar block:** Mool liya · Mool wapas · Mool baaki · Byaaj bana · Byaaj diya (= kharcha) · Byaaj baaki.
- **Insights ki lender report:** yahi block, aur saaf likha hoga "kharcha sirf byaaj".

### 6. Ledger aur dues ke rang
- **Unchecked entry laal dikhegi.**
- **Supplier ka bina-bill challan peela dikhega.** Yeh rang ledger, Dues & Advance Book, Total Party Dues aur Current Status ke drilldown mein hoga.
- Bina-bill challan supplier ke baaki mein judta hai.
- Bill banne par peeli line hat jaati hai aur bill ki line aati hai. Aadhe challan ka bill bana ho to baaki hissa peela rehta hai.
- Har jagah ek chhoti line samjhayegi: laal = unchecked, peela = challan jiska bill nahi bana. Final Rejected naam ke saath dikhega, ginti mein nahi.

### 7. Company aur site card
- **Tabs aur unke naam wahi rahenge.** Andar ki ginti badlegi:
  - **Bill Value:** supplier ka challan / bill.
  - **Advance to Supplier:** sirf jaankari.
  - **Non-supplier payments:** M2–M6, M9, M10 ki har payment, advance aur jama; staff advance; wallet se staff ko.
  - **Other cost:** Daily Kharch, wallet category, P2, BG, govt katautiyan, aur salary. Salary ab "jo bani" ki jagah "jo di" (TDS jama samet) ginegi.
  - **Byaaj:** diya hua byaaj.
  - **PC, Site transfer:** aaj jaisa.
  - **Total Expense:** upar sab ka jod.
  - **Supplier payment (sirf jaankari):** sirf Supplier type.
- **Nayi jaankari lines (jod mein nahi), tap karne par breakdown:**
  - Supplier ka baaki / advance
  - Salary baaki
  - Lender ka mool baaki aur byaaj baaki
  - Baaki individuals ka baaki, type-wise
  - Jama (wapas lena hai)

### 8. Insights aur reports (S–Z)
- **Concurrent Supplier:** sirf Supplier type.
- **Concurrent Party (Except Suppliers):** baaki har type (M2–M10).
- **S · P2:** apne niyam par rahega.
- **T · Opening balance:**
  - Supplier ka opening baaki purane bills hain; uski payment kharcha nahi. Supplier ka opening advance sirf jaankari.
  - Baaki types ka opening baaki jab chukaya jaaye, woh payment kharcha hai. Opening advance / jama (go-live se pehle diya) aaj ka kharcha nahi, par "lena hai" mein dikhega.
- **U · Ledger:** section 5 aur 6 jaisa.
- **V · Dues & Advance Book, Total Party Dues:** supplier mein bina-bill challan; lender ke mool aur byaaj alag column; Jama ka column; type-wise jod. Dues aur advance kabhi aapas mein nahi ghatenge.
- **W · Checking:** naye forms (trip, kiraya, fees, govt demand, apne aap bane mahine) Checking mein jaayenge. Wallet ka category kharch Checking Dashboard mein aayega, saare pending, sirf wahin se check hoga. Roznamcha Expense Review sirf dekhne ke liye rahega.
- **X · Card:** section 4 aur 7.
- **Y · Insights:** upar ke reports, lender block, Jama, aur naya tab Cumulative.
- **Z · Exports aur baaki screens:**
  - Excel / PDF, Universal Book, Expense reports, Site Trace, drilldowns, Android owner app aur Client portal, sab mein wahi number.
  - Purani P&L ginti (Site Performance, Profit Settings) bhi isi niyam par aayegi.
  - CA Book aaj jaisa rahega.

### 9. Cumulative real kharcha (sirf dikhane ke liye)
- **Cumulative = aaj ka kharcha + har non-supplier individual ka due.**
- **Due kaise nikalega:**
  - Har party ka alag nikalega, sirf jahan "dena hai" payment se zyada ho. Phir type-wise joda jaayega.
  - Staff: salary bani − di.
  - M2–M6, M10: bill / "dena hai" − payment.
  - Lender: sirf byaaj baaki. Mool baaki sirf jaankari ki line hai, jod mein nahi.
- **Supplier ka due nahi judega,** woh uske bill mein pehle se hai.
- **Advance aur jama ka lena-dena nahi.** Ek party ka advance doosri ka due kam nahi karega.
- **Drilldown:** aaj ka kharcha, phir har type ka kul due ek line mein. Misaal: "Staff: ₹48 lakh dena baaki".
- **Kahan dikhega:** site card, company card, Insights ka naya tab, aur company reports mein ek alag line. Kisi kharcha, profit, ledger ya export ke jod mein nahi judega.

## User flow
1. Owner yeh plan haan karta hai.
2. Har pocket se pehle Preview ke test data par Pehle / Baad dikhaya jaata hai: purana number, naya number, farq aur wajah. Naye form wale pockets mein form ka naksha (fields) bhi.
3. Pocket Preview mein banta hai aur jaancha jaata hai. Owner ko 2–4 line ka saar milta hai.
4. Agla pocket owner ke "aage badho" ke baad hi shuru hota hai. Ek pocket doosre ko nahi chhoota.
5. Live par sab tabhi jaata hai jab owner publish kare.

## UI/UX feel
- Aaj ki screens, tabs, button aur naam waise hi rahenge. Koi screen nahi hategi.
- **Naye form** aaj ke Labour Register jaise saaf aur chhote hain, aur phone par aaram se bhare ja sakte hain:
  - Pehle site aur party chuno; phir sirf usi type ke fields aate hain.
  - Rate list se rate apne aap aata hai.
  - Neeche jod dikhta hai.
- **Rang:** laal = unchecked, peela = bina-bill challan, halka grey = "sirf jaankari, jod mein nahi".
- **Lender block, Jama aur baaki ki lines** chhote saaf dabbe hain, card ke aaj ke roop mein.
- Saare shabd saral Hinglish mein.

## Implementation phases

### Phase 1 — MVP (ab banega): kharcha ka niyam har jagah (sirf ginti; koi naya form nahi)
Har pocket ek hi jagah ka niyam badalta hai, taaki card, Insights, Universal Book, expense reports, drilldowns aur Excel saath mein badlein.
1. **Supplier advance:** sirf jaankari, Total Expense se bahar (Preview ST7301 mein lagbhag ₹1,91,261 kam). — DONE Preview 2026-12-07 (iteration_422): ₹1,25,64,295.65 → ₹1,23,73,034.65.
2. **Supplier ka bina-bill challan:** baaki mein judega. Peela rang ledger, dues reports aur Current Status drilldown mein; unchecked entry laal. — DONE Preview 2026-12-07 (iteration_425).
3. **Contractor, subcontractor, bank, govt aur naye types:**
   - Har payment (bank aur wallet), advance samet, kharcha banegi.
   - "Payment + TDS" ki poori rakam ginegi.
   - Aaj yeh kahin nahi ginta; ST7301 mein ₹6,55,777 jud jaayega. — DONE Preview 2026-12-07 (iteration_426).
4. **Staff:**
   - Salary jo di + advance (wapsi minus) + wallet se diya + salary TDS jama, yeh sab kharcha.
   - "Salary bani" sirf baaki mein. — DONE Preview 2026-12-07 (iteration_427).
5. **Lender (party aur bank):**
   - Sirf diya hua byaaj kharcha. Mool ki wapsi kabhi nahi.
   - Lender ko bina loan chune saadi payment band.
   - Ledger aur Insights mein lender block.
   - DONE Preview 2026-12-07 (iteration_428): byaaj diya site ke Other cost ke andar (tab ke naam/jagah same); ST7301 Other cost ₹9,01,149.60 → ₹9,01,721.60 (+₹572); WA2606 Insights ₹50,405.01 → ₹49,983.75 = card.
6. **Milaan:** purani P&L ginti bhi isi niyam par. Har screen ka number ek-doosre se milaya jaayega.
   - DONE Preview 2026-12-07 (iteration_429): Site-wise P&L + Site Performance kharcha = card (ST7301 ₹1,34,61,873.27 → ₹87,72,533.62; WA2606 ₹47,269.01 → ₹49,983.75); purane reports ke shabd naye niyam par. Profit Settings ka screen hai hi nahi (route mounted nahi).

### Phase 2 — Har type ka apna hisaab + reports
Ek model = ek pocket, is kram mein:
1. **Payment ka prakar Payment / Advance / Jama;** "Jama wapas" entry; card aur Insights par "Jama (wapas lena hai)" drilldown ke saath.
   - DONE Preview 2026-12-08 (iteration_430 + fixes, 32/32): prakar Payment / Advance / Jama (Payment form + Wallet); "Jama wapas" entry (bank mein, Checking mein, usi din minus); card + site card + owner app line "Jama (wapas lena hai)" sirf jaankari, drill mein Retention aur FD mool alag; Insights #51 type-wise / party-wise. Purane numbers nahi badle (sirf naye TEST jama).
2. **Challan sirf Supplier;** Party Types mein har type ka "hisaab ka tareeka" (naye types ke liye chunaav).
   - DONE Preview 2026-12-08: naya challan sirf Supplier (API 409, form mein sirf Supplier; flag CHALLAN_SUPPLIER_ONLY_V27); Parties → "Hisaab ka tareeka" button: har type ka model (system fix; naya type Kaam / Trip / Kiraya / Fees / Govt chunta hai, purane naam se). Koi number nahi badla.
3. **Transporter:** Trip register → Trip se bill.
   - DONE Preview 2026-12-08 (iteration_431, 13/13 + fixes): Trip Register (sidebar) — gaadi, kahan se → kahan, maal, supplier challan no, transporter ki rate list se bhaada lines, katauti lines; Checking, Edit wajah ke saath, Cancel; Dohra bhaada chetavani; 'Trip se bill' (kai sites ki trips → har site ka apna bill, ek hi transporter bill no; katauti = bill discount); bill ke baad trip band. Bill sirf baaki, kharcha payment. Purane numbers nahi badle.
4. **Kiraya:** Kiraya register (istemal) aur Kiraya agreement (har mahine apne aap, Edit button).
   - 4a DONE Preview 2026-12-08 (iteration_432, 33/33 + fixes): Kiraya Register (sidebar) — machine / gaadi no, meter shuru-band ('Matra me bharo'), party ki rate list se istemal lines, katauti; Checking, Edit wajah ke saath, Cancel; 'Register se bill' (har site ka apna bill, ek hi party bill no). Trip aur Kiraya ab ek hi engine par (usage_register). Purane numbers nahi badle.
   - 4b DONE Preview 2026-12-08 (iteration_433, 14/14 + 33/33 regression + fixes): Kiraya Register → tab 'Agreement (har mahine)': party, site, kya cheez, mahine ki rakam + GST, shuru / band ki tareekh. Har mahine shuru wali tareekh (chhota mahina = aakhri din) ko poore mahine ka 'dena hai' apne aap (bill, Checking me); mahina kabhi do baar nahi (unique index); raat ka kaam (lender-statements cron ke saath) bache mahine banata hai. Mahine ka 'Edit' wajah ke saath (wapas Checking; payment judi ho to usse kam nahi); aage ki rakam badlo (itihaas rehta hai); band karo. Bill page se badlaav / adjustment band. Kharcha sirf payment par.
5. **Consultant:** Fee entry aur Fee agreement (har mahine apne aap, Edit button).
   - DONE Preview 2026-12-08 (iteration_434, 8/8 + 39/39 regression + fixes): Fee Register (sidebar) — fee entry (tareekh, site, consultant, kaam / stage / visit, rakam, GST, TDS %, unka bill no) khud hi bill (Checking me); Edit sirf yahin wajah ke saath; TDS sirf jaankari (payment par 'Payment + TDS' se katta hai), dues poora bill; tab 'Agreement (har mahine)' wahi engine. Bill page par 'Agreement / Fee entry' card + Edit source screen par; Checking ka Edit bhi wahin. Kharcha sirf payment.
6. **Govt:** Govt demand.
   - DONE Preview 2026-12-08 (iteration_435, 7/7 + 24/24 regression + fixes): Govt Demand (sidebar) — tareekh, site, govt vibhag, kis cheez ka (Royalty / Labour cess / Fees, License / Penalty / Stamp duty / EMD, Security / Doosra + detail), demand / challan no, rakam, aakhri tareekh; khud hi bill (Checking me); Edit sirf yahin wajah ke saath. Royalty / labour cess pehle se receipt (seigniorage / labour cess) me kata ho to peeli yaad-dihani ('Wahi rakam!' agar barabar); Rejected receipt nahi ginti. Kharcha sirf payment par (EMD / security bhi).
7. **Reports:**
   - Insights grouping: Supplier report mein sirf Supplier, baaki sab Except Suppliers mein.
   - Card par baaki ki lines.
   - Dues book mein lender ke mool / byaaj aur jama ke column.
   - DONE Preview 2026-12-08 (iteration_436, 9/9 HTTP + 45 regression + fixes): Insights ka Supplier report (Concurrent Supplier, Supplier aggregate, Site report) sirf Supplier type; Concurrent Party (Except Suppliers) mein baaki sab types (contractor, subcontractor, transporter, kiraya, consultant, govt...) apne naam se. Current Status company aur har site card par dashed 'Baaki · sirf jaankari · jod mein nahi' dabba: Supplier ka baaki / advance, Salary baaki, Lender mool + byaaj baaki, baaki individuals type-wise; tap par har individual. Dues & Advance Book (screen, PDF, Excel): 'Jama (lena hai)' column (Payment hua ka hissa) aur lender ke 'Mool baaki' / 'Byaaj baaki' column. Koi kharcha, Dues ya Advance ka number nahi badla (ST7301: Dues ₹1,06,14,292.42 / Advance ₹9,07,821 same; jama ₹134.50, mool ₹8,300, byaaj ₹1,000 = Total Party Dues).
8. **Wallet:** category kharch Checking Dashboard mein.
   - DONE Preview 2026-12-08 (iteration_437, 5/5 + 5/5 T1 + 42 regression): Checking Dashboard mein naya module 'Wallet kharch' — har pending wallet category kharch (purane bhi, 'Purani' cut nahi), reverse 'Wallet kharch reverse'; 30 sec, checkbox, 2nd Opinion, maker rule wahi; check / reject ka nishaan wallet ki line par bhi; final Reject par paisa wallet mein wapas (pehle jaisa). Party wala wallet kharch uski Payment se check hota hai (pehle jaisa). Roznamcha Expense Review ab sirf dekhne ke liye (check / reject button hate; 'Checking Dashboard' ka link; Reverse wahi). Purana check API 409. WA2606 Checking 297 → 318 (20 purane + naye TEST). Koi kharcha number nahi badla.

### Phase 3 — Cumulative real kharcha
- **Kahan:** Insights mein naya tab, company aur site card par ek line, company reports mein alag line.
- **Drilldown:** type-wise due.
- Sirf dikhane ke liye; kisi total mein nahi judega.
- DONE Preview 2026-12-08 (iteration_438 + fixes, iteration_439 all pass): company card aur har site card par 'Cumulative real kharcha · sirf jaankari' line (= kharcha + due), tap par type-wise due ('Staff: dena baaki ₹...'), lender mool sirf jaankari; card ki To tareekh aur Site Filter ke hisaab se. Insights mein naya tab 'Cumulative' (2 KPI). Current Status Excel mein alag line + column. ST7301: ₹91,34,591.12 + ₹77,60,304.40 = ₹1,68,94,895.52. Koi aur number nahi badla.

## Assumptions (jo faisle bina pooche liye gaye)
- **Advance ya jama wapas aaye** to usi din minus kharcha hai, Other Income nahi.
- **Salary ki doosri katautiyan** (jaise PF) tab kharcha hongi jab unki jama-payment ki entry hogi. Tab tak woh staff ke baaki mein nahi dikhti (aaj bhi nahi).
- **Bank ka alag bill page nahi banega:** bank loan Loans mein, BG / FD apne module mein.
- **Jama ke drilldown mein Retention aur FD** aaj ki ginti se hi alag lines mein dikhenge. Inki ginti nahi badlegi.
- **Apne aap banne wala mahina** agreement ki shuru wali tareekh ke din, poore mahine ka banega (aadhe mahine ka hisaab nahi). Farq ho to Edit button se.
- **Transporter ka bill** kai sites ki trips le sakta hai; har site ka hissa usi site ka baaki banta hai.
- **Fee entry aur Govt demand** khud hi bill hain (alag "bill banao" step nahi).
- **Aaj ke types ka model apne aap:** labour contractor aur subcontractor → Kaam, government → Govt, bank → Bank. Live ke owner-banaye types (transporter, consultant, rented) ko naam ke hisaab se Trip, Fees aur Kiraya diya jaayega; owner Party Types mein badal sakta hai.
- **Labour Register** aaj jaise chalta rahega. Contractor / subcontractor ka seedha bill band rahega.
- **Card ke tabs ke naam aur jagah nahi badlenge.** Sirf salary "di" se ginegi, aur advance to supplier sirf jaankari banega.
- **Payment reversal** minus mein ginega. Pending aur 2nd Opinion ginte hain; final Rejected kahin nahi (golden rule).
- Loan liya kabhi income nahi hai. Other Income ki list mein "loan" aaj bhi nahi hai.
- Preview mein Supplier ke alawa kisi ka challan nahi hai, isliye challan form Supplier tak seemit karne se koi purani entry nahi hilegi.
- **Frozen modules:** Salary, Loans, Labour Deals, Roznamcha, Bills / Payments entry, Ledgers page aur Company Report.
  - Inke andar ka niyam nahi badlega. Sirf kharcha ki ginti, rang, lender block, payment ka prakar, aur yeh roktein badlengi: challan sirf Supplier, aur lender ki saadi payment band.
  - Is plan par owner ki haan inhi badlaavon ki manzoori maani jaayegi.
- Naya niyam purane test data par bhi lagega. Asli entries 1 Jan 2027 se shuru hongi.
- Pehle / Baad ke number Preview test company ST7301 (wallet ke liye WA2606) par dikhaye jaayenge. Live par kuch nahi hoga jab tak owner publish na kare.
- Cumulative aur Jama sirf dikhane ke number hain.
- ElevenLabs voice entry, tez cache (Upstash Oregon) aur CEO login ke chhote-bade akshar wala sudhaar is plan ka hissa nahi hain.
- Pichhla audit: `/app/plan/plan_individual_audit_2026-12-07_done.md` aur `/app/memory/audit/individual/GUIDE_PHASE1.md`.
