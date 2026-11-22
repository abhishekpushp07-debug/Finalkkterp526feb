> Archive copy. Yeh owner ki manzoor ki hui 26-step guideline hai jo pehle `/app/plan/plan.md` thi. `plan.md` ab KPI / PC / Kharch report wale kaam ka plan hai. Is file ka koi step radd nahi hua hai.

# SitePe — Kaam ki Guideline: pehle bacha hua build, phir 12-stage audit, aakhir mein photos

SitePe construction company ka roz ka ERP hai: sites, challan, bill, payment, stock, salary, loan, FD/BG, checking aur reports.
Yeh guideline bache hue poore kaam ka kram 26 steps mein tay karti hai: pehle jo banna baaki hai (9 steps), phir poore system ka audit (12 stages), aur sabse aakhir mein photo system (5 steps).

## Who it's for

- **Owner:** masters banata hai, access deta hai, roz ki employee report aur control reports padhta hai, FD/BG par nishaan lagata hai, site inactive karta hai, aur is guideline ka har step manzoor karta hai.
- **Data-entry aur accounts staff:** challan, bill, payment, stock aur kharcha sirf owner ki banayi master lists se bharte hain.
- **Checker:** paisa ya stock hilane wali har entry check karta hai, sirf bill aur challan nahi.
- **Site staff aur storekeeper:** sirf apni site aur apne section dekhte hain.

## Core features and experience

### 1. Aaj ki haalat — har sawaal ka seedha jawab

Yeh yaad se nahi, app ka aaj ka code padh kar likha gaya hai.

| Jo poocha gaya | Aaj | Baaki |
|---|---|---|
| Challan aur bill par challan number aur vehicle number | **Nahi bana.** Challan form mein challan number likhne ki jagah nahi hai; system sirf apna number (jaise CH00012) deta hai. Vehicle No ek search box hai jo sirf Vehicle master mein dhoondhta hai; jo number master mein nahi hai, woh save hi nahi ho pata. GRN form mein bhi yahi box laga hai. Bill form mein na challan number ka khaana hai, na vehicle number ka. | Poora kaam (Step 1). |
| Unit, item category, item, supplier — sab ek doosre se jude | **Bana hai, par kram alag hai.** 19 Nov ko jo kram likha gaya tha (pehle category; unit banate waqt category poochho) usi par bana. Aaj: category pehle banti hai. Unit ka form "Kin item categories mein?" poochta hai aur bina category ke unit save nahi hota. Category ke form mein units nahi dikhte. Item ka form sirf category poochta hai (unit nahi) aur owner ki apni categories hi dikhata hai. Party ka form item categories poochta hai, har party type ke liye. Nayi company mein system koi unit, category, item ya party nahi daalta. | Owner ka naya kram: pehle units, phir category ke form mein units par tick. Purani Mappings screen apne purane address par ab bhi khulti hai (uska server wala hissa band ho chuka hai). Har screen ki jaanch ki kahin fixed list to nahi bachi. |
| Item form mein "pehle se bhari" category aur unit | 19 Nov ko live par yahi mila tha: purane version ke item form mein fixed lists thi, item save nahi hota tha, aur naya unit ya category ek minute tak purani list hi dikhata tha. Aaj ke version ke item form mein koi fixed list nahi hai. Owner ka note: deploy shayad reh gaya tha. Live ab deploy ho chuka hai. | Step 2 ka pehla kaam: live company par dobara dekhna. Live par do companies hain: EG9032 (jisme owner ka unit KG aur category IRON save hain) aur khaali KK5528. |
| Company employee tracking | **Bana hai.** Employee Tracking screen: roz ka kaam ka samay (3 minute se zyada bina click ya typing ka gap nahi ginta), kis screen par kitna samay, kisne kya check kiya, din 7 ghante se kam ho to laal alert (Sunday ko nahi), Excel/PDF. Employee sirf apna samay dekhta hai. Owner aur CEO track nahi hote. | Apne aap banne wali roz ki report aur main section ke hisaab se jod (agli line). |
| Roz ki report: kaun, kitne ghante, kis main section par, minute mein | **Nahi bani.** Samay alag-alag screen ke hisaab se dikhta hai, aur tabhi jab koi screen khole. | Poora kaam (Step 6). |
| P2 aur baaki har asli entry Checking mein | **Nahi bana.** Checking screen par bill, challan, payment, expense aur govt receipt aate hain. Daily Kharch ki alag review screen hai. FD, BG aur FD ke paise ki movement par "unchecked" ka nishaan lagta hai, par woh Checking screen par nahi aate. | P2, salary, advance, loan, FD, BG, other income, transfer, stock entries aur baaki (Step 4). |
| Button: Ongoing FD / FD to be broken / Ongoing BG / BG to be broken | **Nahi bana.** Chalti FD ya BG par "todni hai" ka nishaan lagane ki jagah nahi hai. FD poori nikalne par Matured ya Broken ho jati hai; BG Active ya Closed. | Poora kaam (Step 5). |
| BG se FD, BG se site, FD se BG, FD seedha site | **Bana hai.** Har FD ek site ki hai. Har BG ek site ki hai. BG usi bank ki FD se jud sakti hai, roki gayi rakam ke saath; FD apni BGs, roki aur khuli rakam dikhati hai. Bina BG ki FD aur bina FD ki BG, dono chalti hain. | Dhaancha poora hai. Step 5 mein saaf dikhana aur dobara jaanch. |
| Site active / inactive | **Aadha bana, phir ruka.** Bana: Inactive Sites screen (sirf owner); jaanch → wajah aur site ka naam type karna → "Pehle = Baad" saboot (16 reports ka har number aur site ki har entry ka fingerprint; ek bhi number hile to site apne aap wapas); site statement (Excel); itihaas. Owner ke niyam se inactive site par entry khuli rehti hai, sirf nayi photo band hoti hai. | Teen baatein jinka pass hua test darj nahi hai (Step 8). Nahi bana: photo delete, archive, subah ka email, report se checking, 1800 din ka niyam. |
| Role system | **Bana hai, aur jab bana tab gehrai se test hua.** Access control screen (owner / Super Admin): role banta hai har feature ke kaam par tick karke; ek aadmi ko kai role aur upar se alag permission mil sakti hai; sites har aadmi ke liye alag; lagbhag 650 server requests aur 1,600 se zyada buttons ek-ek permission se bandhe hain; badlaav aadmi ke agle click par lagu. | Baad mein judi screens par role-wise jaanch dobara nahi hui. Screen ek lamba technical ped hai: section wala seedha view nahi, "kiske paas kya hai" ki table nahi. Ek doosre par tiki permissions saath nahi milti (jis storekeeper ko GRN banane ka haq tha, woh supplier list nahi khol paya). |
| Photo upload | **Paanch entry par bana hai:** Bill, Challan, Payment, Expense, Daily Kharch. Ek entry par 30 photo tak, har ek 15 MB tak, party + site + tareekh ke tag ke saath. Abhi built-in storage par chalta hai; Supabase ki keys set nahi hain. Supabase wala hissa sirf save karna aur padhna jaanta hai. | Asli delete, private link, do shelf, baaki entry types (Phase 3). Supabase isliye zaroori hai ki built-in storage se file kabhi mit'ti nahi. |

