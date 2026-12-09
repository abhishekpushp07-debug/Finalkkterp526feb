# SitePe: 1 January 2027 live se pehle — Deposit, Time Extension, Salary TDS aur review ke baaki kaam (Plan, 9 Dec 2026)

Business ki books SitePe ke apne niyam se chalti rahengi, aur CA ki Tally report accounting ke niyam se. Har entry dono mein ek hi baar aayegi, aur poori zindagi ka total dono mein barabar rahega.
1 January ko jab real entries shuru hon, tab database, hisaab aur CA ki Tally file ek saaf, pakki shuruaat se chalein.

## Kiske liye
- **Owner:** apna asli munafa, baaki aur paisa dekhta hai. Uski books ke figures badalne nahi chahiye.
- **Maker staff:** Govt receipt, jama/EMD aur wapsi likhte hain.
- **Checker:** naye tarah ki entries bhi pehle ki tarah check karta hai.
- **CA (app mein ya secret link se):** Tally batch leta hai. Usko sahi ledger, sahi period aur poori history chahiye.

## Mukhya features aur anubhav

### Ek seedha niyam: do hisaab, ek sach
- **Business books** (Dashboard, KPI, Profit, Ledgers, Checking, Dues Book, Tax Office): aaj ke niyam waise hi rahenge. Sirf naye choice wali entries naye niyam se chalengi.
- **CA Master Book / Tally:** accounting ke niyam se. Jama aur rok ko asset maana jayega, aur sirf penalty ko kharcha.
- **Barabari:** kisi bhi entry ka poori zindagi ka asar dono hisaab mein barabar hoga. Sirf kis din dikhe, wo alag ho sakta hai.

### 1. Security Deposit / Retention: ek hi box (jaisa owner ne bataya)
- Receipt par box ek hi rahega.
- Tally ledger ka naam hoga **"Security Deposit / Retention with Department"**. CA ledger-milaan se ise apne Tally ke kisi bhi naam se jod sakta hai.
- Wapsi par Tally mein: Bank Dr, yahi ledger Cr.
- Business books mein koi badlaav nahi.

### 2. Time Extension: kabhi penalty, kabhi wapas aane wala
Receipt par Time Extension ke paas ek choice hogi: **"Penalty (wapas nahi aayega)"** ya **"Rok liya (wapas aayega)"**.
- Purani aur bina-choice entries "Penalty" maani jayengi, jaisa aaj hai.
- "Rok liya" chunne par wapsi ki tareekh likhi ja sakti hai. Khaali chhodne par receipt se 1 saal baad maani jayegi.
- **Dues Book aur Retention card** par alag line hogi: "Time Extension rok — ₹X, wapsi ki tareekh".

Teen aage ke raaste:
- **Rok wapas mila:** "Retention wapas" wali jagah par ab "Time Extension rok" bhi chunne ko milega.
- **Rok wapas nahi aayega:** rok par button hoga "Wapas nahi aayega (zabt)".
- **Penalty baad mein wapas mili (kabhi-kabhi):** "Penalty wapas mili" entry hogi, us din ki tareekh se.

**Udaharan:** Gross ₹10,00,000, TDS ₹20,000, Security/Retention ₹50,000, Time Extension ₹10,000, bank mein aaye ₹9,20,000.

| Halat | Business books (SitePe) | CA / Tally |
|---|---|---|
| Penalty | Us din kharcha ₹10,000. Govt income ₹9,50,000 (gross − retention, jaisa aaj) | Penalty / Time Extension Dr ₹10,000 |
| Rok liya | Kharcha nahi. Govt income ₹9,40,000. ₹10,000 retention ki tarah "rok baaki" | Time Extension Held by Department Dr ₹10,000 (asset) |
| Rok 8 mahine baad wapas | Us din income ₹10,000 | Bank Dr / Time Extension Held Cr ₹10,000 |
| Rok zabt | Munafa mein badlaav nahi (ye kabhi income bana hi nahi), rok baaki 0 | Journal: Penalty / Time Extension Dr / Time Extension Held Cr ₹10,000 |
| Penalty baad mein wapas | Us din income ₹10,000 | Bank Dr / Penalty / Time Extension Refund (Indirect Income) Cr |

