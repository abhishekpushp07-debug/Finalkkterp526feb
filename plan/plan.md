# SitePe: teen pakke sudhaar, poori integrity jaanch aur speed programme

SitePe mein teen kaam hone hain: Dashboard ka figure har save ke baad sahi rahe, EMD/Security jama ki wapsi ki tareekh aur overdue follow-up, aur Tally batch history mein aaj ki asli haalat.
Iske saath poore platform ki integrity jaanch hogi (har figure ka ek hi niyam) aur har badi screen tez banegi. Koi figure, rule ya feature nahi tootega.

## Kiske liye
- **Owner:** Dashboard, Company Analysis, Jama Book aur party ka hisaab dekhta hai, aur overdue jama ka peecha karta hai.
- **Maker / Checker staff:** entries likhte hain aur Checking karte hain. Inke liye save aur list tez honi chahiye.
- **CA:** CA Master Book aur Tally panel use karta hai, app ke andar bhi aur secret link se bhi.
- **Phone users:** site par 4G par app kholte hain.

## Core features aur anubhav

### 1. Dashboard figure hamesha sahi
- Save safal hone ke baad Dashboard aur KPI kabhi purana figure nahi dikhayenge, chahe ek saath kai log save ya page khol rahe hon.
- Koi doosra request beech mein repair ka nishaan nahi mita payega.
- Repair beech mein ruk jaaye to agli baar page khulne par wo zaroor poora hoga. Tab tak figure "update ho raha hai" dikhega, galat nahi.

### 2. EMD / Security jama: wapsi ki tareekh aur overdue
- Naye EMD aur Security jama par **"wapsi ki ummeed ki tareekh" zaroori** hogi. Ye jama ki tareekh ke din ya baad ki ho sakti hai.
- Kiraya (rent) aur doosre jama par ye tareekh optional rahegi.
- Purane jama bina tareekh ke chalte rahenge. Wahan "tareekh pata nahi" dikhega, overdue nahi banega. Tareekh baad mein bhari ja sakti hai.
- Overdue tab hoga jab tareekh nikal jaaye aur baaki jama 0 se zyada ho. Aadha paisa wapas aaya ho to overdue baaki rakam par chalta rahega. Poora wapas aane ya poora zabt hone par overdue khatam ho jaayega.
- Overdue jama teen jagah dikhega:
  - **Jama Book** mein "X din overdue", sabse purana sabse upar.
  - **Dashboard** par ek jaankari card: kitne jama overdue hain aur kul rakam kitni. Card dabane par Jama Book khulegi. Kharcha ya munafa ka koi figure nahi badlega.
  - **Party ke hisaab page** par us party ke overdue jama ki line.
- Tareekh badalne ka itihaas rakha jayega: kisne, kab, purani aur nayi tareekh.

### 3. Tally batch history: asli haalat aur asli details
- Purane batch ki har entry do cheezein dikhayegi:
  - **Bheja gaya tab:** tareekh, number, party aur rakam, jo us batch mein gaye the.
  - **Aaj ki haalat:** Tally me hai / badli / cancel hui / ulta gaya / sudhaar baaki.
- Ye haalat har baar khulne par seedhe aaj ke data se banegi. Uske liye us entry ka period alag se kholna nahi padega.
- Koi entry badal kar naye batch mein dobara jaaye, to purane (cancel ya imported) batch mein uski purani details hi rahengi. Nayi details nahi chadhengi.
- Ye app aur CA ke secret link dono par ek jaisa hoga, CA ki dates aur sites ki seema ke andar.

### 4. Poori integrity jaanch (canonical form)
- Har figure ka **ek hi niyam** hoga: Dashboard, Company Analysis, Reports, Ledgers, Dues Book, Checking aur CA Master Book ek hi rakam par paisa-paisa milenge. Jahan farak hoga, wajah likhi jayegi ya galti theek hogi.
- Har paise wala save ek hi pakke raste se hoga (lock, ek baar save, ulta karne ki suvidha).
- Har screen aur button ka permission niyam likha hua hoga. Ek company ka data doosri company mein nahi jaayega.
- Pichhle review ke bache hue points bhi isi mein theek honge:
  - Penalty wali receipt par royalty ya doosri katauti ka refund apne sahi ledger mein jayega.
  - Milaan card par "Tally (saari In Audit entries)" saaf likha hoga, business munafa dikhega, aur site wala CA login bhi card khol payega.
  - Report helper restart hone par purana jawab kisi aur report ko nahi milega.
  - Held Time Extension aur Salary TDS ke niyamon ke apne switch honge, taaki zaroorat padne par turant purane niyam par laut sakein.
- Salary TDS ka Tally Journal ab slip ki salary ke **pehle payment ke din** banega (Income Tax Section 192 ke hisaab se). Jo salary abhi di hi nahi gayi, uska TDS Journal nahi banega. Business books nahi badlengi.
- Jaanch ka nateeja ek report mein aayega: kya mila, kya theek hua, aur kya jaan-boojh kar waisa hi rakha gaya.

### 5. Speed programme
- Pehle har badi screen ka aaj ka samay naapa jayega. Uske baad pocket-dar-pocket, is kram mein:
  1. Dashboard aur Company Analysis
  2. Reports, Ledgers aur Dues Book
  3. Checking list aur entry save
  4. CA Master Book aur Tally panel
  5. Phone par pehli baar app khulna