### 2. Pichhle sessions mein kya bana aur kahan milega

| Kya bana | Kahan |
|---|---|
| "Category jodo": jis party par item category nahi, wahan notice aur button; save band | New Bill / Challan / GRN / Expense / Daily Kharch |
| Har item, supplier, party aur unit list mein search aur "Naya jodo" | In sab forms mein list kholte hi |
| Pichhla rate, Rate ke neeche chhote grey mein; kabhi apne aap nahi bharta | Bill / Challan / GRN, party aur item chunne ke baad |
| Pehle party ya pehle category, kisi bhi kram mein | Bill / Challan / GRN / Expense / Daily Kharch ka "Item Category" khaana |
| Employee tracking aur laal alert | Employee Tracking screen |
| Budget: mahine ka, date range, Special Expense | Budget screen, teen tab |
| KPI aur Insights popups mein Excel/PDF aur date range; bade drill-down | Dashboard cards aur Company Insights |
| Work Programme BOQ aur Material Estimation master lists par | Work Programme |
| 16 Control & Audit reports aur Control Desk | Reports → Control & Audit |

### 3. Challan aur Bill par challan number aur vehicle number

**Challan form**

- **Company Challan No** (zaroori): supplier ke kaagaz ke challan par likha number. Seedha type hota hai; akshar, ank, "/" aur "-" sab chalte hain. Iske bina challan save nahi hota.
- **System Challan No:** system ka apna number (jaise CH00012). Aaj ki tarah khud banta hai aur badla nahi ja sakta.
- **Vehicle No** (optional): seedha typing ka khaana. Koi search ya list nahi khulti. Jo likha, woh capital akshar mein save hota hai. Khaali bhi chalta hai.
- Usi party ka wahi Company Challan No pehle se kisi challan par ho to save se pehle chetavni aati hai, pehle wale challan ki tareekh, System Challan No aur rakam ke saath. Do button: "Wapas" aur "Phir bhi save karo".

**Bill form**

