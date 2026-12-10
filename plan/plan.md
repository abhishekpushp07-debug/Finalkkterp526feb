# SitePe: Bache hue kaam poore karna (Phase 1 ke baad ka plan)

SitePe ek construction ERP hai: kharcha, receipts, salary, jama, Checking, CA/Tally aur client reports ek jagah.
Is plan mein Phase 1 ke baad bache sudhaar poore honge. Inka maksad hai: paisa sahi rahe, data surakshit rahe, aur screen par sach dikhe.

## Kiske liye
- **Owner aur super admin:** company ka munafa, Dashboard aur Company Analysis dekhne wale.
- **Accountant aur checker:** entry karne wale aur Checking karne wale.
- **CA:** login se ya secret link se Audit aur Tally lene wale.
- **Client** (jaise KKT, billpe.com ke button se): sirf apni sites ki reports padhne wale.

## Mukhya kaam aur anubhav

Kaam chhote alag pockets mein hoga. Ek pocket ka badlaav doosre ko nahi chhuega. Har pocket ke baad 3–6 jaanch hongi, aur jo pehle se chal raha hai woh waisa hi rahega.

### Pocket 1: Other Income delete se surakshit
- Jo Other Income entry Checking mein ek baar bhi dekhi gayi (checked, flagged ya rejected), woh kabhi delete nahi hogi. Edit se sahi hogi aur dobara Checking mein jayegi.
- Purani entries jo is niyam se pehle dekhi ja chuki thi, unki pehchaan unki history se hogi. Woh bhi surakshit rahengi.
- Aisi entry par Delete button dikhega hi nahi. Agar kahin se phir bhi koshish ho, to saaf sandesh dikhega: "Checking mein dekhi ja chuki entry delete nahi hoti, Edit se sahi kijiye".
- Bilkul nayi, kabhi na dekhi gayi entry pehle ki tarah delete ho sakegi, audit ke saath. Yeh pehle ka owner faisla hai.

### Pocket 2: Receipt ka GST % sahi jagah se
- Nayi receipt mein GST ka tarika aur % us site ki **sabse aakhri save ki gayi** receipt se aayega. Receipt ki tareekh se nahi.
- Purani tareekh ki receipt aaj save hui ho, to wahi aakhri maani jayegi.
- Site badalne par agar us site ki pichhli GST jaankari na mile, ya laane mein galti ho, to pichhli site ka GST nahi chipkega. Chhota sandesh dikhega: "Is site ki pichhli GST nahi mili, khud chuniye".
- Jaankari der se aaye aur tab tak gross likh diya gaya ho, to RA GST usi gross par sahi lagega. Agar user ne GST khud badal diya ho, to der se aayi jaankari use nahi badlegi.

### Pocket 3: Salary TDS ke bache cases (sirf CA/Tally)
Business ki Salary aur Bank books mein koi badlaav nahi hoga.
- **Ek hi period mein bank aur cash kist:** TDS ka Journal sirf bank (Audit) wale hisse par banega. Cash wala hissa Milaan mein kaaran ke saath dikhega. Kul jod payroll se paise tak milega.
- **Galat kist ulti hone ke baad nayi kist:** nayi kist kis tareekh par dikhegi, yeh **usi mahine** ke batch se tay hoga (kya woh mahina CA ko bheja ja chuka hai). Poori company ke aakhri batch se nahi.
- **CA ko bhejne ke baad TDS badla:** bheja hua Journal kabhi nahi badlega. Badlaav ki tareekh par purani rakam ka ulta Journal aur nayi rakam ka naya Journal banega.
- **Kist ke paise:** har kist ka site-wise batwara staff ledger ke batware se paise tak milega, payroll wale niyam se.

### Pocket 4: Company Other Income har jagah dikhe
- Company Analysis ki Other Income drilldown mein company-level ("kisi site ka nahi") entries alag line mein dikhengi.
- Dashboard par "Company Other Income" ki alag line hogi. Kisi site ki income ya kharche mein yeh nahi judegi.
- Milaan mein cash Other Income ka kaaran likha hoga: "Other Income (cash, Audit ke bahar)".
- Other Income list se seedha Edit ho sakega. Edit ke baad entry dobara Checking mein jayegi.
- Jis checker ke paas Checking ka right hai, use Checking mein Other Income dikhegi, sirf padhne ke liye. Use alag Other Income right nahi chahiye.

### Pocket 5: Dashboard apne aap naya ho
Yeh owner ka chuna hua tareeka hai.
- Dashboard khula ho aur koi doosra user save kare, to kuch seconds mein Dashboard ise pakad lega.
- Thodi der "Figure update ho rahe hain…" dikhega, phir naye figures aayenge. Purane aur naye figures kabhi mile-jule nahi dikhenge.
- Yeh sirf tab chalega jab Dashboard saamne khula ho. Har kuch second mein ek bahut chhota sawaal jayega, server par bojh nahi badhega.

### Pocket 6: Client Portal ka Run check aur saaf
- Farak aaye to kis party ya site ka farak hai, uska naam aur dono rakam dikhengi.
- Party-type aur aapas ki jaanch mein Bill aur Balance ke saath Paid aur Period Status bhi milaye jayenge.
- Koi report tick na ho, to Run check "sab theek" nahi kahega. Woh kahega "Koi report tick nahi hai".
- Owner ki Report check mein website ke figures alag se dobara padhe jayenge, taaki milaan pakka swatantra ho.

### Pocket 7: CA link par overdue jama ka sahi hisaab
- Wahi jama dikhegi jo share ki gayi period mein di gayi thi.
- Wapsi ya zabti sirf period ke ant tak ginee jayegi. Baad ki koi activity CA ko nahi dikhegi.
- "Overdue hai ya nahi" aur "kitne din se" aaj ki tareekh se ginee jayegi. Isse aaj overdue jama chhootegi nahi.

