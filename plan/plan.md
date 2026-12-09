# SitePe CA Module: Tally file airtight, CA ka sahi hisaab, RA bill GST (10 Dec 2026)

CA Master Book aur uski Tally file ko is tarah banana hai ki CA ki asli Tally mein kabhi double entry, galat ledger ya bina poochhe badlaav na ho. Har entry CA ke sahi accounting tareeke se jaaye.
Ye sab sirf CA module ke andar hoga. App ka apna hisaab, yaani aapka business logic, ek bhi jagah nahi badlega.

## Kiske liye
- **Owner:** tay karte hain kaunsi entries CA ko jaayein ("In Audit"), aur Tally ki settings ek baar set karte hain.
- **CA / accountant:** CA Master Book dekhta hai, Tally file leta hai, import karta hai aur pakka karta hai ki import ho gaya.
- **Receipt banane wale staff:** govt receipt mein RA bill ka GST bharte hain.

## Kaam ka tareeka (owner ka niyam)
- **Chhote, perfect pockets:** har pocket ek hi chhota kaam karega aur doosre pocket ko nahi chhuyega. Ek pocket poora sahi hone ke baad hi agla shuru hoga.
- **Jaanch:** har pocket mein 3–6 jaanch hongi. Jo jaanch 3 baar fail ho, wahin rukna hai.
- **Pehle wala kaam surakshit:** har pocket ke baad dekha jaayega ki pehle se bana kaam (hisaab, Checking, history, reports, aaj ki Tally file) bilkul waisa hi chal raha hai.
- **Saar:** har pocket ke baad 2–4 line ka saar milega.
- **Kuch hatana:** koi feature ya data hatane se pehle aapko bataya jaayega.
- **Kahan kaam hoga:** sirf Preview par (ST7301 / WA2606). Live, publish aur cron ko haath nahi lagega.
- **Jaldi nahi:** jo baat sirf aap bata sakte hain, wo "Aapke aane par" list mein jaayegi, aur us beech doosra pocket chalta rahega.

## Core features aur experience

### 0. Pehla niyam: aapka business logic waisa hi rahega
Ye sab bilkul nahi badlega:
- Dashboard, KPI, Profit, Ledgers, Checking aur Dues Book
- Govt receipt ki income (gross − retention)
- TDS/GST katauti ko kharcha maanna
- retention aane par income
- tax payment ko turant kharcha maanna
- Tax Office ke apne figures

CA ka hisaab sirf ek **alag nazariya (CA view)** hai, aur ye sirf CA Master Book aur Tally file mein dikhega. App ka data padha jaayega, badla nahi jaayega.

### 1. Tally file: airtight suraksha

**1a. Shuru mein sab band (ek baar ki setting):**
- **Tally start date:** is tareekh se pehle ki koi entry kabhi file mein nahi jaayegi. Jab tak ye date set nahi hogi, file download nahi hogi.
- **Tally company ki "Books beginning" date:** usse pehle ki date wala voucher file mein nahi banega.
- **Har section ka switch: "File se bhejo" ya "CA khud Tally mein karta hai".** Shuru mein **saare switch "CA khud karta hai"** par honge. Sirf wahi sections jaayenge jo Owner ya CA jaan-boojh kar on karenge. Sections ye hain:
  - Purchase bills
  - Party payments
  - Salary
  - Kharcha
  - Loan
  - FD/BG
  - TDS/Tax jama
  - Govt receipts
  - RA bill sale
  - Other income
  - Bank-Cash transfer

**1b. Ledger ka milaan, bina faltu naye ledger ke:**
- CA apni Tally se **ledger list (Tally ki XML file)** upload karta hai. App har SitePe ledger ko Tally ke exact naam se milata hai.
- Jo ledger nahi mila, uske do hi raaste hain:
  - Tally ki list mein se sahi ledger chunna.
  - Saaf tick lagana: **"Naya ledger banao"**, group ke saath.
