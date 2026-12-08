# SitePe: poora plan, phases aur chhote pockets (8 Dec 2026)

SitePe (KKT construction ERP) ko 1 Jan 2027 ki asli entries se pehle sahi aur roz ke kaam ke liye aasaan banana hai. Isliye pehle Govt kataution, Tax Office, payment ka bank, Recent First aur tareekh wali galtiyan theek hongi.
Uske baad reports, exports, January ki Live jaanch, andar ke tests aur aapke bataye baaki kaam hain. Har kaam ek chhota pocket hai, aur ek pocket doosre ko nahi chhoota.

## Kiske liye
- **Owner / Super Admin:** roz ledger, bills, dashboard, CA book aur tax ka hisaab dekhte hain.
- **Checker:** payment, bill aur receipt check karte hain. Unhe bank, UTR aur tareekh ek nazar mein chahiye.
- **CA / accountant:** TDS credit, GST ke teen hisse, Govt kataution aur exports.
- **Site staff:** Labour Register, deal aur payment par entry karte hain.

## Core features aur experience
1. **Payment ka bank:**
   - Checking, party ledger aur report mein har payment ke saath bank, account ke aakhri 4 ank, tareekh aur UTR dikhenge.
   - Bank-wise payments ka total bhi milega.
2. **Govt kataution teen khaanon mein:**
   - **Tax Credit:** TDS, GST.
   - **Refundable:** Security Deposit / Retention.
   - **Non-refundable:** Labour Cess, Royalty, Penalty, Other.
   - Kharcha aaj jaisa rahega: TDS / GST kharcha bhi rahenge aur Tax Credit mein bhi dikhenge.
3. **Outstanding Receivables sahi:**
   - Sirf asli baaki paisa "pending" ginega.
   - Retention Due ya Deferred tareekh se tay hoga.
   - Har amount par click karne se RA bill-wise list khulegi.
4. **Tax Office (Individuals mein naya type) ke do naam, "Income Tax (TDS)" aur "GST":**
   - Receipts ka TDS / GST apne aap credit line ban kar aayega.
   - Payment mein "Tax payment" ka option.
   - Income Tax ka FY box: aur kitna dena hai ya kitna refund milega.
   - GST ke teen hisse: humne jama kiya, Govt ne kaata, aur supplier bills ka ITC.
   - CA Master Book mein Tax Credit ka hissa.
5. **Recent First:** har list wali screen par upar right mein button. Sirf kram ulta hoga, hisaab aur Excel/PDF wahi rahenge.
6. **Flexible filters:** site filter mein kai sites ek saath chun sakenge. Ab chupke se "All Sites" nahi hoga.
7. **Sahi tareekh:** raat 12 se subah 5:30 ke beech bhi "aaj" India ki tareekh hogi.
8. **Deal / Subcontract ka haq Role Access se:** naya tick, default band.
9. **Reports aur exports:**
   - Baaki reports mein Excel/PDF aur tareekh.
   - TDS Register PDF, Site Cost, Real Stock Status (as-on tareekh).
   - Bade drilldown popup.
10. **Baad ke kaam:** Budget rework, Employee tracking, site-wise PC, GST / TDS ke CA papers, payroll, photos, client portal aur voice entry, sab apni-apni baari par.

## User flow
1. **Kaam ka tareeka:** ek pocket = ek chhota kaam, sirf Preview par (ST7301 / WA2606).
   - Har pocket mein pehle aur baad ka saboot banega, aur jo pehle se bana hai woh wahi rahega.
   - Har pocket ke baad alag testing hogi, aur aapko 2–4 line ka saar milega.
2. **Rukna nahi:** aapse sawaal nahi poochha jayega, kaam chalta rahega.
   - Jo cheez sirf aap bata sakte hain, woh "Aapke aane par" list mein jaayegi. Us beech doosra pocket chalta rahega.
3. **Live:** sirf padha jayega, publish aap karenge. Live par dikkat aaye to pehle poochha jayega: Preview par ya Live par?
4. **Aapke roz ke kaam mein badlaav:**
   - **Govt receipt:** kataution teen headings mein bharein. TDS / GST apne aap Tax Office mein aa jayenge.
   - **Tax jama:** Payments > Tax payment > Income Tax ya GST > bank, UTR, period. Check hone ke baad us din kharcha banega.
   - **Saal ke aakhir mein:** Income Tax office > FY box > "Tax bana" bharein. App batayega aur dena hai ya refund milega. Refund aaye to income entry karein.
   - **Kisi bhi list par:** "Recent First" dabayein, sabse nayi entry upar aa jayegi.

