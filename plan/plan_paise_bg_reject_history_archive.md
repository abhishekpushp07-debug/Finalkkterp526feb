# (Archive, 2026-12-03: pehle /app/plan/plan.md tha; naye Client Portal plan ke liye yahan rakha gaya. Text bilkul wahi hai.)

# SitePe: paise tak sahi rakam, BG–FD niyam, Masters edit/delete, Reject ka 2nd Opinion raasta, Ultra Global History

Har rakam app mein paise tak bilkul wahi dikhegi jo entry mein daali gayi thi: na round off, na chhota karke. BG bina FD ke nahi banega. FD, BG aur saare Data Masters mein Edit/Delete aayega aur har kaam ki history banegi.
Reject hui entry apne aap 2nd Opinion mein jayegi. Wahan bhi reject hui to har hisaab se hat jayegi, aur sab reject ek hi screen par filters ke saath milenge. Global History har vyakti ka har khola hua page aur har kaam dikhayegi, Owner ka bhi.

## Kiske liye
- **Owner aur Super Admin:** poori history, saare reject, aur masters, FD aur BG ka control.
- **Checker (Checking right wale):** pehla reject, aur 2nd Opinion mein final faisla.
- **Entry banane wale staff:** apni reject hui entries dekh sakenge. Lambe popup form beech mein band hone ka dar nahi rahega.

## Core features aur experience

### 1. Har rakam paise tak, poore app mein (Owner ka niyam: "Always perfect, no manipulation")
- **Rakam:** har screen, list, card, popup, report, PDF, Excel, CSV, print aur mail mein ₹ rakam hamesha 2 decimal tak dikhegi, jaise ₹8.49, ₹8.50, ₹1,23,456.75.
- **Rate aur quantity:** jitne decimal daale gaye, utne hi dikhenge, jaise 8.5, 8.49, 12.125.
- **Kuch bhi chhota nahi hoga:** "₹1.2 L" ya "₹3 Cr" jaisa chhota roop kahin nahi aayega, poori rakam aayegi. Card mein jagah kam ho to number agli line mein jayega ya thoda chhota likha jayega, par kata nahi jayega.
- **Challan ka bug theek hoga:**
  - Entry ke waqt, save ke baad list mein, detail mein, Checking popup mein, Edit mein, aur challan se bane Bill mein rate aur Grand Total ek jaisa aur paise tak sahi dikhega.
  - Aaj ka galat dikhna sirf dikhane ki galti hai. Save hui rakam sahi hai: approval ke baad Edit mein rate sahi dikhta hai, yahi iska saboot hai.
  - Isliye kisi entry ka asli number nahi badlega.

### 2. Challan list ek nazar mein
- Laptop aur desktop par list ke saare columns ek saath dikhenge, bina daayein-baayein scroll ke.
- Column chhote aur do line wale banenge:
  - Company No ke neeche System No.
  - Party ke neeche Site.
  - Challan No ke saath Vehicle No.
  - Status aur Check ek hi khane mein.
- Phone par list pehle ki tarah card ke roop mein rahegi.

### 3. Popup sirf cut (X) se band ho
- Jis popup mein bharne wale khane hain (New Party, New Bank, BG/FD form, Charge, Master add/edit, aur saare aise popup), woh bahar click karne se ya Esc dabane se band nahi hoga.
- Band sirf X, Cancel ya Close dabane se hoga, taaki aadhi bhari entry gum na ho.
- Chhoti dropdown list aur tareekh chunne wala calendar pehle ki tarah bahar click karne par band honge, kyunki unme kuch bhara nahi jaata.

### 4. BG ke naye niyam (Very important)
- **FD zaroori:** naya BG bina Linked FD ke save nahi hoga.
- **Linked FD ki list mein kya aayega:**
  - Company ki saari chalti FD jo kisi BG se judi nahi hain.
  - FD kisi bhi bank ki ho sakti hai.
  - Sirf wahi FD jo BG ki chuni hui site ki hai.
- **Site ka niyam:** FD aur BG ki site ek honi chahiye. Site badalne par chuni hui FD hat jayegi.
- **Bank ka niyam:** bank alag ho sakta hai, isliye aaj wala "BG ke bank ki hi FD dikhe" niyam hatega.
- **Koi FD na mile to:** sandesh aayega "Is site par koi khaali FD nahi hai. Pehle FD banaiye", saath mein FD page ka link.
- **Ek FD, ek BG:** ek FD ek hi BG se judegi.
- **BG ka Purpose (zaroori):** list Data Masters ke naye tab **BG Purposes** se aayegi. Shuru mein yeh 6 honge, isi kram mein:
  1. Tender
  2. Performance Guarantee
  3. APG
  4. Material Advance
  5. Retention Swap
  6. Others