- Naya hissa **Challans**. Har line mein Company Challan No aur Vehicle No. "Challan jodo" se jitni chahe lines; line hatayi bhi ja sakti hai.
- Vehicle No har line par optional hai (kabhi gaadi hoti hai, kabhi nahi). Jo line jodi gayi, uska challan number zaroori hai.
- Poora hissa optional hai, kyunki labour bill ya staff claim jaise bill mein challan hota hi nahi.
- Challan se bana bill ("Convert to bill"): us challan ka Company Challan No, System Challan No aur Vehicle No bill par apne aap aa jate hain aur bill par badle nahi jate.
- Do chetavniyan, dono mein "Wapas" aur "Phir bhi save karo":
  - Yahi challan number is party ke kisi doosre bill par pehle se likha hai (ek challan ka bill do baar na ban jaye).
  - Seedhe bill par likha number is party ke aise challan se milta hai jo system mein pehle se darj hai. Tab sandesh kehta hai ki usi challan se "Convert to bill" kiya jaye, kyunki seedha bill wahi maal stock mein dobara chadha deta hai.

**Dono number kahan dikhte hain**

- Challan list, challan ka page, bill list, bill ka page, "Convert to bill" ki khidki aur Checking ki khidki (checker kaagaz ki photo se number mila sake).
- Har report, ledger aur Excel / PDF / CSV jahan aaj challan number aata hai: wahan ab do column, System Challan No aur Company Challan No. Jahan vehicle number aata hai, wahan woh bhi.
- Bill wali reports aur export mein us bill ke saare challan number aur vehicle number.
- Challan list aur Bill list mein Company Challan No ya Vehicle No likh kar entry dhoondhi ja sakti hai.

**Jo nahi badalta:** kisi challan ya bill ki rakam, stock, ledger, checking ka niyam ya report ka koi total. Yeh sirf jaankari ke khaane hain.

### 4. Masters, owner ke kram mein

1. **Pehle Units.** Unit sirf naam, symbol aur type se save hota hai. Category nahi poochi jati.
2. **Phir Item Categories.** Category ke form mein: naam, Material / Service, aur owner ki saari units ki list search aur tick ke saath. Usi form mein "Naya unit jodo" button. Yahin tick karna hi mapping hai.
3. **Items.** Item form sirf owner ki categories dikhata hai. Unit ka khaana nahi hai; form dikhata hai ki is category se item ko kaun-si units milengi.
4. **Supplier aur baaki parties.** Party form owner ki list se item categories poochta hai, har party type ke liye.
5. Link dono taraf se badla ja sakta hai: unit ke form mein dikhta hai ki kaun-si categories use istemal karti hain.
6. Ek second pehle save hua master har form mein turant dikhta hai.
7. Purani Mappings screen (item-to-unit, rates) aur uska link data hat jata hai. Unit sirf category se aati hai.
8. Khaali list khud batati hai ki pehle kaun-sa master banana hai, aur wahan le jati hai.

### 5. Ek hi global list har jagah

Item, unit, item category aur supplier/party har screen par usi ek master list se chune jate hain: challan, bill, GRN, payment, receipt, expense, Daily Kharch, stock (consumption, transfer, adjustment, count), site transfer, P2, Work Programme, opening balance, market rates aur har report ka filter. Koi screen apni alag fixed list nahi rakhti aur haath se likha naam nahi leti. Purani entries apna save kiya hua naam rakhti hain. Challan number aur vehicle number master nahi hain; woh hamesha type kiye jate hain.

### 6. Har entry Checking mein

- Paisa ya stock hilane wali har entry Checking mein jati hai: P2 deal aur collection, salary slip aur salary payment, staff advance, loan (drawdown, repayment, rate change), FD (nayi, close), BG (nayi, close, charge), other income, other expense, site transfer, stock entries (GRN, consumption, transfer, adjustment, stock count), vehicle fuel, wallet top-up aur transfer, opening balance. Master records isme nahi aate.
- Niyam wahi jo aaj hain: poori detail aur photo, 30 second dekhna, tick, phir Pass / Reject (wajah) / Flag for senior (wajah). Ek-ek karke; "sab pass" button nahi.
- Checking mein har entry type ka filter aur ginti. Check hui entry badli jaye to wapas unchecked.
- Employee Tracking ka "kisne kya check kiya" aur Control & Audit reports (Unchecked, Checking Summary, Approval Workflow) mein naye types bhi aate hain.

### 7. FD aur BG: Ongoing / To be broken

- Har chalti FD aur har chalti BG par do-position ka switch: **Ongoing** ya **To be broken**, saath mein tay tareekh aur note (dono optional).
- List ke upar chaar button: Ongoing FD, FD to be broken, Ongoing BG, BG to be broken; har ek par ginti aur rakam. Yahi bantwara FD/BG reports, dashboard cards aur unke popups mein.
- Switch se koi paisa nahi hilta. Todna aaj wale Close step se hi hota hai (mili rakam, byaaj, nuksaan); uske baad record dono lists se nikal jata hai.
- "To be broken" wali FD agar kisi chalti BG ke peeche lagi hai, to us BG ke naam ke saath chetavni dikhti hai.
- Har FD par: site, bank, uski BGs, roki aur khuli rakam. Har BG par: site aur uski FD, ya "FD nahi: seedhi".

