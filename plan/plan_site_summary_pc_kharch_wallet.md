> Archive copy. Yeh owner ka manzoor kiya hua plan hai jo pehle `/app/plan/plan.md` tha (Site Summary ke tabs, PC, Category Kharch Report, Wallet Low Alert). `plan.md` ab naye kaam ka plan hai. Is file ka koi faisla radd nahi hua; card ke tabs ka aakhri niyam `plan_final_guideline_2026-11-26.md` me hai.

# SitePe — Site Summary ke naye tabs, PC, Category Kharch Report aur Wallet Low Alert

SitePe construction company ka roz ka ERP hai: sites, challan, bill, payment, wallet, kharch, salary, checking aur reports.
Yeh plan Current Status ke Site Summary card (company card + har site card) ka kharcha-hisaab owner ke niyam par laata hai, aur PC (govt officers), Category Kharch Report aur wallet ka low-balance alert jodta hai.

## Who it's for

- **Owner:** company aur site cards padhta hai, PC ka haq deta hai, PC reports dekhta hai, wallet ki limit tay karta hai.
- **PC ka haq rakhne wale log:** PC bharte hain, PC check karte hain, PC reports dekhte hain. Baaki staff ko PC ka sirf total dikhta hai.
- **Accounts aur site staff:** Wallet Spend aur Daily Kharch aaj ki tarah bharte hain; Category Kharch Report dekhte hain.
- **Checker:** PC samet har entry check karta hai; apni banayi entry khud check nahi kar sakta.

## Core features and experience

### 1. Aaj card kaise ginta hai (app ka aaj ka hisaab padh kar likha gaya)

| Owner ka sawaal | Aaj |
|---|---|
| Supplier ko diya payment kharcha ginta hai? | Nahi. Bill hi kharcha hai. Yeh sahi chal raha hai. |
| Other cost me kya-kya hai? | Daily Kharch + Wallet Spend + salary (jo bani) + P2 commission + **BG ke charges / commission** + govt receipt ki katautiyan (TDS / GST / other). |
| BG commission liya ja raha hai? | Haan, Other cost me. |
| Bank charges? | Inka koi alag khaana nahi hai. Jo bank charge Daily Kharch ya Wallet Spend ki category me bhara gaya, wahi Other cost me aata hai. |
| Wallet Spend / Daily Kharch do baar to nahi ginta? | **Ginta hai, ek jagah.** Wallet se supplier ko diya paisa Other cost me kharcha ban jata hai, jabki usi supplier ka bill bhi kharcha hai. |
| Wallet se kisi individual (supplier ke alawa) ko diya paisa | Other cost me ginta hai, 2nd tab me nahi. Total sahi, tab galat. |
| Supplier ko bill se zyada diya paisa (advance) | 2nd tab "Non-Supplier Payments" me kharcha ban kar dikhta hai. |

### 2. Naya niyam — ek rupaya sirf ek tab me

1. Supplier ka kharcha uska **bill** hai. Supplier ko diya koi bhi payment (bank, cash ya wallet se) kharcha nahi hai.
2. Supplier ko bill se zyada diya paisa **advance** hai. Yeh kharcha nahi hai; sirf "Advance to Supplier" tab me dikhta hai. Bill aane par bill hi kharcha banta hai.
3. Supplier ke alawa kisi individual ko diya payment **Non-supplier payments** me ginta hai, chahe bank, cash ya wallet se diya ho.
4. Jo Wallet Spend kisi individual ko payment hai, woh sirf Payment list se ginta hai. Other cost me kabhi nahi aata.
5. Other cost me wallet se sirf **category wala kharch** (Diesel, Food, Mess…) aur **Daily Kharch** aata hai.
6. PC ka apna alag tab hai.
7. "Supplier payment" aur "Advance to Supplier" sirf dikhane ke tab hain. Kisi total, Status ya profit / loss me nahi judte.

### 3. Card ke tabs (company card aur har site card, dono par ek jaise)

| Kram | Tab | Kya ginta hai | Kharche me |
|---|---|---|---|
| 1 | Bill Value | Supplier / contractor ke bills | Haan |
| 2 | Non-supplier payments | Supplier ke alawa individuals ko payment (bank, cash, wallet) | Haan |
| 3 | Other cost | Daily Kharch, wallet ka category kharch, salary, P2 commission, BG charges, govt katautiyan | Haan |
| 4 | **PC** (naya) | Us site ki PC entries ka jod | Haan |
| 5 | **Total expense excl suppl** (grey; pehle "Total Cost") | Tab 2 + Tab 3 + Tab 4 | Jod |
| 6 | Total Expense | Bill Value + Total expense excl suppl | Jod |
| — | Transfer Net, Gross Received, Cheque Received, Other Income, Status | Jaise aaj hain, usi jagah | — |
| Aakhri se pehle | **Supplier payment** (naya) | Suppliers ko diya kul payment | Nahi, sirf dikhane ko |
| Aakhri | **Advance to Supplier** (naya) | Suppliers ko bill se zyada diya paisa | Nahi, sirf dikhane ko |