## UI/UX feel
- Aaj ka look, naam aur buttons wahi rahenge. Sirf pocket wali jagah badlegi. Labels saral Hinglish mein.
- Rangon ka niyam:
  - Laal = unchecked, peela = bina-bill challan, halka grey = "sirf jaankari, jod mein nahi".
  - Naya: Tax Credit neela, Refundable amber, Non-refundable grey.
- Har amount click karne layak hoga, aur phone par ek haath se chalega.
- Recent First ek chhota pill button hoga, har screen par usi jagah.

## Implementation phases

### Phase 1: 1 Jan 2027 se pehle (abhi yahi banega)
Har pocket ke saath likha hai ki aapko kya dikhega.

**1A. Live jaanch (koi code nahi)**
- 1A.1 Live sirf padh kar dekhna: Checking ke indexes bane ya nahi, 5 purani atki raat wali entries ka haal, aur Monday mail ki slow-report line.

**1B. Payment ka bank (attachment 3)**
- 1B.1 Checking ke payment card par: bank, a/c aakhri 4 ank, tareekh, UTR. Cash ya wallet ho to uska naam.
- 1B.2 Party ledger ki har payment line par "Kis bank se", screen aur Excel/PDF dono mein.
- 1B.3 Detailed Reports > Payments mein: bank filter (kai bank), bank column aur har bank ka total.

**1C. Govt kataution (attachment 1)**
- 1C.1 Receipt form: kataution teen headings mein, naye naam (Royalty / Seigniorage, Penalty / Time Extension, Security Deposit / Retention). Save hui rakam nahi badlegi.
- 1C.2 Receipt page aur Receipts list ka saar: Tax Credit / Refundable / Non-refundable box. Kharcha ka number wahi.
- 1C.3 Retention wapas milne ki tareekh: site par ek baar bharein, receipt par alag bhi bhar sakte hain. Tareekh nikal gayi to "Due", warna "Deferred".

**1D. Outstanding Receivables (attachment 2)**
- 1D.1 Govt Pending sahi: sirf aana baaki gross aur wapas na aayi retention. Kharcha wali kataution pending se bahar.
- 1D.2 Teen box (Refundable, Tax Credit, Non-refundable), Recoverable Now (= Retention Due), Retention Due aur Deferred.
- 1D.3 "Government Receipt Positions" report ke TDS / GST / Other to Recover aur Retention ke number bhi isi niyam se sahi.
- 1D.4 Har amount par click karne se RA bill-wise list khulegi, aur wahan se receipt.

**1E. Tax Office**
- 1E.1 Individuals mein naya type "Tax Office". Har company mein do naam apne aap banenge: "Income Tax (TDS)" aur "GST". Yeh bill wali party nahi hain, aur inhe delete nahi kar sakte.
- 1E.2 Income Tax ledger: har Govt receipt ka TDS apne aap credit line, receipt ke link ke saath. Yeh dobara kharcha nahi banegi.
- 1E.3 Payment form mein "Tax payment": Income Tax ya GST, bank, challan / UTR, period. Checking ke baad us din kharcha banega.
- 1E.4 Income Tax ka FY box: TDS credit, diya tax aur "Tax bana" (bharna zaroori nahi). App batayega "Aur dena hai" ya "Refund milega". Refund = Other income, Income Tax office se.
- 1E.5 GST ledger, mahine ke hisaab se: hamne jama kiya, Govt ne kaata (GST TDS), supplier bills ka ITC (bina GSTIN wala ITC alag).
- 1E.6 CA Master Book mein "Tax Credit": TDS FY-wise aur GST ke teen hisse mahine-wise, Excel/PDF ke saath.
- 1E.7 Kharcha milaan: Company Report, Insights aur Cumulative pehle jaise hi rahenge. Sirf naye tax payment ka kharcha "Tax" naam se judega.