### 8. Roz ki employee report

- Har screen ek main section mein ginti hai: Dashboard, Challans, Bills, Payments, Receipts & Income, Expenses & Daily Kharch, Stock & Transfers, Salary & Advances, Loans, FD & BG, P2, Checking, Reports & Insights, Work Programme, Budget, Masters, Settings & Access.
- Har din ki ek report: har employee ka pehli baar dikhna, aakhri baar dikhna, kul kaam ka samay, har main section par minute (sabse zyada upar), kitni entries check ki, aur 7 ghante se kam ho to laal.
- Kisi din ki report agli subah taiyar milti hai, bina kisi ke screen khole, aur tareekh se hamesha khulti hai. Hafte aur mahine ke view mein sections jud jate hain.
- Section par tap karne se aaj wali screen-wise detail khulti hai. Excel aur PDF aaj ki tarah.

### 9. Section ke hisaab se access

- Access control screen par **Section access** view: employee chuno; har main section ki ek line (wahi naam jo tracking mein); View / Add / Edit / Check / Export par tick; phir sites (ek, kai ya sab); Save.
- Role in ticks ka naam diya hua set hai. Ek aadmi ko ek role, kai role, aur upar se alag tick mil sakte hain.
- **Kiske paas kya hai:** employees aur sections ki ek table, export ke saath.
- Ek doosre par tiki permissions saath jati hain: jise challan, GRN ya bill banane ka haq hai, use uske liye zaroori party, item aur unit list khud khulti hai.
- Naye employee ko approve karte waqt usi screen par role aur sites pooche jate hain.
- "Advanced" se aaj wala detail ped jyon-ka-tyon khulta hai.

### 10. Inactive sites, dobara shuru

Inactive sites aur photos ka pehle manzoor hua plan `plan_site_inactive_photos.md` mein rakha hai. Do baatein badli hain: uska "sirf purana hisaab" wala taala lagu nahi hai (owner ke baad ke niyam se inactive site par entry khuli rehti hai, sirf nayi photo band), aur photos, archive aur subah ka email ab aakhri phase mein hain.

- "Pehle = Baad" saboot ko jaan-boojh kar ek number hila kar parkha jayega. Pehle yeh do "locked" jawab mila kar galat pass ho sakta tha; code mein ab rok hai (koi report na padhi ja sake to badlaav hota hi nahi), par uska pass hua test darj nahi hai.
- Site ka status badalne ka purana doosra raasta band. Ek hi darwaza.
- "Inactive sites" segment bachi hui site-wise reports mein. Har report mein: Active ka jod + Inactive ka jod = Company total.
- "Make inactive" tab tak band jab tak ek bhari test site ko inactive karke har report, dashboard, ledger aur export pehle aur baad mein milaya na ja chuka ho.
- Approval Workflow report par "Check" button, 30-second ghadi ke saath, Checking ke sab entry types ke liye.
- Inactive Parties report: party 1800 din baad inactive gini jati hai.
- Inactive site ki photos ko haath nahi lagta aur koi ulti ginti shuru nahi hoti, jab tak photo phase na aaye.

### 11. Har step ke niyam

1. Ek baar mein ek step, neeche ke kram mein. Agla step tabhi shuru jab chalu step pass ho.
2. "Ho gaya" ka matlab: poori journey shuru se aakhir tak asli user ki tarah chalayi gayi — har button, desktop aur mobile par, owner aur seemit role dono se, aur numbers apni source entries se milaye gaye. Ek screen par ek nazar ko test nahi maana jata.
3. Jo step aadha saabit hua, woh "aadha" hi likha jata hai, saath mein kya saabit nahi hua.
4. Test entries sirf test companies mein, aur baad mein hatayi jati hain. Owner ki live company mein test entry kabhi nahi.
5. System khud kabhi unit, category, item ya party nahi daalta.
6. Owner ki haan ke bina na kuch purana mit'ta hai, na koi protected formula (Current Status, Company Report, Insights, stock) badalta hai.
7. Kaam preview mein hota hai. Live par tabhi jata hai jab owner kahe. Koi bhi problem aaye to pehle yeh tay hota hai ki woh preview par hai ya live par.
8. Har step ke ant mein chhota seedha note: kya bana, kahan hai, kya jaancha, kya khula hai.

## User flow

**A. Challan bharna**
1. New Challan → tareekh, site, party.
2. Company Challan No type karo (zaroori) → Vehicle No type karo, ya khaali chhodo.
3. Items → Submit → System Challan No ban jata hai; list mein dono number dikhte hain.

