# SitePe: save ke turant baad tez Dashboard aur Dues Book, aur baaki bacha poora kaam

SitePe construction business ka hisaab rakhne wala platform hai: kharcha, income, munafa, baaki (dues), jama, Checking, CA ki Master Book aur Tally file.
Is plan mein do kaam hain. Pehla, kisi bhi save ke turant baad Dashboard aur Dues Book tez khulein aur hamesha sahi figure dikhayein. Doosra, review mein aaye baaki points aur adhoori jaanchein poori hon.

## Who it's for
- **Malik / Owner:** save karte hi Dashboard aur Dues Book par naye, sahi figure turant dekhna chahta hai.
- **Staff / site wale log:** din bhar entries save karte hain aur har baar screen ka intezaar nahi karna chahte.
- **CA (login ya secret link se):** Master Book, Tally file aur Milaan par paisa-paisa sahi aur samajh mein aane wala hisaab chahta hai.

## Core features and experience

### 1. Save ke turant baad tezi (sabse pehla kaam)
Aaj kya hota hai: har save ke baad Dashboard aur Dues Book sab kuch shuru se dobara ginte hain. Sabse badi test company mein isme lagbhag 0.5 se 0.9 second lagte hain. Save ke bina dobara kholne par ye pehle hi bahut tez hai (10–20 ms).

Kya badlega (figure kabhi nahi badlenge, sirf ginne ka tareeka tez hoga):
- **Ek saath padhna:** har party ka hisaab alag-alag padhne ki jagah ek hi baar mein saare parties ka padha jayega. Aaj database ke saikdon chhote chakkar lagte hain, ve kuch hi reh jayenge.
- **Sirf badla hua dobara ginna:** har party ki taaza position yaad rakhi jayegi. Save sirf jin parties ko chhoota hai, sirf unhi ko dobara gina jayega. Baaki seedhe istemal honge.
- **Save ke baad turant taiyaari:** save safal hote hi peeche-peeche Dashboard aur Dues Book ke figure taiyaar hone lagenge, taaki screen kholte hi mil jayein. Save khud dheema nahi hoga.
- **Sab servers ki ek saanjhi yaad (paid memory store):** taiyaar figure ek tez, servers ke paas wale memory store mein rakhe jayenge, taaki jo bhi server jawab de, use dobara ginna na pade. Ye sirf tab chalu hoga jab ye server se 30 ms ke andar jawab de. Varna apne aap band rahega aur kuch nahi bigdega.
- **Suraksha pehle jaisi:** agar figure abhi taiyaar ho rahe hon, to "Figure update ho rahe hain…" dikhega. Purane ya galat figure kabhi nahi dikhenge.
- **Har tareeka apne switch ke peeche:** band → chupchaap milaan (naya aur purana dono ginkar paisa-paisa milana) → kuch companies → sab. Ek switch se turant purana tareeka wapas aa sakta hai.

Lakshya (Preview mein naapa jayega):
- **Save ke turant baad server ka samay:** Dashboard aur Dues Book 150 ms ke andar (95% baar) normal companies ke liye, aur sabse badi test company ke liye 300 ms ke andar.
- **Dobara kholne par:** 50 ms ke andar.
- **Save khud:** 300 ms ke andar, aur peeche wali taiyaari se save dheema nahi hoga.
- **Galti:** 0.1% se kam.

Pass ka matlab: 9 companies ke figure naye tareeke se bhi purane jaise paisa-paisa same hon. Save ke baad ka samay lakshya ke andar ho. Koi company doosri company ka figure kabhi na dekhe.

### 2. Salary TDS ke bache niyam (CA ki Tally file; business ki kitabein nahi badlengi)
- **Payment ulti hone par:** jo mahina CA ko ja chuka hai, vo kabhi nahi badlega. Pehli payment baad mein ulti ho to ulti hone wale din ek ulta Journal banega. Agli zinda (live) payment ke din naya Journal banega.
- **Sirf In Audit payment se Journal:** jo salary payment CA ki Tally file mein nahi hai (jaise Audit se bahar ka cash), usse TDS Journal nahi banega. Milaan card par ye ek alag line mein dikhega: "Salary TDS: payment Audit me nahi".
- **Kai sites ki salary:** payment bhi usi hisse mein baantegi jis hisse mein slip ka kharcha sites mein baanta hai, paisa-paisa poora. Site wale CA ko sirf apni site ka hissa dikhega.