- Jab tak har ledger ka faisla na ho, file nahi banegi.
- Masters file mein **sirf "naya banao" wale ledger** jaayenge. Party ke naye ledger mein GSTIN, state aur PAN bhi jaayenge.
- List upload na ho to naam haath se likh sakte hain. Lekin har naam ke aage tick zaroori hoga: "Ye naam Tally mein bilkul aisa hi hai".
- Voucher type ke naam bhi milaye jaayenge (Payment, Receipt, Journal, Purchase, Sales, Contra).

**1c. Har entry ka Tally register, taaki koi entry do baar na jaaye:**
- Har entry ki ek haalat hogi:
  - **Nahi bheji**
  - **File mein hai** (import ka intezaar)
  - **Tally mein gayi**
  - **Bhejne ke baad badli**
  - **Bhejne ke baad cancel hui**
  - **In Audit se hatayi**
- **Naya download** mein sirf "Nahi bheji" wali entries jaati hain.
- **Batch:** har download ek batch hai, jiska number, tareekh, kisne liya aur kitne voucher hain, sab likha hoga.
  - Wahi batch dobara download karne par **bilkul wahi file** milegi, same voucher ID ke saath.
- **Import ke baad CA pakka karega:** "Tally mein import ho gaya" dabayega aur Tally ka dikhaya "Created" aur "Errors" ka number likhega.
  - Number batch se mile to entries "Tally mein gayi" ho jaayengi.
  - Na mile to batch khula rahega aur farq dikhega.
  - CA "Import nahi kiya, batch radd karo" bhi chun sakta hai. Tab entries phir se "Nahi bheji" ho jaayengi.
- Ek waqt mein ek hi khula batch hoga.

**1d. Bhejne ke baad badlaav: Tally mein kabhi alter/delete nahi:**
- Jo entry Tally mein jaane ke baad badli, cancel hui ya In Audit se hatayi gayi, wo **"Sudhaar list"** mein aayegi. Saath mein dikhega ki pehle kya gaya tha aur ab kya hai.
- Har entry par CA ko ek raasta chunna hoga:
  - **"Sudhaar voucher banao":** pehle wale ka bilkul ulta voucher aur badli entry ka naya voucher. Dono nayi ID ke saath.
  - **"Tally mein main khud theek karunga":** entry handled maan li jaayegi.
- Jab tak chunaav na ho, wo entry kisi file mein nahi jaayegi.

**1e. Double entry ki doosri jaanch:**
- CA chahe to apni Tally ki **Day Book (XML)** upload kare. App har jaane wali entry ko Tally ki entries se milayega: same tareekh, rakam aur party.
- Jo milti-julti mili, wo **"Shayad CA pehle hi daal chuka"** mein aayegi aur file se apne aap bahar rahegi. CA khud "Ye alag hai, bhejo" dabaye, tabhi jaayegi.

**1f. File se pehle aur file ke saath:**
- File banne se pehle har voucher ki jaanch hogi:
  - debit = credit
  - tareekh Tally ki books ke andar ho
  - har ledger ka faisla ho chuka ho
  - voucher type ka naam mila ho
  - koi voucher number do baar na ho
  Ek bhi kami ho to file nahi banegi, aur wajah saaf dikhegi.
- Download se pehle tick zaroori: "Maine Tally ka backup le liya hai / pehle copy company mein try karunga".
- Zip ki read-me ki pehli lines Hinglish mein hongi:
  1. Backup lein.
  2. Tally mein Import › Configuration mein **"Overwrite voucher when a voucher with same GUID exists = Yes"** rakhein.
  3. Pehle Masters, phir Vouchers import karein.
  4. App mein "Import ho gaya" dabayein.
- File sirf Owner, ya Export haq wala CA le sakta hai. Har batch, pakka karna, radd karna aur setting ka badlaav history mein likha jaayega.