Penalty aur rok-zabt, dono ka aakhri munafa **₹9,40,000** hi banta hai. Sirf din alag hai.

### 3. EMD / Security jama (company ne department ko diya) aur uski wapsi
- **Tally:** jama asset mein jayega, kharcha mein nahi.
  - Shuruaat mein har type ka ek ledger hoga: **"EMD Deposits"** aur **"Security Deposits Given"**.
  - Tally settings mein switch hoga: **"Har department ka alag ledger"** (jaise "EMD – PWD Division 2"). Dono tarike chalenge.
- **Wapsi:** Bank Dr / wahi ledger Cr.
- **Naya button "Jama zabt":** jab department jama wapas na kare.
  - Business books mein kharcha nahi badlega, kyunki jama dete din hi kharcha gin liya gaya tha. Sirf jama ka baaki 0 ho jayega.
  - Tally mein: "EMD / Security Forfeited" (Indirect Expenses) Dr / jama ledger Cr.

**Udaharan:** 5 Jan ko EMD ₹1,00,000 diya.

| Halat | Business books | Tally |
|---|---|---|
| 5 Jan jama diya | 5 Jan kharcha ₹1,00,000 (jaisa aaj) | EMD Deposits Dr / Bank Cr |
| 20 Mar wapas aaya | 20 Mar minus kharcha ₹1,00,000 | Bank Dr / EMD Deposits Cr |
| Agar zabt hua | Kharcha mein koi badlaav nahi, baaki 0 | EMD / Security Forfeited Dr / EMD Deposits Cr |

### 4. Salary TDS: sirf Tally mein sahi tareeka
- **Business books:** salary ka kharcha jaisa aaj hai, waisa hi rahega.
- **Tally:** salary voucher gross amount ka banega aur TDS Payable credit hoga. TDS jama hone par TDS Payable debit hoga.

**Udaharan:** gross ₹50,000, TDS ₹5,000, 30 Jan ko ₹45,000 diye, 7 Feb ko TDS jama kiya.
- 30 Jan: Salary Dr ₹50,000 / Bank Cr ₹45,000 / TDS Payable Cr ₹5,000.
- 7 Feb: TDS Payable Dr ₹5,000 / Bank Cr ₹5,000.
- Natija: Salary ek baar ₹50,000, aur TDS Payable 0.

### 5. Business aur CA ka milaan (sirf dekhne ke liye)
- CA Master Book mein ek card hoga: kisi period ka business kharcha/income aur Tally kharcha/income.
- Farak har wajah ke saath dikhega: jama/EMD, Time Extension rok, Retention, Salary TDS, tax payment. Har wajah ki rakam aur gin-ti ke saath.
- Ye kisi bhi figure ko badalta nahi.

### 6. CA ke sudhaar ke niyam pakke (review iteration_7)
Abhi tak ki saari entries test hain, isliye "purane niyam se bheje voucher waise hi rahein" wali chhoot hata di jayegi.
- Bheja hua voucher badalne par wo hamesha sudhaar list mein aayega. Isme shaamil hai:
  - ledger ka naam ya mapping badalna;
  - Other katauti ko Royalty/Cess/Penalty mein baantna;
  - deposit ledger ka switch badalna.
- "Khud theek kiya" chunne par bheja hua snapshot bhi naya ho jayega, taaki agla ulta voucher sahi bane.
- Cancel hui receipt ka ulta, aur badli/cancel hui entry, batch history mein "Tally mein hai" nahi dikhegi. Wo sudhaar ke liye dikhegi.

### 7. CA ki period/site ki seema pakki
- Owner ka batch ho ya CA ka, CA ko sirf uske share ki tareekh aur site ka hi ulta/naya voucher milega.
- Koi naya voucher apne purane ke ulte voucher ke bina batch mein nahi jayega.
- Seema se bahar ka bheja hua voucher na CA dekh payega, na uspar faisla kar payega.