**B. Bill mein challan likhna**
1. New Bill → party → "Challans" mein pehla challan number aur, ho to, vehicle number.
2. "Challan jodo" → agla challan; jitne chahiye.
3. Save → bill ke page, Checking aur reports mein saare challan number aur vehicle number.

**C. Nayi company, masters**
1. Data Masters → Units → units jodo.
2. Data Masters → Item Categories → naam, Material ya Service, units par tick → Save.
3. Items Master → New Item → category → naam → Save.
4. Parties → New Party → type → item categories par tick → Save.

**D. Entry**
1. New Bill → party ya item category, jo pehle chaho.
2. Lines mein sirf us party ke items aur us category ki units. Rate ke neeche pichhla rate.
3. Save → entry Checking mein dikhti hai.

**E. P2 collection (ya koi naya type) check karna**
1. Checking → filter "P2".
2. Kholo → 30 second → tick → Pass / Reject / Flag.

**F. FD todni hai**
1. FD screen → FD ka switch "To be broken" → tay tareekh.
2. "FD to be broken" button par woh ginti aur rakam ke saath.
3. Us din: Close → mili rakam, byaaj → dono lists se bahar.

**G. Roz ki employee report**
1. Employee Tracking → Daily report → kal ki report pehle se bani hai.
2. Har employee: kul samay, section-wise minute, 7 ghante se kam to laal.
3. Section par tap → screens; export.

**H. Access dena**
1. Access control → employee → role ya sections par tick → sites → Save.
2. "Kiske paas kya hai" mein poori team.

**I. Site inactive**
1. Inactive Sites → Make inactive → jaanch → wajah → confirm.
2. "Pehle = Baad" card hara → site har report ke Inactive segment mein.

## UI/UX feel

- SitePe ka aaj ka roop: shaant cards, saaf numbers; laal aur amber sirf asli alert ke liye.
- Har jagah ek hi shabd: tracking, access aur reports mein section ke wahi naam.
- Har master list pehle search ke saath khulti hai aur aakhir mein "Naya jodo".
- Challan number aur vehicle number seedhe typing ke khaane hain; un par koi list nahi khulti.
- Company Challan No aur System Challan No hamesha saath-saath, usi kram mein. Company Challan No ke neeche chhoti line: "Supplier ke kaagaz par likha number".
- Jo form kisi master par tika hai, woh master khaali hone par batata hai kya karna hai aur wahan ka link deta hai.
- "To be broken" amber; "Ongoing" hara; band grey.
- Roz ki report phone par upar se neeche padhi jati hai: naam, kul samay, section ki pattiyan, laal line.
- Section access ticks ki seedhi grid hai. Technical ped "Advanced" ke peeche rehta hai.
- Sab kuch phone ki chaudai par poora chalta hai; bill ki challan lines phone par ek ke neeche ek aati hain.

## Implementation phases

### Phase 1 — Bacha hua build (abhi banega): Step 1–9

**Step 1. Challan aur bill: challan number aur vehicle number**
- Kaam: section 3 poora. Saath mein har us jagah ki list jahan challan number ya vehicle number dikhta ya export hota hai.
- Ummeed: Company Challan No ke bina challan save nahi hota; uske saath save hota hai aur dono number list, page, Checking, reports aur export mein dikhte hain. Vehicle ke khaane mein koi bhi number seedha type hokar save hota hai (jo Vehicle master mein nahi hai, woh bhi), aur khaali bhi chalta hai. Bill par teen challan lines (do vehicle ke saath, ek bina) save hokar har jagah waise hi dikhti hain. Challan se bana bill us challan ke dono number aur vehicle khud dikhata hai. Teenon chetavniyan sahi mauke par aati hain. Kisi challan ya bill ki rakam, stock, ledger ya report total mein pehle aur baad ka koi farq nahi. Purane challan aur bill pehle ki tarah khulte hain.

**Step 2. Masters, owner ke kram mein**
- Kaam: section 4 poora. Sabse pehle live company khol kar pakka karna ki item form sirf owner ki categories dikhata hai; live aur preview mein farq ho to pehle wahi suljhega. Standard units aur categories bharne wala purana tool hamesha ke liye band.
- Ummeed: khaali company mein units → categories (unit ticks ke saath) → items → parties isi kram mein bina atke ban jate hain. Kuch bhi pehle se bhara nahi. Naya master har form mein turant. Mappings screen nahi.

**Step 3. Ek hi global list har jagah**
- Kaam: har woh screen jahan item, unit, item category ya party chuni ya likhi jati hai, uski list; har ek ko master list par lana, search aur "Naya jodo" ke saath; haath se likhe naam aur fixed lists hatana.
- Ummeed: aisi sab screens ki likhi hui list, har ek par "master list: haan". Master mein joda gaya item, unit, category ya party in sab par turant chuna ja sakta hai.