**Owner ke example se:** supplier ka 1,00,000 ka maal aaya, 5,00,000 bank se diya. Wallet se usi supplier ko 20,000, ek mistri ko 5,000 aur Diesel par 2,000 gaya. PC 10,000.

| Tab | Rakam |
|---|---|
| Bill Value | 1,00,000 |
| Non-supplier payments | 5,000 |
| Other cost | 2,000 |
| PC | 10,000 |
| Total expense excl suppl | 17,000 |
| Total Expense | 1,17,000 |
| Supplier payment (sirf dikhane ko) | 5,20,000 |
| Advance to Supplier (sirf dikhane ko) | 4,20,000 |

- Har tab par tap karne se uske peeche ki entries khulti hain, Excel / PDF ke saath, jaise aaj. Naye tabs par bhi.
- Card ka "Site trace" (har number apni entries se milana) naye tabs aur naye jod ke saath chalta hai.
- Yahi niyam Company Insights aur profit / kharcha wali har report me lagta hai, taaki har jagah ek hi number dikhe.
- **Pehle / Baad sheet:** niyam badalne par har site ke liye ek sheet: har tab ka purana number, naya number, farq, aur farq ki wajah (wallet se supplier ko diya paisa hata; wallet se individual ko diya paisa 2nd tab me gaya; supplier advance Advance tab me gaya). Excel me download hoti hai.
- Card kholne ka samay pehle se zyada nahi hota.

### 4. PC (govt officers)

**Govt Officers ki list**
- Parties me naya type **Govt Officers**. Is type me naam jode jate hain: naam zaroori, vibhag / pad optional.
- Yeh naam sirf PC form aur PC reports me aate hain. Bill, challan, payment aur wallet ki lists me nahi aate.

**PC form** (sidebar me naya section "PC")

| Khaana | Kaise |
|---|---|
| Site | List se, search ke saath (zaroori) |
| Person | Govt Officers ki list se, search ke saath; wahin "Naya officer jodo" (zaroori) |
| Date | Aaj ki tareekh pehle se bhari |
| Amount | Rakam (zaroori) |
| Given by | Seedha typing; koi list nahi khulti |
| Cash | Switch; pehle se ON (Cash). OFF = "Cash nahi" |
| Remarks | Seedha typing |

- Save par PC ka apna number banta hai (jaise PC0001) aur entry us site ke PC tab me gin li jati hai.
- PC entry kisi wallet ya bank ka balance nahi ghatati.
- Entry **Checking** me jati hai. PC check karne ka haq rakhne wala koi doosra vyakti hi pass / reject / flag karta hai; banane ya badalne wala khud nahi.
- Badalne par wajah likhni hoti hai aur entry wapas unchecked ho jati hai. Delete nahi hota; **Reverse** hota hai (wajah ke saath), itihaas rehta hai.
- PC list: site, officer, tareekh, cash / cash nahi aur checking status ke filter; search; upar total.

**Kaun kya dekhta hai**
- PC section, officers ke naam aur PC entries: sirf owner aur jinhe owner PC ka haq de. Haq alag-alag: dekhna, bharna, badalna / reverse, check karna, export.
- Baaki sab ko card par PC ka **sirf total** dikhta hai. Naam, remarks aur entries nahi. PC section ke bahar ki har report me bhi PC sirf total ke roop me aata hai.

**PC ki 4 reports** (har ek me date range, Excel aur PDF)
1. **PC Register:** har entry poori detail ke saath — tareekh, PC no, site, officer, rakam, cash / cash nahi, given by, remarks, checking status, kisne bhari.
2. **Site-wise PC:** har site ka total, cash aur cash-nahi ka bantwara, entries ki ginti; site kholne par us site ke officers, phir unki entries.
3. **Officer-wise PC:** har officer ka total, kitni sites par, aakhri baar kab diya; officer kholne par site-wise bantwara, phir entries.
4. **PC Summary:** site × mahina ki table, sabse zyada rakam wale officers, cash vs cash nahi, "given by" ke hisaab se, checked vs unchecked.

### 5. Category Kharch Report

- Reports me nayi report. Har kharch category ki ek line: **Daily Kharch**, **Wallet Spend**, **Total** aur entries ki ginti.
- Filter: date range, site, wallet, category.
- Category kholne par site-wise bantwara aur har entry: tareekh, kahan se (Daily Kharch / Wallet Spend), wallet, naam, site, rakam, remarks, checking status.
- Reverse hui entries apne aap ghat jati hain.
- Wallet se individual ko diya payment ("Payment" category) sabse neeche alag line me dikhta hai aur Kharch total me nahi judta, kyunki woh card par payment ke tabs me gina ja chuka hai.
- **Excel** aur **PDF** download, wahi filter aur wahi numbers jo screen par hain; Excel me entries ki alag sheet.