### 8. Batch history poori
- Saare purane batch dikhenge, pages aur search ke saath (sirf aakhri 10 nahi).
- Ulta voucher ka number aur party bhi dikhegi.
- Tax wale voucher "TDS / Tax jama aur refund" section ke naam se dikhenge.
- Entries load na hon to "Dobara try kijiye" button aayega ("0 voucher" nahi dikhega).
- Fail hua batch number nahi khayega.
- Switch band hone ki wajah se ruki tax entries "Nahi bheja" list mein wajah ke saath dikhengi.
- Register badhne par bhi screen tez rahegi.

### 9. Paise aur data ki hifazat ke bache kaam
- **RA bill GST:** 12% (ya koi bhi %) wali receipt dobara kholne, ya mode/site badalne par galat GST save nahi hoga.
- **Refund:** jawab kho jaaye aur page reload ho jaaye, tab bhi refund do baar nahi banega.
- **Dashboard:** save safal hone ke baad figure purana nahi reh jayega. Adhoori repair agli baar zaroor poori hogi.
- **Bhaari report ka helper:** startup ki saari jaanch karega aur door ke Redis ko nahi chhuega. Redis ka alag "band" switch hoga. Saboot ke baad helper 20% se sab companies par chalu hoga.
- **Tally list / Day Book upload:** poori XML file jaanchi jayegi. Adhoori ya kharab file purana upload nahi badlegi.

### 10. 1 January ki taiyaari: database perfect
- **Poore database ki jaanch:** har company ke golden figures, paisa-paisa milaan, company ka data doosri company mein na jaana, adhoori ya atki entries, aur purane test ke nishaan.
- **Test data ki list:** test companies aur test rows ki list owner ke saamne aayegi. Owner ke "haan" ke bina kuch nahi hatega, aur koi collection drop nahi hoga.
- Asli companies ka Tally register aur batch unki Tally start date se khaali, saaf shuru hoga.
- **2 January:** scheduled kaam (night jobs) ki jaanch, jaisa pehle tay hua tha.

## User flow
1. Maker Govt receipt bharta hai. Time Extension ke paas "Penalty" ya "Rok liya (wapsi ki tareekh)" chunta hai. Save karne par Checker ke paas jaata hai, jaisa aaj.
2. Rok wapas aane par maker "Retention / Time Extension wapas" entry likhta hai. Na aaye to owner rok par "Wapas nahi aayega" dabata hai.
3. Maker EMD/Security jama likhta hai. Wapsi par "Jama wapas" likhta hai. Na aaye to "Jama zabt" dabata hai.
4. CA Tally panel kholta hai. Har voucher sahi ledger mein milta hai. Sudhaar list mein badle hue voucher aate hain. Batch banata hai, Tally mein import karta hai aur confirm karta hai.
5. CA aur owner "Business aur CA ka milaan" card dekhte hain. Har farak ki wajah saamne hoti hai.
6. 31 Dec ko 1 January ki taiyaari report bante hai. Owner test data hatane ka faisla deta hai. 1 Jan se real entries shuru hoti hain.

## UI/UX ka anubhav
- Wahi SitePe jaisa aaj hai. Koi nayi screen nahi.
- Receipt par ek chhoti choice, rok aur jama par ek-ek button, aur CA Master Book mein ek milaan card.
- Hinglish shabd, phone par pehle. Har nayi rakam ke saath ek line mein samjhaaya jayega ki ye kharcha kab banega.

## Implementation phases

### Phase 1 (MVP, ab banega): 1 January ke liye perfect
- Chhote, ek doosre se alag pockets honge. Har pocket ki 3–6 jaanch hongi.
- Har pocket ke baad golden figures, company isolation aur purane regression checks dobara chalenge. Ek bhi fail ho to wo pocket paas nahi hoga.
- Jo pocket kisi figure ka vyavahaar badalta hai, wo switch ke peeche aayega: band → chupchaap milaan → kuch companies → sab.