### 3. CA / Tally ki safai
- **Purane batch** jinme "bheja tab" ki details save nahi thi, unpar saaf likha hoga: "Purana batch — bheja tab ki details save nahi thi". Andaaze se koi figure nahi bharenge.
- **Doosre batch mein gaya voucher** "Cancel" nahi, "Doosre batch me gaya" dikhayega.
- **Site wale CA ka Milaan:** usmein site ka apna FD nuksaan bhi hoga. Company-level cheezein (jo kisi site ki nahi) ek alag line mein dikhengi, unke number nahi.
- **"Other" katauti mein kai hisse hon** (royalty, cess, penalty) aur paisa wapas aaye: wapsi wale form mein ek chhota chunav hoga, "Kaunsa hissa wapas aaya". Ek hi hissa ho to ye apne aap chun jayega.

### 4. Receipt ka RA GST
- Har site ka apna yaad kiya hua GST tareeka aur % (jaise 7.5%) agli receipt mein apne aap aayega.
- Receipt ke detail card par bhi wahi saved tareeka aur % dikhega.

### 5. Jama overdue ki chhoti kamiyan
- **CA secret link:** jitni sites share ki gayi hain, sirf unhi ke overdue jama dikhenge.
- **Dashboard card ki list:** har jama ki bachi hui rakam alag dikhegi.
- **Tareekh badalne ka button** sirf unhe dikhega jinke paas payment edit ka haq hai.
- **Itihaas:** poora dikhega, kisne badla aur kab (din aur samay).
- **Load na ho to:** saaf message aur "Dobara dekhein" button.

### 6. Adhoori jaanchein poori karna
- **Tally ki upload ki hui ledger list aur Day Book:** poori jaanch, aur sahi upload sambhaal kar rakha jayega.
- **Time Extension:** screens par shuru se ant tak (penalty / rok / wapas / zabt) poori jaanch.
- **Report helper:** theek 20 chuni hui companies par chalne ka saboot.
- **Har request ka jawaab:** jo 200 nahi aaye, unka kaaran likh kar varg banana. Do purani jaanchein jo hatayi gayi test companies par tiki thi, unhe ST7301 / WA2606 par laana.

### 7. Aakhri saboot
- **Golden figure:** har company ke purane figure se milaan.
- **Har screen ek jaisa figure:** Analysis, Reports, Ledger, Dues Book, Jama Book, Checking, CA Master Book.
- **Company alagaav:** koi company doosri ka data na dekhe.
- **Purana sab chalta rahe:** regression jaanch.
- **Speed report:** har screen ka pehle aur baad ka samay.

## User flow
1. Staff ek entry save karta hai. Save pehle jaisa tez rehta hai aur "Saved" dikhta hai.
2. Usi pal peeche Dashboard aur Dues Book ke naye figure taiyaar hone lagte hain.
3. Malik Dashboard kholta hai aur naye figure turant dikhte hain. Agar figure abhi bhi taiyaar ho rahe hon, to kuch pal "Figure update ho rahe hain…" dikhta hai, phir naye figure aate hain.
4. Dues Book kholne par naya baaki turant dikhta hai, aur wahi Ledger aur Company Analysis mein bhi dikhta hai.
5. CA Master Book / Tally kholta hai. Salary TDS, batch ki history aur Milaan naye niyamon ke saath saaf aur sahi dikhte hain.

## UI/UX feel
- Koi nayi screen nahi. Sab kuch maujooda jagah aur maujooda button ke saath.
- Naya sirf: wapsi form mein "Kaunsa hissa wapas aaya" ka chunav, Milaan ki ek nayi line, aur purane batch ka saaf label.
- Hinglish shabd, chhote aur seedhe. Galat ya purana figure kabhi nahi, intezaar ho to saaf "update ho rahe hain".
- Phone par bhi wahi tezi aur wahi layout.

## Implementation phases

### Phase 1 — abhi banega (MVP)
- **Save ke baad tezi**, chhote alag-alag pakkon mein, har ek apne switch ke peeche:
  1. ek saath padhna
  2. sirf badla hua ginna
  3. save ke baad turant taiyaari
  4. paid saanjha memory store (sirf 30 ms se tez mile to)