### 6. Wallet Low Alert

- Owner ek **common limit** likhta hai jo sab staff wallets par lagti hai. Kisi wallet par alag limit chahiye to us wallet par alag likhi ja sakti hai. Khaali = koi alert nahi.
- Balance limit se neeche jate hi wallet ka card **laal** ho jata hai: "Balance kam hai: ₹X bacha, limit ₹Y".
- Wallet list ke upar laal ginti: "3 wallets me balance kam".
- Top-up hote hi laal nishaan apne aap hat jata hai.

### 7. Challan ke number

Company Challan No (zaroori), System Challan No (apne aap) aur Vehicle No (seedha typing) app me pehle se bane hain, aur "Convert to bill" par bill me chale jate hain. Is kaam me unhe dobara nahi banaya jata; ek poori jaanch hoti hai aur jo kami mile woh theek hoti hai.

## User flow

**A. Card padhna**
1. Dashboard → Current Status → Site Summary → company card ya koi site card.
2. Kharche ke tabs: Bill Value → Non-supplier payments → Other cost → PC → Total expense excl suppl → Total Expense.
3. Aakhir me do dikhane wale tabs: Supplier payment, Advance to Supplier.
4. Kisi tab par tap → entries → Excel / PDF.

**B. PC bharna**
1. Sidebar → PC → New PC.
2. Site → Person (na mile to "Naya officer jodo") → Date → Amount → Given by → Cash switch → Remarks → Save.
3. Entry PC list me, us site ke PC tab me aur Checking me.

**C. PC check karna**
1. Checking → filter "PC" → entry kholo → pass / reject / flag.

**D. PC reports**
1. PC → Reports → Register / Site-wise / Officer-wise / Summary.
2. Date range → site ya officer kholo → Excel / PDF.

**E. Category Kharch Report**
1. Reports → Category Kharch Report → date range, site, wallet.
2. Category kholo → entries → Excel / PDF.

**F. Wallet ki limit**
1. Wallet setup → common limit likho → Save.
2. Kisi ek wallet par alag limit → us wallet me likho.
3. Balance neeche jaye → card laal.

**G. Wallet se paisa dena (ginti kahan hoti hai)**
1. Wallet Spend → Individual → supplier chuna → card par sirf "Supplier payment" me.
2. Wallet Spend → Individual → koi aur individual → "Non-supplier payments" me.
3. Wallet Spend → Category (Diesel…) ya Daily Kharch → "Other cost" me.

## UI/UX feel

- SitePe ka aaj ka roop: shaant cards, saaf numbers.
- Kharche ke tabs aaj jaise. "Total expense excl suppl" grey me, jod ki tarah.
- "Supplier payment" aur "Advance to Supplier" halke rang aur dashed border me, upar chhota nishaan "Sirf jaankari", taaki koi inhe kharcha na samjhe.
- PC ka apna tab; jise PC ka haq nahi, use tab par total aur ek taala nishaan dikhta hai.
- Laal sirf asli alert ke liye: wallet ka kam balance.
- PC form chhota hai, ek screen me; phone par khaane ek ke neeche ek.
- Reports me upar total, neeche table; har table phone par side me scroll hoti hai.
- Har popup par full-screen button, jaise baaki app me.

## Implementation phases

### Phase 1 — abhi banega

1. **Naya kharcha niyam aur card ke naye tabs:** company card aur har site card par upar ki table wala kram; PC tab; "Total expense excl suppl"; Supplier payment aur Advance to Supplier; har tab ki entries; Site trace; Company Insights aur profit / kharcha reports me wahi number; Pehle / Baad sheet.
2. **PC:** Govt Officers type, sidebar section, form, list, haq, Checking, card ka PC tab, 4 reports.
3. **Category Kharch Report:** Daily Kharch + Wallet Spend saath, Excel aur PDF.
4. **Wallet Low Alert:** common limit, wallet ki apni limit, laal card.
5. **Challan ke number:** poori jaanch; kami mile to theek.

### Phase 2 — iske baad

- Budget ka "PC" head PC entries se apne aap bhare.
- PC entry par parchi / photo.
- Pehle se manzoor guideline ke bache steps: masters owner ke kram me (Units → Item Categories → Items → Parties), ek hi global list har screen par, har entry Checking me, FD / BG par "Ongoing / To be broken", roz ki employee report, section-wise access, inactive sites ka saboot, aur poori journey ki jaanch.

### Phase 3 — aakhir me