- "Others" chunne par ek chhota note likhna zaroori hoga.
- Purpose BG list, BG detail aur BG reports ke filter mein dikhega.

### 5. FD aur BG mein Edit aur Delete
- **Kaun:** FD/BG list aur detail mein Edit (FD & BG ka Edit right) aur Delete (FD & BG ka Delete right).
- **Edit:** jo kuch banate waqt bhara tha, sab badla ja sakta hai. Naye entry wale saare niyam lagenge (site same, FD khaali, lien FD se zyada nahi).
- **Delete:**
  - Pehle reason maanga jayega, phir bada Yes/No box aayega.
  - Entry har list aur har hisaab se hat jayegi, par mitegi nahi. History mein hamesha rahegi.
- **Delete kab nahi hoga (saaf wajah ke saath):**
  - FD kisi BG se judi hai: pehle BG ki FD badliye.
  - FD tooti, band ya release ho chuki hai.
  - BG par charges lage hain ya BG band ho chuka hai.
- Har Edit/Delete Checking mein jayega aur history mein purana aur naya value dikhega.

### 6. Data Masters: har tab mein Edit aur Delete, aur history
- **Tabs:** Units, Item Categories, Services, Kharch Categories, Vehicles, Labour, Equipment, HSN Codes aur naya BG Purposes. Har line par Edit aur Delete hoga (masters ke apne rights ke hisaab se).
- **Delete ka matlab:**
  - Woh cheez nayi entry ki list mein nahi aayegi.
  - Purani entries mein uska naam aur unki rakam bilkul nahi badlegi.
- **Delete kab rukega:** agar woh kisi doosre master mein abhi bhi lagi hai (jaise Unit kisi Item Category mein ticked hai), to delete nahi hoga aur batayega kahan lagi hai.
- **Kabhi delete nahi honge:** "Payment" kharch category aur "Others" BG purpose.
- **History:** har add, edit aur delete ki history banegi, Owner aur Super Admin ki bhi: kisne, kab, kya badla (purana → naya). Har line aur har tab par History button hoga.

### 7. Reject ka naya raasta (Very important)
- **Pehla Reject:**
  - Checker reason likh kar Reject karta hai. Entry apne aap **2nd Opinion** tab mein chali jaati hai.
  - Wahan dikhega: "Rejected once", kisne kiya aur reason.
  - Is waqt data mein kuch nahi badlega.
- **2nd Opinion ka faisla:** Checking right wala koi doosra vyakti hi karega. Entry banane wala aur pehla reject karne wala yeh faisla nahi kar sakte.
  - **Verify:** entry normal checked ho jaati hai.
  - **Final Reject:** reason zaroori hai.
- **Final Reject ke baad:**
  - **Nayi entry** (Bill, Challan, Payment, Expense, Receipt, P2, Salary, Loan, stock, wallet, FD/BG banana, waghaira):
    - Har jagah se hat jayegi: individual ledger, party ledger, bank book, wallet, stock, site kharch, reports aur saare totals.
    - Entry khud mitegi nahi. Rejected screen aur history mein rahegi.
  - **Badli hui entry (Edit):** entry apne purane value par wapas aa jayegi.
  - **Haal badalne wale kaam** (FD todna/band/release, BG band, P2 deal cancel, collection cancel, TDS deposit cancel, aur aise saare kaam):
    - Check hone tak FD/BG/deal ka haal nahi badlega. Woh "Band karne ki maang: check baaki" dikhayegi.
    - Verify par hi haal badlega aur paisa maang wali tareekh se chalega.
    - Final reject par maang khatam ho jaati hai aur FD/BG pehle jaisi khuli rehti hai.
- **Aaj ki rejected entries:** jo entries aaj "rejected" hain (purane niyam se), woh apne aap 2nd Opinion mein aa jayengi. Jab tak koi faisla na kare, unki rakam nahi badlegi.
- **Sab entry types ki jaanch:** har entry type ko jaanch kar likha jayega ki uska "pehle jaisa haal" kya hai, taaki koi type chhoot na jaye.