**1F. 1 Jan se pehle ki chhoti galtiyan**
- 1F.1 Entry wali jagah India ki "aaj" ki tareekh: receipt, opening, equipment.
- 1F.2 Report wali jagah India ki "aaj" ki tareekh: Bank Book, Work Programme, KPI, Dashboard, Insights.
- 1F.3 Detailed Reports > Bills mein har bill ka apna BILL number dikhega (aaj challan wale bill par CH number aata hai).
- 1F.4 Detailed export: 10,000 se zyada entries hon to saaf sandesh aayega. Chupke se list nahi katengi.
- 1F.5 Role Access mein tick "Deal aur Subcontract banana / badalna", default band.

**1G. Inventory report**
- 1G.1 Avg Rate, Qty aur Value 2 decimal mein (screen aur Excel/PDF).
- 1G.2 Movement ki tareekh mein app ka calendar.
- 1G.3 Kai sites ek saath (Valuation aur Movement). 2 sites ka jod = dono alag-alag ka jod.
- 1G.4 Site aur tareekh dono filter ek saath: screen = server ka number.

**1H. Recent First**
- 1H.1 Saari list wali screens ki ginti (koi code nahi).
- 1H.2 Ek chhota button, jo har jagah ek jaisa chalega.
- 1H.3 Ledgers. Har line ka balance wahi, opening line neeche.
- 1H.4 Bills (panno wali list: pehle panne par sabse naya).
- 1H.5 Dashboard / KPI popup.
- 1H.6 CA Master Book.
- 1H.7 Audit Book aur Audit Trail.
- 1H.8 Dues & Advance Book.
- 1H.9 Cash Day Book aur Bank Book.
- 1H.10 Payments aur Challans list.
- 1H.11 Detailed Reports.
- 1H.12 Roznamcha ledger aur Stock ledger.
- 1H.13 Baaki list screens: Receipts, Labour Register, P2, Salary. Checking mein yeh pehle se hai, wahan sirf jaanch.

### Phase 2: January (asli entries ke saath)
**2A. Live jaanch**
- 2A.1 2 Jan: 1 January ki raat ki monthly book "done" hai aur mail aaya.
- 2A.2 Pehli asli TDS jama entry se "TDS deposited" ki jaanch.
- 2A.3 Client portal: KKT Constructions setup ki checklist. Live ke kadam aap karenge.

**2B. Reports aur exports**
- 2B.1 TDS Register PDF.
- 2B.2 Site Cost Excel/PDF.
- 2B.3 Real Stock Status export, as-on tareekh ke saath.
- 2B.4 P2 aur CI par site filter.
- 2B.5 Baaki 11 Detailed Reports ke Excel/PDF khol kar jaanch.
- 2B.6 Bache reports mein Excel/PDF aur tareekh (Part B1), ek report ek pocket.
- 2B.7 Bade drilldown popup (Part C), ek popup parivar ek pocket.
- 2B.8 CA Master Book ke buttons ki screen par jaanch.
- 2B.9 Inactive sites wale reports ki jaanch.

**2C. Flexible filters aur chhoti dikhawat**
- 2C.1 Har screen ke site filter ki list, phir ek screen ek pocket: kai sites, koi chupke ka reset nahi.
- 2C.2 Tracking aur Budget par saade date box ki jagah calendar.
- 2C.3 P2 receipts ka TDS bhi Income Tax office mein.

### Phase 3: Uske baad
**3A. Andar ke tools aur tests (sirf zaroori hissa)**
- 3A.1 Site-inactive tool: audit history ki nayi line ab galti nahi ginegi.
- 3A.2 Routes ki purani list taaza.
- 3A.3 32 skip hone wale purane tests sirf ST7301 par.
- 3A.4 Purane tests jinke number badal gaye (backups / lender trace, entry documents, access regression, section count).
- 3A.5 Dashboard milaan ke 5 farq ki wajah. Asli bug nikla tabhi theek hoga.
- 3A.6 Screenshot test ka PIN login.

**3B. Code chhota aur hulka (har ek ka pehle / baad ka saboot)**
- 3B.1 transactions.py.
- 3B.2 masters.py.
- 3B.3 ceo.py.
- 3B.4 DetailedReportsPage.
- 3B.5 Speed ek baar naapna (Brotli aur dropdown tabhi, jab fayda bada aur safe ho).