### 2. CA ka sahi hisaab (sirf CA view mein)
- **Govt receipt:** har naam wali katauti apne sahi ledger mein jaayegi, aaj ki tarah sab ek "other" ledger mein nahi.
  - Bank Dr (jo aaya)
  - TDS Receivable Dr
  - GST TDS Receivable Dr
  - Retention with Department Dr
  - Security Deposit with Department Dr
  - Labour Cess, Royalty Dr (Direct Expense)
  - Penalty / Time Extension Dr (Indirect Expense)
  - Baaki katauti Dr
  - Department (Debtor) Cr poore gross ka
- **RA bill sale (switch se, shuru mein band):**
  - Department Dr final gross
  - Works Contract Sales Cr bina GST rakam
  - Output CGST + SGST Cr, ya doosre state mein IGST

  Ye sirf tab banega jab RA bill GST bhara ho. Na bhara ho to "Nahi bheja" ke saath wajah dikhegi.
- **Retention wapas mili:** Bank Dr / Retention with Department Cr.
- **Tax Office ki payment:**
  - Income Tax → Advance Tax / Income Tax Paid (FY ke naam se, asset)
  - GST challan → GST Electronic Cash Ledger
  - TDS jama → TDS Payable
  - Byaaj / late fee / penalty (agar alag likha ho) → Interest & Late Fee on Taxes
- **Refund aaya:**
  - Income Tax refund → us FY ka Advance Tax ledger Cr
  - GST refund → GST Electronic Cash Ledger Cr
  - Security / EMD / retention refund → us deposit ka ledger Cr
  - Refund ka byaaj (agar alag ho) → Interest on Refund (income)
- **Purchase bill:** aaj jaisa (Purchase @ rate, Input GST, Party).
  - Supplier ka GSTIN na ho to bill nahi jaayega, wajah ke saath.
  - CA us party ko **"Unregistered, ITC nahi milega"** mark kar sakta hai. Tab GST kharche mein jud kar poora bill Purchase mein jaayega.
- **Contra:** bank se cash nikala, cash bank mein jama, wallet mein bank se paisa, ya ek bank se doosre mein. Aaj ye file mein nahi jaata.
- **Salary, staff advance, loan, FD, BG, party payment, payment ka TDS:** aaj jaisa hi.

### 3. Flexible settings (sirf CA module mein)
- Har ledger ka naam aur group
- Har section on/off
- Voucher type ke naam
- Voucher number: SitePe ka bheje, ya Tally khud de
- Unregistered supplier ka tareeka

### 4. RA bill GST bharna (sirf entry ki madad)
- Receipt form mein switch hoga: **"GST gross ke andar hai"** ya **"GST alag se jodo"**.
  - **Alag wale mein:** bina GST rakam + % se final gross apne aap banega.
- Save hamesha **final gross** hi hoga. Income, katautiyan aur pending nahi badlenge.
- Har site apni choice yaad rakhegi. % ke button 18, 12 aur 5 honge, saath mein "apna %". GST bharna zaroori nahi hai.
- **Govt ki GST katauti:** hamesha aap khud likhenge aur baad mein edit kar sakte hain. Saath mein sirf jaankari line dikhegi, jaise "= final gross ka 2%".
- **Checking:** sirf GST badla to Checking waisi rahegi. Final gross badla to aaj ki tarah dobara Checking mein jayegi.

### 5. GST Return Sheet sahi (sirf jaankari)
- **Har line mein:** final gross, bina GST rakam, %, RA bill GST, aur govt ki katauti.
- **Cancel hui receipt:**
  - Usi mahine cancel hui to sheet mein nahi aayegi.
  - Baad ke mahine mein, ya agle FY mein, cancel hui to us mahine mein **minus line** aayegi, asli mahine ke naam ke saath.
- **CA ka share:** sirf share ki gayi dates aur In Audit wali receipts dikhengi.
- **Opening GST TDS** ek hi baar dikhega.
- **Har mahina chun sakenge,** chahe us mahine sirf RA GST ho ya kuch bhi na ho.
- Bina GSTIN wala ITC alag line mein dikhega.
- Download sirf export haq walon ke liye.

