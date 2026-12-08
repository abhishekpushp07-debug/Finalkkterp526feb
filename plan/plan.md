# SitePe: poora plan, phases aur chhote pockets (9 Dec 2026)

SitePe (KKT construction ERP) ko 1 Jan 2027 ki asli entries se pehle poora, sahi aur roz ke kaam ke liye aasaan banana hai. Is plan me Tax Office ka haq, opening retention, refund badalna, GST Return Sheet, Recent First aur 1 Jan se pehle ki baaki chhoti galtiyan hain.
Uske baad January ki Live jaanch, reports aur exports, andar ke tests aur aapke bataye baaki kaam aate hain. Har kaam ek chhota pocket hai, aur ek pocket doosre ko nahi chhoota.

## Kiske liye
- **Owner / Super Admin:** roz ledger, dashboard, CA book aur tax ka hisaab dekhte hain, aur Role Access tay karte hain.
- **Checker:** payment, receipt aur income check karte hain.
- **CA / accountant:** TDS credit, GST ki mahine ki sheet, refund aur exports dekhte hain.
- **Site staff:** sirf apni site ki entry karte hain.

## Core features aur experience
1. **Tax Office ka haq:**
   - Tax payment aur refund ki lines sirf unhe dikhengi jinke paas Payment dekhne ka haq hai. Owner ko hamesha dikhengi.
   - Role Access me "CA Master Book dekhna" tick karte hi "Payment dekhna" bhi apne aap tick ho jayega. Yeh sirf aage ke liye hai, aaj ke roles waise hi rahenge.
2. **Opening retention sahi:**
   - "Already earned" wali purani retention bhi wapas milne ki tareekh se hi Due ya Deferred hogi.
   - Har retention line par ek saaf "Retention mil gaya" button hoga.
3. **Refund badalna:** refund ka FY ya bank baad me theek ho sakega, aur Checking ki history safe rahegi.
4. **GST Return Sheet:** ek click me mahine ki sheet (Excel / PDF) banegi. Isme yeh hoga:
   - RA bill ka GST
   - Govt ka kaata GST TDS
   - supplier bills ka ITC
   - humne kitna GST jama kiya
5. **Recent First:** har list aur report par ek button. Dabane par sabse nayi entry upar aayegi. Jod, balance aur Excel/PDF wahi rahenge.
6. **1 Jan se pehle ki chhoti galtiyan:** India ki "aaj" ki tareekh, bill ka apna number, bade export ka saaf sandesh, aur Deal / Subcontract ka naya tick.
7. **Inventory report:** 2 decimal, app ka calendar, kai sites ek saath.

## User flow
1. **Kaam ka tareeka:**
   - Ek pocket me ek chhota kaam hoga, sirf Preview par (ST7301 / WA2606).
   - Har pocket me 3–6 jaanch hongi. Koi jaanch 3 baar fail ho to wahin rukna hai.
   - Jo pehle se bana hai woh wahi rahega. Har pocket ke baad aapko 2–4 line ka saar milega.
2. **Rukna nahi:**
   - Technical faisle bina pooche liye jayenge.
   - Jo baat sirf aap bata sakte hain, woh "Aapke aane par" list me jaayegi, aur us beech doosra pocket chalta rahega.
3. **Live:**
   - Live par sirf padha jayega. Publish aap karenge.
   - Koi data ya feature hatane se pehle aapko bataya jayega.
   - Naya kharcha sirf aapki alag haan se lagega.
4. **Aapke roz ke kaam me badlaav:**
   - **Govt receipt:** naya box "RA bill me GST" bharein. 18% ya 12% dabane par rakam apne aap ban jaayegi.
   - **Retention aayi:** Outstanding > Retention (ya receipt page) me us line par "Retention mil gaya" dabayein. Tareekh, bank aur rakam bharein.
   - **Refund galat FY ya bank me gaya:** Other Income > us refund par "Badlo" dabayein, FY ya bank badlein. Entry dobara Checking me jaayegi.
   - **GST bharna hai:** Tax Office > GST > mahina chunein > "GST Return Sheet" dabayein, aur Excel ya PDF CA ko bhej dein.
   - **Kisi bhi list par:** "Recent First" dabayein. Woh screen agli baar bhi usi kram me khulegi.