**Step 4. Har entry Checking mein**
- Kaam: section 6 poora; har entry type ka apna detail view aur apni check permission.
- Ummeed: har type ki ek save hui entry Checking mein aati hai, pass, reject aur flag hoti hai, aur "kisne kya check kiya" mein dikhti hai. Checking ki ginti = Control & Audit reports ki ginti.

**Step 5. FD aur BG: Ongoing / To be broken**
- Kaam: section 7 poora.
- Ummeed: chaaron button ki ginti aur rakam ka jod = sab chalti FD aur BG. Switch se koi balance, ledger ya report total nahi badalta. Close karne par record dono lists se hat jata hai. FD–site, BG–site aur BG–FD ke link dono taraf se sahi padhe jate hain.

**Step 6. Roz ki employee report**
- Kaam: section 8 poora.
- Ummeed: test employee teen sections mein tay minute kaam kare to report mein wahi minute (ek minute ke andar) aur kul = unka jod. Kal ki report bina screen khole maujood. Chhota din laal; Sunday nahi.

**Step 7. Section-wise access, dobara parkha hua**
- Kaam: section 9 poora; phir har role se har section par poori jaanch, haal mein judi screens samet.
- Ummeed: har test role (data entry, storekeeper, accountant, checker, site in-charge) ke liye: jo section mila woh khulta aur chalta hai; baaki menu mein nahi dikhte, seedhe link se nahi khulte aur server bhi mana karta hai; site ki had list, report aur export teenon mein tikti hai; "Kiske paas kya hai" asli bartaav se milta hai.

**Step 8. Inactive sites, dobara shuru (photos ke bina)**
- Kaam: section 10 poora.
- Ummeed: number jaan-boojh kar hilane par saboot fail hota hai, aur sab barabar hone par hi pass. Site status badalne ka ek hi raasta. Har site-wise report mein Active + Inactive = Company total. "Make inactive" bhari-site milaan pass hone ke baad hi khulta hai.

**Step 9. Phase ka samapan**
- Kaam: khaali company se ek poori journey: masters → challan → bill → payment → checking → reports → roz ki report → access. Jo bhi khula hai uski list.
- Ummeed: poori journey desktop aur mobile par pass. Phase 1 owner ke kehne par live jaane ko taiyar.

### Phase 2 — 12 stage ka audit (Phase 1 ke baad): Step 10–21

Har stage ek hi tarah chalti hai: jaanch → har kami ka darja (Critical / High / Medium / Low) → Critical aur High usi stage mein theek karke dobara jaanch → Medium aur Low owner ke faisle ke liye list mein → ek panne ki seedhi report (kya dekha, kya mila, kya theek hua, kya khula hai, saboot).

**Step 10. Architecture aur poori ginti.** Har screen, server request, data collection aur background kaam, aur unka aapsi jod. Dohraav aur bachi-khuchi cheezein (ek kaam ke do raaste, purane report pages, live par khulne wale test tools). Ummeed: system ka ek naksha; har bachi-khuchi cheez par "rakho / hatao".

**Step 11. Database.** Har collection: fields, zaroori values, indexes, duplicate, lawaris rows, companies ka alagaav, number series, badhne ki raftaar. Ummeed: koi entry aisi party, site, item ya bank ki taraf ishara nahi karti jo hai hi nahi; duplicate number nahi; jode ya hataye gaye indexes ki list, wajah ke saath.

**Step 12. Save ki suraksha aur paise ki sachchai.** Double click, double save, ek entry par do log, beech mein fail hua save, locks, retry. Har entry family ke liye: source entries = ledger = reports. Ummeed: kisi bhi aazmaye case mein duplicate ya aadhi save entry nahi; har family paise tak milti hai, ya farq line-dar-line likha hai.

**Step 13. APIs.** Har server request: input ki jaanch, saaf error, permission, company aur site ki had, page limit, ek jaise jawab, bina kaam ki requests. Ummeed: sab requests ki table, har ek par pass ya kami; koi request doosri company ya doosri site ka data nahi deti.

**Step 14. API ki raftaar.** Har request thandi aur garam haalat mein, chhote aur bahut bade data par naapi jati hai. Ummeed: har tarah ki screen ke liye tay samay; sabse dheemi 20 theek ya wajah ke saath; pehle aur baad ke number.

**Step 15. Caches.** Har cache: kya rakhta hai, kitni der, kya use saaf karta hai. Ummeed: kisi bhi save ke baad save karne wale ko aur baaki sab ko taaza number; koi purani master list ya report nahi; har cache apne niyam ke saath list mein.

**Step 16. Redis aur ek se zyada server.** Aaj Redis nahi hai: har cache ek server ke andar rehta hai. App ko do ya zyada copy mein chala kar purana data, khoye lock aur dohre kaam dekhe jate hain. Ummeed: saboot ki sajha cache chahiye ya nahi. Chahiye to kharch ke saath prastav, faisla owner ka; nahi to uska saboot.

