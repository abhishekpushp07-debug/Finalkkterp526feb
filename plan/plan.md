# SitePe: Baaki kaam ki poori list (master list, 7 Dec 2026)

Yeh SitePe ke har bache hue kaam ki ek jagah list hai, kram aur haalat (status) ke saath, taaki fork ke baad kuch na chhoote.
Har kaam ek chhota, alag pocket hai. Ek pocket doosre ko nahi chhoota. Live par kuch bhi tabhi jaata hai jab owner publish kare.

## Kiske liye
- **Owner:** dekhta hai kya bacha hai, kis kram mein banega, aur kahan uska faisla ya Live par uska ek kadam chahiye.
- **Fork ke baad aane wala agent:** isi list se kaam uthata hai. Kharcha ke niyam `/app/plan/plan_kharcha_ek_niyam_2026-12-07.md` se lega (owner ka manzoor plan, poora safe rakha hai). Contractor Deals ka kaam `/app/plan/plan_contractor_deals_2026-12-07.md` mein hai.

## Core features aur experience (poori list)

### A. Abhi tak poora hua (Preview mein; Live par owner ne publish kar diya)
- **Kharcha Pocket 1:** supplier advance sirf jaankari, Total Expense se bahar.
- **Contractor Deals C1–C7:**
  - Ek contractor ke kai deal, ek hi Work par bhi.
  - Stage haath se ya Work Programme se.
  - Bina deal ki entry apne aap deal mein, aur "Fix deals" jagah.
  - Payment aur wallet par deal chunna; har deal ka ledger aur poora ledger.
  - Labour Register ke clickable total, Bill banao.
  - Old Deals tab hata.
  - Live mein ab tak pakka nahi hua; neeche B1 dekhiye.

### B. Agla kaam, kram mein (agent banayega)
1. **Live jaanch: Contractor Deals (sirf padhna, kuch nahi badlega)**
   - Jo galti owner ne Live par dekhi thi (Register se bana bill subcontract card par nahi dikhta tha), woh ab theek dikhe.
   - Purane bills ka link bhi jud gaya ho.
   - Deals aur ledger ke number poore contractor ledger se milein.
   - Purane deal abhi Live par bache hain ya nahi, aur kitne bill unke saath hain.
   - Natija owner ko 2–4 line mein. Phir owner khud Subcontract tab mein "Purane deal hatao" dabata hai (wajah ke saath).
2. **Baaki list ka milaan (sirf padhna, koi code nahi):** neeche D aur E ka har purana kaam Preview ke code aur notes se jaancha jaayega: **ho gaya / abhi khula / ab bekaar**. List usi hisaab se saaf hogi. Misaal: "Rejected kist bill 'bill bana' mein ginta hai" shayad Old Deals hatne se khatam ho chuka hai.
3. **Kharcha Pocket 2:** supplier ka bina-bill challan baaki mein judega. Peela rang (bina-bill challan) aur laal (unchecked) ledger, dues reports aur Current Status drilldown mein.
4. **Kharcha Pocket 3:** contractor, subcontractor, bank, govt aur naye types ki har payment (bank + wallet, advance samet, Payment + TDS ki poori rakam) kharcha banegi. ST7301 mein lagbhag ₹6,55,777 judega. Deal chun kar di gayi payment bhi isi tarah ginegi; deal sirf ledger ka hissa batata hai.
5. **Kharcha Pocket 4:** staff. Salary jo di + advance (wapsi minus) + wallet se diya + salary TDS jama = kharcha. "Salary bani" sirf baaki mein.
6. **Kharcha Pocket 5:** lender (party aur bank).
   - Sirf diya hua byaaj kharcha.
   - Bina loan chune lender ko saadi payment band.
   - Ledger aur Insights mein lender block.
7. **Kharcha Pocket 6:** milaan. Purani P&L ginti (Site Performance, Profit Settings) bhi isi niyam par aayegi, aur har screen ka number ek-doosre se milega.
8. **Kharcha Phase 2, har type ka apna hisaab** (ek model = ek pocket):
   - Payment ka prakar (Payment / Advance / Jama), "Jama wapas" entry, aur "Jama (wapas lena hai)" line.
   - Challan sirf Supplier ka. Party Types mein "hisaab ka tareeka" ka switch (aaj yeh switch app mein nahi hai).
   - Transporter: Trip register aur Trip se bill.
   - Kiraya: register aur har mahine apne aap banne wala agreement.
   - Consultant: Fee entry aur Fee agreement.
   - Govt demand.
   - Reports: Insights grouping, card par baaki ki lines, Dues book ke naye column.
   - Wallet ka category kharch Checking Dashboard mein.
9. **Kharcha Phase 3:** Cumulative real kharcha (sirf dikhane ke liye), card, Insights tab aur reports mein.