## UI/UX feel
- Aaj ka look, naam aur buttons wahi rahenge. Sirf pocket wali jagah badlegi. Labels saral Hinglish me honge.
- Rangon ka niyam aaj wala hi rahega:
  - laal = unchecked
  - peela = bina-bill challan
  - halka grey = sirf jaankari
  - neela = Tax Credit, amber = Refundable, grey = Non-refundable
- Har amount click karne layak hoga, aur phone par ek haath se chalega.
- Recent First ek chhota pill button hoga, har screen par usi jagah.
- Jis haq se koi cheez nahi dikhti, wahan khaali jagah nahi, ek saaf line dikhegi: "Yeh dekhne ka haq nahi".

## Implementation phases

### Phase 1: 1 Jan 2027 se pehle (abhi yahi banega)
Preview me pehle se bana: 1B payment ka bank, 1C Govt kataution, 1D Outstanding Receivables, 1E Tax Office, GST mahine ki details, refund ka FY aur CA Tax Credit.

**1J. Tax Office ka haq**
- 1J.1 Tax Office par tax payment aur refund lines, aur FY box me "diya / refund / bacha", sirf Payment dekhne wale ko dikhenge. Baaki logon ko sirf receipts ka credit dikhega, saath me "haq nahi" ki line.
- 1J.2 Role Access: "CA Master Book dekhna" tick karte hi "Payment dekhna" apne aap tick ho jayega. Aap use hata sakte hain. Purane roles nahi badlenge.

**1K. Opening retention**
- 1K.1 "Already earned" wali opening retention bhi tareekh se Due ya Deferred hogi. Khaali tareekh ho to Deferred. Income me koi badlaav nahi hoga. Dashboard alert aur Recoverable Now isi niyam se chalenge.
- 1K.2 "Retention mil gaya" button, Outstanding ki Retention list aur receipt page par har line ke saath.
  - Tareekh, bank aur rakam bharni hogi. Rakam poori ya thodi ho sakti hai, aur baaki Due rahegi.
  - "Already earned" wali retention par income dobara nahi judegi.
  - Baaki retention par us din income judegi (aaj ka niyam).
  - Entry Checking me jaayegi.

**1L. Refund**
- 1L.1 "Badlo": refund ka FY ya bank badalna.
  - Check ho chuki refund badalne par woh dobara Checking me jaayegi, aur purani aur nayi value history me rahegi.
  - Tax Office aur Bank Book naye FY aur bank par aa jayenge.
- 1L.2 Save do baar dabane par bhi ek hi entry banegi. Site wala staff sirf apni site ki income bana ya badal sakega.
- 1L.3 FY list me company ke pehle saal tak ke saal honge. Tax Office se aage ka FY aaye to woh chuna hua dikhega.
- 1L.4 GST mahine ki details me bill aur payment ki site bhi dikhegi.

**1M. GST Return Sheet**
- 1M.1 Receipt form me naya box "RA bill me GST (gross me shaamil)".
  - 18% / 12% button se rakam apne aap banegi: gross × rate ÷ (100 + rate). Rakam khud bhi bhar sakte hain.
  - Bina GST ki rakam = gross − GST.
- 1M.2 Tax Office > GST > mahina > "GST Return Sheet", Excel aur PDF dono me. Sheet ke hisse:
  - **RA bill ka GST:** RA bill no, tareekh, site, gross, GST, bina GST ki rakam.
  - **Govt ne kaata GST TDS:** receipt-wise.
  - **Supplier ITC:** GSTIN, bill no, tareekh aur GST ke saath, bill-wise.
  - **Bina GSTIN wala ITC:** alag hissa.
  - **Humne jama kiya:** challan aur UTR ke saath.
  - **Saar:** RA bill ka GST − ITC − GST TDS − jama = bacha ya zyada. Yeh sirf jaankari hai, faisla CA karega.
  - **"RA bill GST nahi bhara":** jin receipts me yeh box khaali hai, unki list.
- 1M.3 CA Master Book me bhi yahi sheet, CA ki tareekh aur haq ke andar.

**1F. 1 Jan se pehle ki chhoti galtiyan**
- 1F.1 Entry wali jagah India ki "aaj" ki tareekh: receipt, opening, equipment.
- 1F.2 Report wali jagah India ki "aaj" ki tareekh: Bank Book, Work Programme, KPI, Dashboard, Insights.
- 1F.3 Detailed Reports > Bills me har bill ka apna BILL number dikhega (aaj challan wale bill par CH number aata hai).
- 1F.4 Detailed export me 10,000 se zyada entries hon to saaf sandesh aayega. List chupke se nahi kategi.
- 1F.5 Role Access me naya tick "Deal aur Subcontract banana / badalna", default band. Baaki haq wahi rahenge.