- Owner ki 21 Nov ki manzoor list: check hui entry badle to owner ko laal alert, employee ka mahine ka score, Monday team report email, backup fail ho to dashboard par laal patti, photo storage ka hisaab, hafte ka backup email, Company Drive, mahine ke hisaab se photo delete (Recycle Bin 30 din).
- Photo system ke bache kaam: inactive site ki photos, 120-din archive, subah ka Control email.

Pehle ki 26-step guideline `plan_26_step_guideline.md` me jyon-ki-tyon rakhi hai. Uska koi step radd nahi hua.

## Assumptions

1. "Supplier" ka matlab har woh party type hai jiska bill banta hai (supplier, contractor waghairah), jaisa app aaj maanta hai. Inka bill kharcha hai; payment kabhi nahi.
2. Sirf supplier / contractor ka advance kharche se hatta hai. Staff ka advance jo abhi salary me adjust nahi hua, pehle ki tarah Non-supplier payments me ginta hai.
3. Wallet se staff ko diya paisa staff ke apne niyam se chalta hai: salary hi kharcha hai, payment dobara kharcha nahi banta.
4. Advance to Supplier = aaj ki tareekh tak supplier ko bill se zyada diya paisa (opening advance samet), chuni hui date range ke payments ke liye. Hisaab wahi jo aaj hai; sirf jagah badalti hai.
5. Supplier payment tab = us date range me suppliers ko diya kul payment (bank, cash, wallet), reverse hue payment ghata kar. Advance isi ka ek hissa hai.
6. Naya niyam sab tareekhon par lagta hai, purani bhi. Koi entry badli nahi jati; sirf ginti ki jagah badalti hai. Jahan supplier advance tha ya wallet se supplier ko paisa gaya tha, wahan Total Expense utna ghatta hai aur Status utna badhta hai. Pehle / Baad sheet yahi dikhati hai.
7. Purane "Expense" form ki entries (wallet se pehle wali) jaise aaj gini jati hain waise hi rehti hain.
8. Daily Kharch me party nahi hoti (naam type hota hai), isliye woh hamesha Other cost me rehta hai.
9. Wallet ka balance aur wallet ki ledger nahi badalti. Sirf yeh badalta hai ki card ka kaun-sa tab us kharch ko ginta hai.
10. Other cost ke baaki hisse (salary, P2 commission, BG charges, govt katautiyan) nahi badalte. Bank charges ka alag khaana nahi banta; woh kharch category me bhare jate hain. Loan ke byaaj ka card par bartaav jaisa aaj hai waisa rehta hai.
11. Transfer Net, Gross Received, Cheque Received, Other Income aur Status ki jagah aur formula nahi badalte. Status wahi formula hai, naye Total Expense ke saath.
12. Tabs ke naam: "Bill Value", "Non-supplier payments", "Other cost", "PC", "Total expense excl suppl", "Total Expense", "Supplier payment", "Advance to Supplier".
13. PC entry kisi wallet ya bank se paisa nahi kaatti, kyunki mode nahi maanga gaya. "Given by" sirf likha hua naam hai. Wahi paisa dobara Wallet Spend ya Daily Kharch me bhara gaya to do baar ginega; app ise khud nahi pakad sakta.
14. Cash switch sirf ek nishaan hai (Cash / Cash nahi), reports ke bantware ke liye.
15. PC entry save hote hi card me ginti hai, baaki entries ki tarah; Checking uska status hai. Agar PC ka haq sirf owner ke paas hai, to entries tab tak "unchecked" rehti hain jab tak kisi doosre ko PC check ka haq na mile.
16. Har PC entry par site zaroori hai. Company card ka PC = sab sites ke PC ka jod.
17. "Govt Officers" type system khud banata hai (owner ne maanga hai); naam sirf owner ya PC ka haq rakhne wale jodte hain. Is type par item category nahi poochi jati.
18. Owner ke paas PC ke saare haq hain. Baaki kisi ko pehle se koi PC haq nahi milta.
19. PC ki 4 reports: Register, Site-wise, Officer-wise, Summary. Owner ne "3-4, site-wise aur officer-wise" kaha tha; baaki do isi se chuni gayi hain.
20. Category Kharch Report unhe dikhti hai jo wallet / kharch ki reports dekh sakte hain; har aadmi ko sirf apni sites.
21. Wallet low limit: ek common limit sab staff wallets par, aur kisi bhi wallet par apni alag limit. Alert sirf app ke andar; SMS ya email is phase me nahi. Limit owner ya wallet setup ka haq rakhne wala likhta hai.
22. Challan ke number wale khaane pehle se bane hain; Phase 1 me sirf jaanch.
23. Budget ka "PC" head Phase 1 me nahi chhua jata.
24. Kaam preview me hota hai; live par tabhi jata hai jab owner kahe. Test entries sirf test companies me.