### 8. Rejected screen: saare reject ek jagah
- **Do tab:**
  - **Rejected once (2nd Opinion mein):** jinka final faisla abhi baaki hai.
  - **Finally rejected:** jo final reject ho chuki hain.
- **Filters:** entry ka type, site, party, kisne banayi, kisne reject ki, entry ki tareekh, reject ki tareekh, rakam ki range, aur number ya reason se search.
- **Upar ginti aur kul rakam.** Jo dikh raha hai uska Excel/PDF.
- **Kaun kya dekhega:**
  - Owner, Super Admin aur Checking right wale: apni sites aur apne rights ke andar sab.
  - Entry banane wala: sirf apni reject hui entries, taaki use pata chale entry kahan gayi.

### 9. Ultra Global History
- **Har vyakti ka har kaam, ek timeline mein.** Owner aur Super Admin bhi shamil hain.
  - **Aana-jaana:** Sign in, Sign out, galat PIN.
  - **Kya khola:** kaunsa page khola aur kitni der rahe; kaunsi entry kholi (jaise kaunsa Bill ya Challan); kaunsi report kis filter ke saath kholi.
  - **Kya bahar nikala:** Download, Print, Export.
  - **Entry ke kaam:** Add, Edit (har khane ka purana → naya), Delete, Approve, Convert.
  - **Checking ke kaam:** Verify, Tag for Review, Reject, 2nd Opinion faisla.
  - **Settings ke kaam:** rights/settings badalna, phone Link/Unlink, Lock/Open.
  - **Android app:** app ("धर्म") se kholi gayi reports bhi dikhengi, "Android app" nishaan ke saath.
- **Filters:** vyakti (kai ek saath), kaam ka type (kai), module (kai), site (kai), party, entry number, tareekh aur samay ki range (Aaj, Kal, Is hafte, Is mahine, apni range), web ya Android app, aur kisi bhi shabd se search. Filter save karke dobara chalaye ja sakenge.
- **Chaar tarah se dekhna:**
  - **Timeline:** sab kuch samay ke kram mein.
  - **Vyakti ka din:** ek vyakti ne ek din mein kya-kya kiya, kram se aur kitni der.
  - **Entry ki kahani:** kisne banayi → kis-kis ne kholi → kisne badla → kisne check ya reject kiya.
  - **Saar:** kaun sabse zyada khol raha hai, kaun sabse zyada badal raha hai, kis module mein sabse zyada kaam ho raha hai.
- **Tez:** 50-50 karke aata jayega aur neeche scroll karte hi agla aayega. Saalon purani history mein bhi search chalega.
- **Excel/PDF** mein wahi aayega jo filter mein dikh raha hai.
- **History koi badal ya mita nahi sakta,** Owner bhi nahi. PIN, code aur token kabhi nahi dikhenge.
- **Kaun dekhega:**
  - Owner aur Super Admin sab dekhenge, ek-doosre ka bhi.
  - Baaki log entry ki apni History button se sirf us entry ki history dekhenge, jaise aaj (History right ke saath).

### 10. Pichli baat (Android app page)
- Unlink, Cancel aur Unlink all par bada Yes/No box aayega. Yeh bhi sirf No ya X se band hoga.
- Owner ke liye **Download guide (.zip)** button aayega, START-HERE note ke saath. Guide mein naya Unlink rule likha jayega.
- GitHub ke liye: chat ke "Save to Github" se `docs/owner-app/` folder ka link builder ko diya ja sakta hai.

## User flow
1. **Challan:** staff rate 8.49 daalta hai. Save ke baad list, detail, Checking aur Bill mein ₹8.49 aur sahi Grand Total paise tak dikhta hai.
2. **BG:** Owner naya BG banata hai, site chunta hai, us site ki khaali FD (kisi bhi bank ki) chunta hai, Purpose chunta hai aur save karta hai.
3. **Galti theek karna:** Owner FD ya BG kholta hai aur Edit ya Delete karta hai. Delete se pehle reason aur bada Yes/No aata hai. Badlav history mein dikhta hai.
4. **Masters:** kisi bhi tab mein line ke aage Edit ya Delete. History button se kisne kya kiya dikhta hai.
5. **Reject:**
   - Checker A Bill reject karta hai, Bill 2nd Opinion mein jaata hai.
   - Checker B dekh kar Verify karta hai, ya Final Reject karta hai.
   - Final Reject par Bill har hisaab se hat jaata hai aur Rejected screen mein dikhta hai.