**1G. Inventory report**
- 1G.1 Avg Rate, Qty aur Value 2 decimal me (screen aur Excel/PDF).
- 1G.2 Movement ki tareekh me app ka calendar.
- 1G.3 Kai sites ek saath (Valuation aur Movement). 2 sites ka jod = dono ka alag-alag jod.
- 1G.4 Site aur tareekh dono filter ek saath lagenge, aur screen ka number server ke number se milega.

**1H. Recent First (button)**
- 1H.1 Saari list wali screens ki ginti (koi code nahi).
- 1H.2 Ek chhota button jo har jagah ek jaisa chalega. Dabane par sabse nayi entry upar aayegi, aur woh screen agli baar bhi usi kram me khulegi (usi device par). Dobara dabane par purana kram.
- 1H.3 Ledgers. Har line ka balance wahi rahega, opening line neeche.
- 1H.4 Bills (panno wali list: pehle panne par sabse naya).
- 1H.5 Dashboard / KPI popup.
- 1H.6 CA Master Book.
- 1H.7 Audit Book aur Audit Trail.
- 1H.8 Dues & Advance Book.
- 1H.9 Cash Day Book aur Bank Book.
- 1H.10 Payments aur Challans list.
- 1H.11 Detailed Reports.
- 1H.12 Roznamcha ledger aur Stock ledger.
- 1H.13 Baaki list screens: Receipts, Other Income, Labour Register, P2, Salary, Tax Office. Checking me yeh pehle se hai, wahan sirf jaanch hogi.

### Phase 2: January (asli entries ke saath)
**2A. Live jaanch**
- 2A.1 2 Jan ko: 1 January ki raat wali monthly book "done" hai ya nahi, aur mail aaya ya nahi.
- 2A.2 Pehli asli TDS jama entry se "TDS deposited" ki jaanch.
- 2A.3 Pehli asli GST Return Sheet ka milaan CA ke return se.
- 2A.4 Client portal: KKT Constructions setup ki checklist. Live ke kadam aap karenge.

**2B. Reports aur exports**
- 2B.1 TDS Register PDF.
- 2B.2 Site Cost Excel/PDF.
- 2B.3 Real Stock Status export, as-on tareekh ke saath.
- 2B.4 P2 aur CI par site filter.
- 2B.5 Baaki 11 Detailed Reports ke Excel/PDF khol kar jaanch.
- 2B.6 Bache reports me Excel/PDF aur tareekh, ek report ek pocket.
- 2B.7 Bade drilldown popup, ek popup parivar ek pocket.
- 2B.8 CA Master Book ke buttons ki screen par jaanch.
- 2B.9 Inactive sites wale reports ki jaanch.

**2C. Flexible filters aur chhoti dikhawat**
- 2C.1 Har screen ke site filter ki list. Phir ek screen ek pocket: kai sites, aur koi chupke ka reset nahi.
- 2C.2 Tracking aur Budget par saade date box ki jagah calendar.
- 2C.3 P2 receipts ka TDS bhi Income Tax office me.

### Phase 3: Uske baad
**3A. Andar ke tools aur tests (sirf zaroori hissa)**
- 3A.1 Site-inactive tool: audit history ki nayi line ab galti nahi ginegi.
- 3A.2 Routes ki purani list taaza karna.
- 3A.3 32 skip hone wale purane tests, sirf ST7301 par.
- 3A.4 Purane tests jinke number badal gaye (backups / lender trace, entry documents, access regression, section count).
- 3A.5 Dashboard milaan ke 5 farq ki wajah. Asli bug nikla tabhi theek hoga.
- 3A.6 Screenshot test ka PIN login.

**3B. Code chhota aur hulka (har ek ka pehle / baad ka saboot)**
- 3B.1 transactions.py.
- 3B.2 masters.py.
- 3B.3 ceo.py.
- 3B.4 DetailedReportsPage.
- 3B.5 Speed ek baar naapna. Brotli aur dropdown tabhi, jab fayda bada ho aur safe ho.