- Lakshya:
  - Server ka 95% kaam 150 ms ke andar.
  - Save 300 ms ke andar.
  - Error 0.1% se kam.
  - Phone par pehli baar khulna 4G par 2.5 second ke andar, uske baad 1 second ke andar.
- Har pocket ke pehle aur baad har figure paisa-paisa barabar hoga. Jo pocket kisi figure ko chhoota hai, wo switch ke peeche aayega: band → chupchaap milaan → kuch companies → sab. Kisi galti par switch se turant wapas.

## User flow
1. Maker EMD/Security jama likhta hai aur wapsi ki tareekh bharta hai. Checker use waise hi check karta hai jaise aaj.
2. Tareekh nikal jaane par owner ko Dashboard card, Jama Book aur party page par "X din overdue" dikhta hai. Wo department se paisa maangta hai. Paisa aane par "Jama wapas" likha jaata hai, na aaye to "Jama zabt".
3. Staff save karta hai. Dashboard turant naya, sahi figure dikhata hai, chahe ek saath kitne bhi log kaam kar rahe hon.
4. CA purana batch kholta hai. Har entry ki bheji gayi details aur aaj ki haalat ek saath dikhti hai.
5. Har pocket ke baad owner ko ek line milti hai: kya tez hua, kitna tez hua, aur saare figure barabar rahe.

## UI/UX ka anubhav
- SitePe waisa hi rahega jaisa aaj hai. Koi nayi screen nahi banegi.
- Naye hisse sirf ye hain:
  - Jama form par ek tareekh ka khaana.
  - Jama Book aur party page par overdue ki chhoti laal line.
  - Dashboard par ek jaankari card.
  - Batch history mein do columns: "Bheja gaya tab" aur "Aaj ki haalat".
- Hinglish shabd, phone pehle. Tez screen ka matlab hai kam intezaar, wahi buttons aur wahi jagah.

## Implementation phases

### Phase 1 (MVP, ab banega)
- Chhote, ek doosre se alag pockets honge. Ek pocket ka kaam doosre pocket ko nahi chhuega. Har pocket ki 3–6 jaanch hongi.
- Har pocket ke baad golden figures, company isolation aur purane regression checks dobara chalenge. Ek bhi fail ho to wo pocket paas nahi hoga.
- Kram:
  1. Aaj ki tasveer (sirf padhna): har screen ka samay aur poori integrity jaanch.
  2. Dashboard figure hamesha sahi.
  3. Batch history: asli haalat aur asli details.
  4. Jama ki wapsi tareekh aur overdue: Jama Book, Dashboard card, party page.
  5. Integrity sudhaar aur review ke bache points.
  6. Speed pockets, 5.1 se 5.5 ke kram mein.
  7. Aakhri saboot: golden figures, isolation, regression aur speed report.

### Phase 2: paise wale speed kadam
- Ye kadam Phase 1 ke naap ke baad aayenge:
  - App wale region mein Redis.
  - Bade ya apne aap badhne wale server.
  - Production jaisi jagah par bhaari load test.
- Har kadam ki mahine ki cost aur fayda ek line mein dikhaya jayega. Wo kadam tabhi chalu hoga jab owner us line par "haan" kahega.

### Phase 3: 10 lakh staff ke liye infrastructure
- Company ke hisaab se database ko baantna (sharding).
- India region mein hosting.
- Lakhs requests per second ke liye servers.
- Har kharcha pehle owner ki manzoori se.

## Assumptions
- Wapsi ki tareekh sirf naye EMD aur Security jama par zaroori hai. Kiraya aur doosre jama par optional hai. Purane jama par khaali rahegi aur baad mein bhari ja sakti hai.
- Wapsi ki tareekh sirf jaankari hai. Ye kharcha, munafa ya baaki rakam nahi badalti. Isliye ise badalne par Checking dobara nahi khulegi, lekin badlaav ka itihaas rahega.
- Overdue ki ginti aaj ki tareekh (India time) se hogi.
- Dashboard ka overdue card sirf jaankari hai. Ye kisi jod mein nahi aata.
- Salary TDS ka Tally Journal pehle salary payment ke din banega. Ye sirf CA Master Book / Tally ka badlaav hai.
- Batch history ki "aaj ki haalat" har baar aaj ke data se banegi, aur "bheja gaya tab" wahi rahega jo file mein gaya tha.
- Speed ke kisi bhi kaam se koi report, export ya figure ka matlab nahi badlega. Sirf intezaar kam hoga.
- Kaam sirf Preview mein hoga. Production ab live hai; usme likhna, cron chalana ya Publish karna nahi hoga. Publish owner ka button hai.
- Test writes sirf ST7301 / WA2606 mein honge. Baaki companies ko koi nahi chhuega. Kuch delete nahi hoga, aur koi collection drop nahi hogi.
- 31 Dec 2026 tak ka data testing hai, lekin use hatana owner ke alag "haan" se hi hoga. 2 January ko scheduled kaam (night jobs) ki jaanch hogi.
- Owner ne saare technical faisle CTO par chhode hain. Sirf paisa kharch karne wale kadam ke liye ek line ki "haan" li jayegi.
- Golden rules, absolute rules aur diamond rules har pocket par laagu hain: chhote alag pockets, jaldbaazi nahi, jo bana hai uski poori hifazat.