**Step 17. Backend code.** Mara hua code, dohra logic, error sambhalna, logs, background kaam, purani libraries. Ummeed: mara aur dohra code hataya ya list mein; har background kaam ka maalik, samay aur fail hone par alert.

**Step 18. Screens aur frontend code.** Har screen: loading, khaali aur error haalat, form ki jaanch, phone ki chaudai, dheema network, download ka size, ek jaisi lists aur buttons. Ummeed: screen-dar-screen table, pass ya kami; koi khaali screen nahi, koi chup-chaap fail nahi.

**Step 19. Security aur access.** Login, session, koshish ki had, role todne ki koshish, companies ka alagaav, file access, secrets. Aaj login sirf company code aur phone number se hota hai; password ya OTP nahi. Is stage mein uska khatra aur vikalp saamne rakhe jate hain. Ummeed: kisi aazmaye hamle mein sendh nahi; login ke vikalp owner ke saamne.

**Step 20. Reports aur numbers.** Har report, KPI aur Insight: number = uski source entries ka jod; screen = export; date range aur Excel/PDF sab par; drill-down sahi entries kholta hai. Ummeed: report-dar-report table, pass ya line-dar-line farq; jahan export ya date range nahi, wahan joda gaya.

**Step 21. Load, bharosa, backup aur aakhri certificate.** 2,000 ek saath users pehli naapi hui had; lambi daud; kaam ke beech restart; backup lekar rehearsal mein wapas laana. Phir har module ki poori judi hui journey har role se ek baar aur. Ummeed: naapi hui capacity, had ke saath; restore jo har entry wapas laye; ek aakhri audit report: kya theek hua, kya khula hai, kya certified hai aur kya nahi.

### Phase 3 — Photo system (sabse aakhir mein): Step 22–26

Har niyam ki detail `plan_site_inactive_photos.md` mein hai.

**Step 22. Owner ka Supabase storage jodna.** Do private shelf (working, archive). Owner secure card mein do cheezein daalta hai: Project URL aur server wali secret key. Ummeed: ek test file par upload, 2-minute ke private link se dekhna, aur hamesha ke liye delete — teenon saabit; kuch bhi public nahi.

**Step 23. Ek photo register aur shifting.** Teenon peedhi ki attachments ek register mein; har maujooda photo Supabase mein copy, fingerprint milaan, phir pointer badalna; photo seedhe storage se khulti hai. Ummeed: ginti aur size pehle = baad; koi photo gum nahi; koi tooti tile nahi.

**Step 24. Har entry type par photo.** Camera ya files se, Checking mein aane wale har entry type par, party + site + tareekh ke tag ke saath; checker unhe checking ki khidki mein dekhta hai. Ummeed: har entry type desktop aur phone par photo leta, dikhata aur hatata hai.

**Step 25. Inactive site ki photos: 7 din, phir delete.** Ulti ginti, Restore, Stop, har jagah se delete, note tile, "Pehle = Baad" card, delete certificate. Ummeed: test site par poori rehearsal: inactive → 7 din → har jagah se gayab → entries jyon-ki-tyon. Button uske pass hone par hi khulta hai.

**Step 26. 120-din archive, storage patti, subah ka Control email.** Raat ko archive shelf par move, maangne par kholna, site-wise storage patti; subah 7:00 IST ka email, zyada se zyada 3 confirm kiye pate, control numbers, photo ki ulti ginti aur pichhle din ka employee saar. Ummeed: move hui photo archive se khulti hai; fail hua move photo ko wahin chhodta hai; email roz aata hai, aur alert na ho tab bhi batata hai.

## Assumptions