### C. Live par owner ke kadam (agent Live nahi badal sakta)
- Contractor Deals: "Purane deal hatao" dabana (B1 ke baad).
- Har bade pocket ke baad publish. Phir agent Live ko sirf padh kar jaanchega.
- Asli phone par: Slip PDF WhatsApp par bhejna; Checking ke 50 cards; Home aur Payments ek baar kholna.
- Raat ke kaam Live par: photo-night 2:30 AM IST, subah ki mail, backup se wapas laana (yeh Preview mein sabit nahi ho sakte).
- CA: company ka GSTIN save karna, asli CA ke liye link banana, Audit total aur Bank Book seal dekhna.
- Client Portal (January): Krishna Kant Thakur company sign-up aur KKT Constructions client, `LIVE_CLIENT_SETUP.md` ke hisaab se.

### D. Aapka faisla chahiye (owner ke kahe bina in par kaam nahi)
1. Bill par Individual TDS jama: aage ki tareekh daali ja sakti hai, aur cancel nahi hota.
2. Rejected P2 cancel entry "Correct and send again" mein atki rehti hai.
3. CA Master Book mein P2 bank / UPI paise ke liye Bank Book check line.
4. BG / FD ka minimum FD %.
5. Rejected kist bill "bill bana" mein ginta hai. B2 ke milaan mein shayad bekaar nikle.
6. Deep API Audit.
7. Preview ke purane test data hatana (`memory/open_items.md`).
8. CEO login: company code chhote aksharon mein ho to form se login fail hota hai (login ka badlaav, owner ki haan chahiye).
9. `memory/test_credentials.md` repository mein rahe ya nahi.
10. Purani record-only PC entries ko Factory wallet se jodna.
11. Budget rework: tareekh ki range, "Provide Budget" jagah, aur company-level "Special Expense". Design se pehle aapki baat chahiye. Budget ka "PC" head kya naye site-wise PC jaisa hi hai?
12. Employee tracking: kisne kya check kiya, P2 poora Checking mein, roz kitni der kis screen par, 7 ghante se kam par laal alert. Kaun dekhe, idle ka niyam, kaam ke din.
13. "PC" site-wise, individuals ke liye. Aap samjhayenge.
14. Live par khaali duplicate company KK5528: aap kaunsi company chalate hain (19 Nov ka sawaal; milaan mein pakka hoga ki abhi bhi khula hai ya nahi).

### E. Purane khule kaam (memory ke hisaab se khule; B2 ke milaan ke baad kram se, ek-ek pocket)
- **Raat ke kaam:** monthly book ki raat wali line "running" mein atki reh jaati hai (sirf hisaab-kitaab, book subah ban jaati hai).
- **Speed:**
  - Report check pehli baar 2.0 s (lakshya 0.5 s).
  - Monday mail mein slow report ki line nahi bani.
  - Checking ke indexes; brotli files.
  - Dropdown kholne mein ~310 ms (dheeme phone par).
  - Dues Book mein lender ledger ek saath.
  - Live par server workers ki ginti: platform ka sawaal, Emergent support ko bheja hua.
- **Site inactive:**
  - Pre-image proof galat pass hota hai.
  - Purana status-change raasta band (410) karna.
  - Inactive sites wale reports ki regression jaanch.
- **17-point list ke bache kaam:**
  - Govt Receipt save end to end.
  - Budget mein pichhli tareekh ki entry.
  - Current Status mein BG/FD detail.
  - Dashboard par P2.
  - Aggregate All ki tareekh range.
  - WP mein GET par 423 aaye to dobara koshish.
- **Reports:**
  - Bache reports mein Excel/PDF + tareekh (Part B1).
  - Drilldown popups bade aur aaram se padhne layak (Part C).
  - Cash Day Book "All Time".
  - Salary slip mein wallet chunna.
- **Checking:** P2 entries poori tarah Checking mein.
- **CA:**
  - CA portal `part=out` par mana kare.
  - CA Master Book ke buttons ki screen par doosri jaanch.
  - Ek asli TDS jama entry se "TDS deposited" ki jaanch.
- **Android owner app:** pipeline mein "Total Party Dues" bina type ke 500 deta hai. App khud abhi bana nahi hai.
- **Masters Phase 1** (21 Nov ki list, haalat milaan mein pakki hogi):
  - Item ki pehchaan ki chain (Category → Unit → Item → Party).
  - Purani Mappings hatana.
  - Unit family ke hisaab se stock.
- **Tests aur chhoti baatein:**
  - Purane tests jinke number purane ho gaye: backups / lender trace, entry documents, access regression, section count.
  - S1 supervisor par bina nuksaan wala console 403.
  - Frozen /company-report phone (360) par ~5 px bahar.