### Pocket 8: Chhote sudhaar
- Purani history mein jaanch tez ho, taaki delete jaanch dheemi na pade.
- Server shuru hone ke turant baad ka pehla save bhi doosre servers ko dikhe.
- Client Portal page keyboard se bhi chal sake.
- Current Status ki Excel file mein upar ke tiles bhi aayen.
- Sirf "Universal Book" wala client link bhi theek khule.
- Client Portal ki reports ko tez rakhne ke liye zaroori indexes.

### Pocket 9: Production ki jaanch (sirf padhna)
- Aapke Publish ke baad production ke log padhe jayenge:
  - Shared store (Upstash) ki naapi hui doori: kya woh 30 ms ke andar hai.
  - Speed ki chupchaap jaanch ka haal: kitne milaan hue, koi farak to nahi.
- Production mein kuch likha ya badla nahi jayega. Sirf report di jayegi.

## Upyogkarta ka safar
1. **Accountant:** Other Income daalta hai. Company-level entry sirf company ke munafe mein judti hai.
2. **Checker:** entry Checking mein dekhta hai. Uske baad woh entry delete nahi ho sakti, sirf Edit se sudharti hai.
3. **Accountant:** nayi receipt mein site chunta hai. GST % us site ki aakhri save ki gayi receipt se aata hai. Khud badla hua % kabhi nahi palatta.
4. **Owner:** Dashboard khula rakhta hai. Kisi aur ke save karte hi figures apne aap naye ho jaate hain.
5. **CA:** Tally leta hai. Salary TDS ke Journal kabhi peeche se nahi badalte. Har badlaav naye din ke ulte ya naye Journal se dikhta hai. Secret link par sirf share ki gayi period ki jama dikhti hai.
6. **Owner:** client ke liye Run check chalata hai. Farak ho to party ka naam aur rakam dikhti hai. Sab barabar ho to "Numbers barabar (N milaan)".

## UI/UX ka ehsaas
- Jaisa abhi hai, waisa hi rahega. Koi naya design ya nayi screen nahi.
- Sandesh chhote, saaf, Hinglish mein, bina technical shabdon ke.
- Jo cheez kisi ke right mein nahi, woh button dikhega hi nahi. Dabakar mana karne ka anubhav nahi hoga.
- "Figure update ho rahe hain…" jaisi halki sthiti dikhegi. Purane figures kabhi naye jaise nahi dikhenge.

## Kaam ke phase

### Phase 1 (abhi banega)
Pocket 1 se 9, isi kram mein. Pehle paisa aur data (1–3), phir dikhne wale (4–7), phir chhote sudhaar (8), aur aakhir mein production ki padhai (9).
- Har pocket alag rahega aur uski 3–6 jaanch hongi.
- Kaam sirf Preview mein hoga.
- Test entries sirf ST7301 / WA2606 mein hongi. Baaki sab companies sirf padhi jayengi.
- Koi data delete nahi hoga, aur raat ke jobs (cron) nahi chalaye jayenge.
- Phase 1 tab poora maana jayega jab:
  - Sabhi 9 companies mein screens aapas mein paise tak milein.
  - Save ke baad ki speed pehle jaisi ya behtar ho.
  - Client Portal ki jaanch poori paas ho.

### Phase 2 (baad mein)
- Save ke baad sirf us party ka dobara hisaab, poori company ka nahi.
- Bade load ka test.
- Slow 4G par pehli baar khulna 2.5 second mein.
- Shared store production mein tabhi, jab production ki apni naap 30 ms ke andar aaye.
- Raat ke jobs ki jaanch 2 January 2027 ke baad.
- 20 companies wale helper ka asli test, jab utni companies hon.

### Phase 3 (aage)
- Database ka bantwara.
- India mein hosting.
- 10 lakh staff ke liye taiyaari.

## Maanyataayein (bina pooche liye gaye faisle)
- **Dashboard:** dusre ke save par figures apne aap naye honge. Bas yahi owner ne chuna; baaki sab faisle niche ke hain.
- **Other Income delete:** sirf woh entry delete ho sakti hai jo kabhi Checking mein nahi dekhi gayi. Dekhi gayi entry hamesha Edit se sudhregi.
- **"Aakhri save ki gayi receipt":** save hone ke samay se tay hogi, receipt ki tareekh se nahi.
- **Pichhli GST na mile to:** form khaali rahega aur sandesh dikhega. Kisi aur site ka GST nahi bhara jayega.
- **Salary TDS:** sab niyam sirf CA/Tally ke liye hain. Bheja hua Journal kabhi nahi badlega. Har sudhaar naye din par ulte ya naye Journal se hoga.
- **CA link ki jama:** "di kab gayi" aur "wapas kab aayi" share ki gayi period tak, "overdue" aaj ki tareekh tak.
- **Checker ko Other Income:** Checking ke right se, sirf padhne ke liye.
- **Speed switch:** pehle jaisa sirf CEO (platform owner) ke paas rahega, kyunki woh sab companies par lagta hai. Company super admin ko nahi milega.
- **Speed:** ek hi milaa-jula switch rahega, har tareeke ka alag switch nahi.
- **Client Portal mein leak mile to report rokna:** pehle ki tarah hi rahega (pehle ka owner faisla).
- **Production:** sirf padha jayega, kuch likha nahi jayega. Publish aap hi karenge.
- **Paid cheezein:** koi paisa lagne wali cheez (naya server, store, hosting) is phase mein nahi li jayegi.