**3C. Aapke samjhane ke baad (aap aayenge tab baat, phir pocket)**
- 3C.1 Budget rework ka baaki: tareekh ki range, company-level Special Expense, Budget ka "PC" head.
- 3C.2 Employee tracking ka baaki: kaun dekhe, idle ka niyam, kaam ke din.
- 3C.3 Individuals ke liye site-wise "PC".
- 3C.4 `test_credentials.md` repository me rahe ya nahi.
- 3C.5 Preview ke purane test data hatana (aapki haan ke baad hi).
- 3C.6 Deep API Audit, sabse aakhir me.

**3D. Ideas (aapke kehne par, ek-ek pocket)**
- 3D.1 Contractor ke har deal ka PDF statement. Owner app me deal ledgers.
- 3D.2 GSTR-2B match, TDS 26Q sheet, CA link ka WhatsApp button, GST summary (maal vs charges), party-wise purchases Excel.
- 3D.3 Payroll: PF / ESI jama, TDS sections, 24Q, Form 16.
- 3D.4 Universal Book: chuni site cards bhi "meri usual order" me save hon. Desktop par drag karke order badalna.
- 3D.5 Photos Phase 2: 2 minute ka private link, archive ke liye sasti storage, atki photo ke liye "try again".
- 3D.6 Client portal: WhatsApp pack, photos ka switch, owner website / Android me client filters aur logs.
- 3D.7 Tracking: is quarter vs pichhle quarter ki tulna.
- 3D.8 Voice entry (ElevenLabs) aur paas ke region me tez cache. Inme naya kharcha lagega, isliye aapki alag haan ke baad hi.

## Aapke aane par (kaam nahi rukta)
- 1A.1 Live jaanch: platform ka tool is fork ko Live se jod nahi pa raha ("deployment not found"). App ke baare me kuch galat nahi mila. Baad me dobara koshish hogi.

## Assumptions (jo faisle bina pooche liye gaye)
- **Kram:**
  - Phase 1 me pehle chhote aur haq wale pockets aayenge: 1J, 1K, 1L. Phir GST sheet (1M), phir 1F, 1G, aur sabse aakhir me Recent First (1H), kyunki woh sabse bada hai.
  - Agar 1 Jan tak 1H poora na ho, to bacha hissa January me chalega. Hisaab wale pockets pehle poore honge.
- **Aapke faisle (9 Dec):**
  - Tax payment ka kharcha jaisa bana hai waisa hi rahega.
  - Bank Master ka niyam nahi badlega: entry banane wala staff aaj ki tarah Bank Master dekh sakta hai.
  - CA Master → Payment ka auto-tick sirf aage ke liye hai.
- **Tax Office ka haq:**
  - Tax payment aur refund dono ek hi haq se dikhenge, "Payment dekhna" se.
  - Auto-tick sirf company ke staff roles par lagega. Bahar ke CA ka share link waise hi rahega, aur use Payments list nahi milegi.
- **Retention:**
  - "Retention mil gaya" us tareeke se judega jis tareeke se aaj retention milne ki entry hoti hai. Bas jagah saaf aur ek click par hogi.
  - Bank Book me paisa usi din aayega.
- **RA bill ka GST:**
  - Yeh box sirf GST sheet ke liye hai. Income, kharcha, pending aur Tax Office ke number nahi badlenge.
  - Box bharna zaroori nahi hai. Khaali ho to sheet me "RA bill GST nahi bhara" list me dikhega. App andaza nahi lagayega.
  - Mahina receipt ki tareekh se gina jayega.
  - Purani check ho chuki receipt me sirf yeh box bharna chhota badlaav maana jayega. History me likha jayega, par receipt dobara Checking me nahi jaayegi.
- **GST sheet:**
  - Rejected ya cancel hui entry sheet me nahi aayegi.
  - GST jama ki entry uske GST mahine me ginegi.
  - Sheet ka "bacha ya zyada" sirf jaankari hai. Asli return CA bharega.
- **Refund badalna:** sirf FY aur bank badlenge, rakam aur tareekh nahi. Rakam galat ho to aaj ka purana tareeka hi chalega.
- **Recent First:** Excel/PDF ka kram nahi badlega. Pasand har screen par usi device par yaad rahegi.
- **Pehle ke faisle wahi:**
  - Brotli aur dropdown abhi nahi.
  - Read-only company ki test entries nahi hategi.
  - 1 Jan ki raat wali jaanch 2 Jan ko hogi.
  - Retention ka niyam wahi: Recoverable Now = sirf Retention Due.
- **Purane plan:** pichhle manzoor plan waise hi safe rahenge. Unke khule kaam upar ke pockets me aa gaye hain, aur purani list git history me hai.