1. Kram: build, phir audit, phir photos. 26 steps = 9 + 12 + 5. Abhi sirf Step 1–9 banenge. Challan aur bill wala kaam sabse naya hai, isliye Step 1 hai.
2. "Company Challan No" supplier ke kaagaz ka number hai aur "System Challan No" system ka; dono naam owner ke shabdon se liye gaye hain.
3. Company Challan No challan form ke har save par zaroori hai, naya ho ya edit. Jo purane challan bina number ke hain, woh "—" ke saath dikhte hain. Jis challan ka bill ban chuka hai woh aaj bhi edit nahi hota, isliye us par number baad mein nahi judta.
4. System ke khud banaye challan (site-to-site transfer) par Company Challan No nahi maanga jata.
5. Bill par "Challans" hissa har bill type mein dikhta hai aur optional hai. Challan se bane bill par sirf usi challan ki line rehti hai.
6. Teenon chetavniyan (wahi number doosre challan par; wahi number doosre bill par; seedhe bill par aisa number jo system ke challan se milta hai) maangi nahi gayi thin. Yeh sirf chetavni hain, rok nahi.
7. Aaj system ke ek challan se uska apna bill banta hai. System mein darj kai challan ko ek hi bill mein badalna is guideline mein nahi hai. Aise bill par chetavni aati hai, kyunki seedha bill wahi maal stock mein dobara chadhata hai.
8. Vehicle No sirf likha hua text hai: capital akshar, format ki koi jaanch nahi, Vehicle master ya fuel se koi rishta nahi. GRN form ka vehicle khaana bhi isi tarah typing wala ho jata hai (wahi box hai). GRN par challan number ka khaana nahi judta.
9. Challan list aur Bill list mein number se dhoondhna ek chhota jod hai jo maanga nahi gaya tha.
10. Bills aur Challans protected module hain. Step 1 mein sirf jaankari ke yeh khaane judte hain. Save hui entry par in numbers ko badalna aaj ke edit niyam se hi hota hai (wajah, phir dobara checking).
11. Category par kam se kam ek unit tick zaroori hai; "Naya unit jodo" usi form mein hai taaki koi atke nahi. Jo categories pehle se bina unit ki hain woh rehti hain, amber "unit nahi" nishaan ke saath.
12. Unit bina category ke ban sakta hai; jab tak koi category use tick na kare, woh kahin chunne ko nahi aata. Ek unit kai categories mein; ek item ek category mein; ek party kai categories mein.
13. Koi maujooda unit, category, item ya party na mit'ti hai na chhupti hai. Sirf purani Mappings screen aur uska link data jata hai, jaisa owner pehle tay kar chuka hai.
14. Masters ke teen purane sawaal surakshit raaste se tay maane gaye: live aur preview dono dekhe jayenge; kuch delete nahi hoga; category par unit zaroori hai.
15. Checking mein section 6 ki har entry type aati hai. Naye types ki jo entries chalu hone ke din se pehle ki hain, woh "Purani: check nahi hui" ke nishaan ke saath rehti hain aur pending line mein tabhi aati hain jab woh filter khola jaye.
16. Report se checking sab Checking types par chalti hai (pehle plan mein paanch thi).
17. "To be broken" sirf ek iraade ka nishaan hai; owner ya FD/BG edit ka haq rakhne wala lagata hai. Paise par koi asar nahi. BG ke liye matlab: expiry se pehle chhudwani hai.
18. Main sections ki list app tay karti hai. Roz ki report aadhi raat (IST) ke turant baad banti hai. 3 minute ka niyam, 7 ghante ka target, Sunday ko alert nahi, owner/CEO track nahi: sab jaisa hai waisa.
19. Roz ki report app ke andar hai, Excel/PDF ke saath. Email par bhejna Step 26 mein.
20. Section access maujooda permission system ke upar baithta hai. Asli companies mein koi bana-banaya role nahi daala jata; test roles sirf test companies mein.
21. Inactive site par entry khuli rehti hai aur sirf nayi photo band hoti hai, jaisa aaj bana hai. Purane plan ka "sirf purana hisaab" wala taala nahi lagaya jata.
22. Inactive site ki photos Phase 3 tak jyon-ki-tyon. Subah ka Control email Step 26 mein gaya, kyunki uska aadha hissa photo ki ulti ginti batata hai.
23. Email ke liye owner se koi email account ya key nahi chahiye. Woh "SitePe" naam se, platform ke pate se, owner ke confirm kiye asli pate par jata hai; har pate ka kharch owner ke Emergent credits se. Credits khatm hon ya roz ki kharch-had poori ho to email rukta hai, apne aap dobara chalu hota hai, aur Control Desk par notice aata hai.
24. Audit mein Critical aur High usi stage mein theek hote hain; Medium aur Low owner ke faisle tak rukte hain.
25. Redis tabhi judta hai jab Step 16 saabit kare ki zaroorat hai. Woh bahar ki paid service hai, isliye faisla owner ka.
26. Login ka tareeka is guideline mein nahi badalta. Step 19 vikalp saamne rakhta hai.
27. Supabase ka account, plan aur kharch owner ka. Free plan: 1 GB, ek file 50 MB tak. Pro plan: 100 GB, uske upar lagbhag US$0.021 per GB per mahina. Purane Supabase projects "service_role" key dete hain, jise Supabase 2026 ke ant tak band kar raha hai; jahan nayi secret key mile, wahi li jati hai.
28. Supabase mein delete hamesha ke liye hota hai, wapas nahi aata. Ek baar diya private link expire hone se pehle radd nahi ho sakta, isliye link 2 minute ka.
29. Dashboard par "Fresh Start Guide" nahi banti (owner pehle mana kar chuka hai). Site-wise "PC" feature tab tak ruka hai jab tak owner samjhaye.
30. Screens ke label jaise aaj hain waise hi; naye khaanon ke label "Company Challan No", "System Challan No", "Vehicle No" aur "Challans".