## User flow
1. **Ek baar ki Tally setup (CA Master Book › Tally › Settings):**
   - Start date aur Books beginning date likhein.
   - Jo sections bhejne hain, unke switch on karein.
   - Ledger list upload karke milaan karein.
   - Voucher type ke naam milayein.
2. **Har mahine:**
   - CA Master Book › Tally kholein.
   - "Kya jaayega", "Nahi bheja" aur "Shayad pehle daal chuka" dekhein.
   - Backup ka tick lagayein, file download karein, Tally mein import karein.
   - App mein "Import ho gaya" dabakar Created/Errors ka number likhein.
3. **Kuch badla:** Sudhaar list mein har entry par "Sudhaar voucher banao" ya "Main khud theek karunga" chunein.
4. **Receipt banana:** site ki pichhli choice par switch milega. Final gross, GST aur katautiyan bharein, save karein.
5. **GST bharna:** Tax Office › GST › mahina › GST Return Sheet › Excel/PDF.

## UI/UX feel
- Aaj ka look aur naam wahi rahenge. Tally screen par upar ek **saaf haalat-patti** hogi: "Nahi bheji · File mein · Tally mein gayi · Sudhaar · Shayad pehle daal chuka".
- Settings ek seedhi checklist hogi. Har kadam hara hone par hi Download button khulega.
- Khatre ki baatein amber/laal box mein, saral Hinglish mein. Har "Nahi bheja" ke saath wajah.
- Receipt ka GST switch do bade pill buttons hoga, phone par aasaan.

## Implementation phases

### Phase 1 (abhi banega, MVP): chhote alag pockets
Har pocket sirf apni jagah chhuta hai. Owner ka kram (10 Dec): **pehle GST, phir Tally ki suraksha, phir CA ka hisaab.**

Progress: GST poora (G1–G4), Tally T1–T6 poora (10 Dec, Preview). Agla: CA hisaab A1.

**Tally suraksha:**
- **T1 Settings aur taala:** **Ho gaya** (CA sign-in settings sirf padh sakta hai, badal Owner / Export haq wala staff sakta hai).
  - start date
  - Books beginning date
  - section switch (sab band)
  - inke bina download band
- **T2 Ledger milaan:** **Ho gaya** (Tally XML, UTF-16 bhi; list me mila = Tally ki exact spelling; naya party ledger GSTIN/state/PAN ke saath). Tally ki ledger list upload, "naya banao" tick, voucher type ke naam. Masters file mein sirf naye ledger.
- **T3 Tally register aur batch:** **Ho gaya** (numbered batch, ek khula batch, same file, Created/Errors milan, radd = entries free).
  - sirf nayi entries
  - wahi batch = wahi file
  - "Import ho gaya" / "Batch radd"
  - ek waqt ek khula batch
- **T4 Sudhaar list:** **Ho gaya** (badli / cancel / hatayi; ulta voucher nayi GUID + original date, purchase ulta = Journal; naya voucher -v2 GUID; 'khud theek kiya'). bhejne ke baad badli, cancel hui ya hatayi entry ke liye ulta voucher + naya voucher, ya "main khud".
- **T5 Day Book milaan:** **Ho gaya** (Day Book XML; tareekh + rakam + party; SitePe GUID aur cancelled voucher nahi milaye; 'Ye alag hai, bhejo' / 'Haan, Tally me pehle se hai'). "Shayad pehle daal chuka" list, jo file se bahar rahegi.
- **T6 File ki aakhri jaanch:** **Ho gaya** (backup tick batch + download dono par; preflight: debit=credit, Books beginning, voucher number do baar; read-me Hinglish 4 step). backup tick, Hinglish read-me aur GUID setting ki salaah.