6. **FD todna:** staff FD todne ki entry daalta hai. FD "Band karne ki maang: check baaki" dikhati hai. Verify par FD tootti hai, final reject par khuli rehti hai.
7. **History:** Owner Global History kholta hai, "Ramesh, Kal" chunta hai aur dekhta hai Ramesh ne kab kya khola aur kya badla.

## UI/UX feel
- App ka abhi wala look aur rang wahi rahenge. Sirf naye hisse usi andaaz mein judenge.
- Rakam saaf, seedhi line mein, paise ke saath. Badi rakam ke liye card mein number agli line mein jayega, kata nahi jayega.
- Khatre wale kaam (Delete, Final Reject, Unlink) par bada saaf Yes/No box: Yes laal, No saada.
- Rejected aur History screens par upar filters, beech mein ginti aur kul rakam, neeche list. Phone par bhi poore filters milenge.
- Saare labels English mein.

## Implementation phases
Har phase pichle phase ki jaanch poori hone ke baad banega. Pehle se bani cheezon ko (rakam, rights, sign in, purani entries) nahi chhuna hai. Kaam chhote alag-alag hisson mein hoga taaki ek hissa doosre ko na bigaade.

- **Phase 1 (MVP, abhi banega):**
  - Poore app mein paise tak rakam aur Challan ka bug.
  - Challan list ek screen mein.
  - Popup sirf X se band.
  - BG ke naye niyam (FD zaroori, khaali FD, same site, koi bhi bank) aur BG Purposes master.
  - FD/BG Edit + Delete.
  - Data Masters ke saare tabs mein Edit + Delete + history.
  - Android app page ka Yes/No aur Guide zip.
- **Phase 2:**
  - Reject ka naya raasta: pehla reject 2nd Opinion mein, final reject har hisaab se hatana, Edit ka wapas purane par aana, FD/BG aur aise kaamon ka check tak haal na badalna.
  - Aaj ki rejected entries 2nd Opinion mein.
  - Rejected screen filters ke saath.
- **Phase 3:**
  - Ultra Global History: har khola hua page, entry aur report; har kaam; chaar tarah ke view; saare filters; Excel/PDF; Android app ke kholne ka record bhi.

## Assumptions (bina pooche liye gaye faisle)
- **Rakam:** "Poore app mein paise tak" ka matlab hai Lakh/Crore wale chhote roop bhi hatenge, har jagah poori rakam aayegi. Kisi entry ka save hua number nahi badlega, sirf dikhane ka tareeka badlega.
- **Challan list** laptop/desktop par bina scroll ke banegi. Phone par card wali list rahegi.
- **Popup:** Esc bhi popup band nahi karega. Dropdown aur calendar pehle jaise rahenge.
- **BG:**
  - Purane BG jinme FD nahi hai, waise hi rahenge. Unhe Edit karte waqt FD zabardasti nahi maangi jayegi.
  - Linked FD list mein "record only" wali FD bhi aayegi, "Record only" nishaan ke saath.
  - Ek FD sirf ek BG se judegi.
  - Purane BG ka Purpose "—" dikhega.
- **BG Purposes:** 6 tayyar milenge. Owner naye jod sakta hai aur naam badal sakta hai. "Others" hamesha rahega.
- **FD/BG Delete:** sirf list se hatna hai, mitna nahi. Charges wale BG aur tooti/band FD delete nahi honge.
- **Data Masters** ka matlab Data Masters page ke tabs hain. Items aur Parties ke apne alag page is kaam mein nahi hain.
- **Final Reject wapas nahi hoga.** Galti theek karne ke liye nayi entry banegi.
- **Final reject ke baad entry har hisaab se hategi.** Sirf party ledger se nahi, taaki bank, stock aur ledger aapas mein milte rahein.
- **"Check tak haal na badle"** wala niyam haal badalne wale kaamon par lagega (FD todna/band/release, BG band, cancel wale kaam). Naye Bill, Payment jaisi entries pehle ki tarah turant hisaab mein aayengi aur final reject par hategi.
- **History** hamesha rakhi jayegi, kuch purana mitaya nahi jayega.
- **Sab Preview mein banega.** Live par Owner ke deploy karne ke baad hi jayega. Aaj ki rejected entries ko 2nd Opinion mein laana Live par deploy ke baad apne aap hoga.