### F. Baad ke kaam / ideas (abhi maange nahi gaye; aapke kehne par hi)
- **Voice entry (ElevenLabs):** naya kharcha aur naya key lagega. Kharcha ka kaam poora hone ke baad.
- **Tez cache paas ke region mein** (Upstash, Live Oregon mein hai): naya kharcha lagega. Aaj door hone ke kaaran MongoDB hi chal raha hai.
- **Contractor:**
  - Har deal ka PDF statement contractor ke liye.
  - Owner app mein deal ledgers.
- **CA / GST:**
  - GSTR-2B match.
  - TDS 26Q sheet.
  - CA link WhatsApp button.
  - GST summary maal vs charges.
  - Party-wise purchases ka Excel.
- **Payroll:** PF / ESI jama, TDS sections, 24Q, Form 16.
- **Universal Book:**
  - "Meri usual order" mein chuni site cards bhi save hon.
  - Desktop par drag se order badalna.
- **Photos Phase 2:**
  - 2 minute ka private photo link.
  - Archive ke liye sasti storage.
  - Atki photo ke liye "try again".
- **Client Portal baad mein:**
  - WhatsApp pack.
  - Photos ka switch.
  - Owner website / Android mein client filters aur logs.
- **Tracking:** is quarter vs pichhle quarter ki tulna.
- **Date picker:** Tracking / Budget par saada date box ki jagah calendar (sirf dikhawat).

## User flow
1. Owner yeh list haan karta hai, phir fork karta hai.
2. Agent B1 se shuru karta hai aur B ke kram mein chalta hai. Har pocket se pehle Pehle / Baad dikhata hai.
3. Har pocket Preview mein banta hai aur alag se test hota hai. Owner ko 2–4 line ka saar milta hai.
4. Kharcha ke pockets mein agla pocket owner ke "aage badho" ke baad hi shuru hota hai (manzoor plan ka niyam).
5. D ki list ka koi bhi kaam tabhi shuru hota hai jab owner us par faisla de. C ke kaam owner khud karta hai.
6. Koi nayi dikkat aaye to agent pehle poochhta hai: Preview par ya Live par?

## UI/UX feel
- Aaj ki screens, naam aur buttons waise hi rahenge. Sirf wahi jagah badlegi jo pocket ka kaam hai.
- Naye hisse aaj ke Labour Register / Subcontract jaise saaf, chhote aur phone par aasaan.
- Rang ka niyam: laal = unchecked, peela = bina-bill challan, halka grey = "sirf jaankari, jod mein nahi".
- Saare shabd saral Hinglish mein.

## Implementation phases

### Phase 1 — Ab (fork ke baad)
- B1: Live jaanch, Contractor Deals (sirf padhna).
- B2: baaki list ka milaan (sirf padhna).
- B3–B7: Kharcha ka Ek Niyam ke Pocket 2 se 6, har pocket owner ke "aage badho" ke saath.

### Phase 2 — Phir
- B8: Kharcha Phase 2, har type ka apna hisaab, ek model = ek pocket.
- B9: Kharcha Phase 3, Cumulative real kharcha.

### Phase 3 — Uske baad
- E ke khule kaam, B2 ke milaan ke baad kram se.
- D ke kaam, sirf owner ke faisle ke baad.
- F ke ideas, sirf owner ke kehne par.

## Assumptions (jo faisle bina pooche liye gaye)
- **Pehle ka manzoor kharcha plan** `/app/plan/plan_kharcha_ek_niyam_2026-12-07.md` mein jaisa tha waisa safe rakha gaya hai. Uske niyam, udaharan aur rokein nahi badle. Yeh list sirf kram aur haalat batati hai.
- **Deal Band karne par** uske stage apne aap band nahi honge (owner ka faisla, abhi jaisa).
- **Live sirf padha jaata hai.** Live par data owner ke publish aur owner ke button se hi badalta hai. Purane deal Live par tabhi hatenge jab owner "Purane deal hatao" dabaye. Us waqt unke bill Rejected ho jaayenge, yaani kahin nahi ginenge.
- **D aur E ki haalat** memory notes se li gayi hai aur B2 mein pakki hogi. Jo pehle hi ho chuka nikle, woh list se hat jaayega, aur kaam dobara nahi hoga.
- **Speed, Masters aur Reports ke purane kaam** Kharcha ke kaam ke baad aate hain. Agar inmein se koi asli entries (1 Jan 2027) se pehle zaroori lage, to agent owner se poochhega.
- **Naye kharche wale kaam** (voice, tez cache) owner ki alag haan ke bina shuru nahi honge.
- Test hamesha Preview ki test company ST7301 par hoga (wallet ke liye WA2606). Har pocket ke baad alag testing.