**CA ka sahi hisaab:**
- **A1 Govt receipt:** naam wali katautiyan apne sahi ledger mein.
- **A2 Tax payment aur refund:** sahi ledger mein.
- **A3 Unregistered supplier** ka option.
- **A4 Contra voucher** (bank / cash / wallet).
- **A5 RA bill sale voucher** (shuru mein band).

**GST:**
- **G1 RA bill GST switch:** andar / alag, site ki yaad, 18/12/5/apna %. **Ho gaya.** Site ki yaad isi phone/computer par rehti hai; edit hamesha "andar" par khulta hai taaki saved gross na badle.
- **G2 Govt GST katauti:** "kitna %" ki jaankari line. **Ho gaya** (final gross ka % aur, RA GST bhara ho to, bina GST rakam ka %).
- **G3 GST sheet: cancel ka niyam,** agle FY samet. **Ho gaya** (Tax Office GST mahine, Tax Office sheet aur CA sheet teeno me; minus line par "asli mahina").
- **G4 GST sheet ki baaki baatein:** **Ho gaya:** download sirf Export haq (reports.export.export) + receipt dekhne ka haq; FY ka har mahina chun sakte hain; opening GST TDS mahine me nahi, sirf ledger me ek baar; bina GSTIN ITC alag aur ghataya nahi (note ke saath); CA sheet sirf CA ki dates/sites ki entries se (cancel ki minus line us cancel entry ka hissa hai).
  - CA share
  - opening ek baar
  - har mahina chun sakna
  - bina GSTIN ITC
  - export haq

### Phase 2
- Site ko Tally mein **Cost Centre** ki tarah bhejna (on/off).
- Purchase credit/debit note ka voucher.
- Nayi Tally company ke liye opening balances ki file (shuru mein band).
- Tax Office ka "tax due" sirf Payment dekhne ke haq walon ko dikhe.
- GST sheet ko download se pehle screen par dekhna.

### Phase 3
- **Tally aur SitePe ka milaan report:** CA Tally ka Trial Balance upload kare, app har ledger ka farq dikhaye.
- Bihar ke bahar ke kaam: state-wise IGST aur govt ki alag % katauti ki report.
- GST sheet mein rate-wise mahine ka saar (GSTR-1 jaisa).

## Assumptions
- **Bilkul nahi badlega:** app ka apna hisaab, reports, Checking aur Tax Office ke figures. CA view sirf padhta hai.
- Tally file sirf **CA Master Book** se niklegi. Payment, Salary ya Bill module mein alag Tally button nahi banega. Aaj ka Tally feature hataya nahi jaayega, sirf mazboot hoga.
- Shuru mein saare section switch band honge, aur start date ke bina file nahi banegi.
- Ledger milaan ke liye Tally ki apni XML file (ledger list aur Day Book) li jaayegi. TallyPrime aur ERP 9 dono ise export karte hain.
- Sudhaar hamesha "ulta voucher + naya voucher" se hoga. File kabhi Tally ka voucher alter ya delete nahi karegi.
- "Overwrite = Yes" wali Tally setting sirf isliye hai ki galti se wahi batch dobara import ho to double na bane. Nayi entries hamesha nayi ID se jaati hain.
- RA bill sale voucher shuru mein band rahega, kyunki aaj CA RA bill khud daalta hai.
- Bihar ke andar ka department maana gaya hai, isliye CGST + SGST aadha-aadha. Doosre state ka ho to IGST.
- Tax payment ka jitna hissa (tax / byaaj / late fee) app mein likha hai, utna hi alag jaayega. Na likha ho to poora tax ledger mein jaayega.
- Cancel hui receipt: bhari hui return nahi chhedi jaati, sudhar agle mahine mein hota hai. Ise CA ke liye sabse surakshit maana gaya hai.
- Asli entries 1 January 2027 se shuru hongi, isliye Tally start date aam taur par 1 January 2027 ya CA ke bataye din se hogi.