**3C. Aapke samjhane ke baad (aap aayenge tab baat, phir pocket)**
- 3C.1 Budget rework ka baaki: tareekh ki range, company-level Special Expense, Budget ka "PC" head.
- 3C.2 Employee tracking ka baaki: kaun dekhe, idle ka niyam, kaam ke din.
- 3C.3 Individuals ke liye site-wise "PC".
- 3C.4 `test_credentials.md` repository mein rahe ya nahi.
- 3C.5 Preview ke purane test data hatana (aapki haan ke baad hi).
- 3C.6 Deep API Audit, sabse aakhir mein.

**3D. Ideas (aapke kehne par, ek-ek pocket)**
- 3D.1 Contractor ke har deal ka PDF statement; Owner app mein deal ledgers.
- 3D.2 GSTR-2B match, TDS 26Q sheet, CA link ka WhatsApp button, GST summary maal vs charges, party-wise purchases Excel.
- 3D.3 Payroll: PF / ESI jama, TDS sections, 24Q, Form 16.
- 3D.4 Universal Book: chuni site cards bhi "meri usual order" mein save hon; desktop par drag karke order badalna.
- 3D.5 Photos Phase 2: 2 minute ka private link, archive ke liye sasti storage, atki photo ke liye "try again".
- 3D.6 Client portal: WhatsApp pack, photos ka switch, owner website / Android mein client filters aur logs.
- 3D.7 Tracking: is quarter vs pichhle quarter ki tulna.
- 3D.8 Naya kharcha lagega, isliye aapki alag haan ke baad hi: voice entry (ElevenLabs), paas ke region mein tez cache.

## Aapke aane par (kaam nahi rukta)
- 1A.1 Live jaanch: platform ka tool is fork ko Live se jod nahi pa raha ("deployment not found"). App ke baare mein kuch galat nahi mila; baad mein dobara koshish.


## Assumptions (jo faisle bina pooche liye gaye)
- **Kram:**
  - Phase 1 ka kram: attachment ke kaam (bank, kataution, receivables) Recent First se pehle, jaisa aapne kaha.
  - Tax Office attachment ke saath hi aata hai, isliye Recent First se pehle hai.
  - Inventory ki galti aankde ko galat dikhati hai, isliye Recent First se pehle hai, par woh chhoti hai.
- **Kharcha aur profit:**
  - Aaj ka niyam wahi rahega. TDS / GST kharcha bhi rahenge aur Tax Credit mein bhi dikhenge (aapka faisla).
  - Tax payment us din kharcha banega. Refund jis din aaye, us din income.
- **Tax Office:**
  - Credit lines receipts se padh kar dikhengi, koi naya paisa entry nahi banega. Isliye kharcha do baar nahi judega.
  - "Tax bana" sirf jaankari hai. App khud tax ka hisaab nahi lagayega.
  - Jo TDS hum dusron se kaatte hain (Individual TDS, Salary TDS), woh hamara tax nahi hai. Woh Tax Office mein nahi aayega.
  - GST ITC = supplier bills ka GST (Rejected bill chhod kar), sirf jaankari. Bina GSTIN wale supplier ka ITC alag dikhega.
- **Kataution:**
  - Labour Cess, Royalty, Penalty aur bina naam ki Other wapas nahi milti. Kabhi aaye to us din income.
  - Sirf label badlenge, save hui rakam nahi. Purani receipts apne aap sahi khaane mein dikhengi.
  - Retention ki tareekh site par bharegi, receipt par alag bhi bhar sakte hain. Khaali tareekh = Deferred. Recoverable Now = sirf Retention Due.
- **Bank:**
  - Account sirf naam aur aakhri 4 ank ke saath dikhega. Poora number Bank master mein hi rahega.
  - Bank-wise Payments alag report nahi hogi, Detailed Reports > Payments ke andar hogi.
- **Recent First:** Excel/PDF ka kram nahi badlega. Pasand har screen par usi device par yaad rahegi.
- **Deal / Subcontract tick:** default band. Aaj jo entry, payment aur bill karte hain, woh karte rahenge.
- **Pehle ke faisle wahi:** Brotli aur dropdown abhi nahi; read-only company ki test entries nahi hategi; 1 Jan ki raat wali jaanch 2 Jan ko.
- **Purane plan:** kharcha, contractor deals aur baaki purane manzoor plan waise hi safe rahenge. Unke khule kaam upar ke pockets mein aa gaye hain. Purani list git history mein hai.