- **Salary TDS ke teen niyam:** ulti payment, sirf In Audit, kai sites.
- **CA / Tally safai, receipt RA GST aur jama overdue ki kamiyan.**
- **Adhoori jaanchein aur aakhri saboot:** golden, har screen ek jaisa figure, alagaav, regression, speed.
- Har pakke ki 3–6 jaanchein hongi. Fail pakka pass nahi maana jayega. Ek jaanch 3 baar fail ho to ruk kar baaki kaam chalta rahega.

### Phase 2 — baad mein (har kharche ki alag "haan" ke saath)
- **Production jaisa load test:** bahut log ek saath save aur read karein.
- **Bade ya apne aap badhne wale servers**, agar load test inki zaroorat dikhaye.
- **Dheeme 4G par pehli baar app khulna 2.5 second ke andar:** app ka download chhota karna aur app ki files phone mein sambhaal kar rakhna.
- **Raat ke jobs ki jaanch:** 2 January 2027 ke baad.
- **Bahut badi companies:** lakhon entries wali companies ke reports.

### Phase 3 — bade paimaane ke liye
- Companies ko alag-alag database hisson mein baantna.
- India mein hosting.
- 10 lakh staff tak ke liye infrastructure.

## Assumptions
- **Saara kaam sirf Preview mein.** Production ab live hai. Publish sirf malik karega, aur raat ke jobs (cron) ko chhua nahi jayega.
- **Test entries sirf ST7301 aur WA2606 mein.** LO2600 aur baaki sab companies ko sirf padha jayega. Koi data delete nahi hoga.
- **Kharcha:** paid memory store Upstash (fixed 250 MB plan) hoga, lagbhag $10 yaani karib ₹850 har mahine. Servers ke sabse paas wala region chuna jayega. Agar ye 30 ms ke andar jawab na de, to chalu nahi hoga aur band kar diya jayega. Iske alawa koi naya kharcha nahi.
- **Malik ka ek hi kaam:** memory store ka naya database aur uski key secure card mein dena. Key na mile to baaki saara Phase 1 bina iske chalega, aur tezi code ke sudhaar se aayegi.
- **Memory store mein sirf gine hue figure rahenge**, har company ke apne save-number ke saath. Kisi bhi save ke baad purani copy kabhi istemal nahi hogi. Koi PIN, password ya nijee jaankari wahan nahi jayegi.
- **Salary TDS:**
  - Jo mahina CA ko bheja ja chuka hai, use kabhi badla nahi jayega. Ulti payment ka asar ulti hone wale din dikhega.
  - Sirf In Audit payment se TDS Journal banega.
  - Kai sites ki salary payment slip ke kharche wale hisse mein hi baantegi.
- **Purane batch ki gayab details andaaze se nahi bhari jayengi.** Saaf label dikhega.
- **Site wale CA ko company-level figure nahi dikhenge**, sirf ek line ki suchna.
- **"Kaunsa hissa wapas aaya"** ka chunav sirf tab dikhega jab "other" katauti mein ek se zyada hisse hon.
- **Har figure badalne wala ya tezi wala sudhaar switch ke peeche hoga:** band → chupchaap milaan → kuch companies → sab. Ek switch se turant purana tareeka wapas.
- **Sahi hona tezi se upar hai.** Kisi bhi company mein ek paisa bhi farak aaya to wo tareeka chalu nahi hoga.
- **Koi nayi screen nahi**, aur maujooda controls, jagah aur haq (permissions) jaise hain waise rahenge.
- **Report helper theek 20 chuni hui companies par rahega.**
- **Time Extension ki wapsi tareekh optional rahegi.** EMD aur Security ki tareekh naye jama par zaroori rahegi.


## Status (10 Dec 2026, Preview)
- Done: 1 (save-after speed: prewarm + fast positions + single-flight; targets met for ST7301 / WA2606; shared store off — 237 ms), 2 (Salary TDS rules), 3 (CA clean-up), 4 (RA GST), 5 (Jama overdue), 6 (XML upload checks, helper 20 proof, non-200 classes, old checks moved), 7 (golden, canonical, speed report).
- Not built: "sirf badla hua dobara ginna" (prewarm already meets the targets; it would only cut background work).
- Open from the review: see /app/memory/ROADMAP.md.