Kram:
1. RA bill GST box ki galti (item 9).
2. Refund reload, aur Dashboard ka purana figure (item 9).
3. Report helper ki jaanch, Redis switch, aur phir helper sab par chalu (item 9).
4. Security Deposit / Retention ledger naam (item 1).
5. Time Extension: penalty ya rok (item 2).
6. EMD / Security jama, wapsi aur zabt (item 3).
7. Salary TDS → TDS Payable (item 4).
8. CA sudhaar ke niyam (item 6).
9. CA period/site seema (item 7).
10. Batch history (item 8).
11. XML upload ki poori jaanch (item 9).
12. Business aur CA milaan card (item 5).
13. 1 January ki taiyaari report aur test data ki list (item 10).

### Phase 2: speed ka agla kadam (scale plan)
- Zyada padhi jaane wali screens ka cache.
- Har screen ka data ek hi baar mein lana.
- Pehle se taiyaar summaries.
- App wale region mein Redis.
- Production jaisi jagah par bhaari load test, owner ki ijazat se.

### Phase 3: 10 lakh staff ke liye infrastructure
- Company ke hisaab se database ko baantna (sharding).
- India region mein hosting.
- Apne aap badhne wale servers.
- Kharche ka faisla owner ke saath.
- Ye sab paise wale kadam hain, isliye har ek pehle owner ki manzoori se.

## Assumptions
- Security Deposit aur Retention ek hi cheez hain (owner ka jawab), isliye alag box nahi banega.
- **Time Extension rok:** wapsi ki tareekh khaali ho to 1 saal maani jayegi. Purani entries "Penalty" rahengi.
- **Rok ke business niyam:** retention jaise. Income wapsi ke din banegi. Zabt hone par munafa nahi badlega.
- **Jama dene par kharcha:** business books mein jaisa aaj hai, jama dete din kharcha aur wapsi par minus kharcha. Zabt par kharcha nahi badlega.
- **Deposit ledger:** default har type ka ek ledger. Har department ka alag ledger Tally settings ke switch se milega.
- **Tally ledger ke naam:**
  - Security Deposit / Retention with Department
  - Time Extension Held by Department
  - Penalty / Time Extension
  - Penalty / Time Extension Refund
  - EMD Deposits
  - Security Deposits Given
  - EMD / Security Forfeited
  - TDS Payable

  CA inhe ledger-milaan se badal sakta hai.
- **Purane niyam ki chhoot:** abhi tak ka sab test data hai, isliye wo chhoot hategi. Badle hue voucher sudhaar list mein aayenge.
- **Salary TDS ka faisla:** Tally mein accounting ka standard tareeka liya gaya hai (owner ne "best kro" kaha). Business books nahi badlengi.
- CA ke saare badlaav sirf CA Master Book aur uski Tally file mein honge. Dashboard, KPI, Profit, Ledgers, Checking, Dues Book aur Tax Office ke figure nahi badlenge. Sirf nayi choice wali entries par naya niyam lagega.
- Sirf Preview mein kaam hoga. Publish, cron call aur production mein likhna nahi hoga.
- Test writes sirf ST7301 / WA2606 par honge. LO2600 aur doosri purani companies ko koi nahi chhuega.
- **Diamond rules:** GOLDEN_RULES, ABSOLUTE_RULES aur owner ka kaam ka tareeka. Chhote alag pockets, jaldbaazi nahi, jo bana hai uski poori hifazat.
- Pichhle khule chhote faisle (jaise tax payment Checking se pehle ya baad kharcha bane) ROADMAP mein waise hi rahenge. Is plan mein nahi badlenge.

## Checkpoint 2026-12-09
- Pockets 1–13 built in Preview with their checks; review iteration_8 fixed 4 (167, 163, 165, 171/172). Open items: /app/memory/ROADMAP.md 'Open after the 13-pocket plan'. Readiness report: /app/memory/JAN1_READINESS.md.
