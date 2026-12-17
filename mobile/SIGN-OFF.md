# धर्म app: Sign-off (Phase 25, 17 Dec 2026)

**Owner ji ke liye, seedhi baat.** Humne app ke saare **75 reports**, unke **19 andar wale panne** (level) aur **34 दिखाओ views** ko **live website** (preview, company ST7301, guide 5.4.1) ke saath ek-ek karke milaya. Saath me Checking aur files bhi dekhe.

Natija:
- **6,16,858 aankde** milaye gaye: app aur website me **ek bhi farq nahi**.
- Har report ki 10 jaanch (R-1 se R-10) me **0 FAIL**.

Jahan app me galti mili, use theek karke dobara chalaya (neeche "App me kya theek kiya").

---

## 1. Live par kya pakka hua (website jaagti thi)

| Kya | Kitna | Natija |
|---|---|---|
| Reports + levels + दिखाओ views (app ki screen par) | 128 (75 + 19 + 34) | 128 / 128 sahi. 6,16,858 aankde milaye, **0 farq**; 58,479 rows screen par padhi gayi. |
| Report kahan se khulta hai (Home, stories, All Reports, दिखाओ chip) | 128 | 128 PASS |
| Blocks ka kram (order) | 128 | 128 PASS |
| Filters (har dikhne wala filter, ek-ek baar) | 681 maang | 123 reports PASS; 5 me filter hai hi nahi |
| Andar ke panne kholna (levels) | 57 maang | 31 PASS; 97 me kholne ko kuch nahi |
| Aage ke panne (page 2, 3 …) | 264 page | 73 PASS; 55 me ek hi panna |
| Report check (website ki apni jaanch) | 128 | 106 "sab theek"; 22 me "milane ko kuch nahi"; **0 galat** |
| Excel / PDF (website se seedha) | 144 file (72 reports) | 144 / 144 bani (kul 12.8 MB) |
| Doosre log: Checker aur challan wale Site Supervisor | 256 maang | 256 sahi: jo unki list me hai woh khulta hai, baaki par website ki line "This report is not in your access." |
| Unke Home / All Reports / Masters / "+" sheet (app me) | 3 log | 3 / 3 sahi: koi report bahar ki nahi dikhti |
| Ek company ka data doosri company me | 466 maang | **0 leak** |
| Checking dashboard (website se, sirf padhna) | 33 jaanch | 33 / 33 PASS (ginti, 32 type chips, 7 sites, tareekh, search, 5 panne, 12 entries ki details, Checker / Supervisor) |
| Checking app me (list, chips, filters, 2nd Opinion, entry sheet, ring) | 5 journey | 5 / 5 PASS. Har faisla (Check / Flag / Reject) beech me roka gaya, website tak nahi gaya |
| Check everything (poore reports ki jaanch) | 3 baar | 3 / 3: har baar 109 / 109 report, 41–47 second. Pehli baar 10 second app background me (us waqt koi maang nahi gayi) |
| Excel + PDF app se (10 report: 3 naye-25, 2 दिखाओ views) | 20 file | 20 / 20 bani aur share hui |
| Badi file (website ka background kaam) | 2 | 2 / 2 (Bills Excel, Payments PDF) F-25-2 ke baad |
| Phone jode hue | ST7301, WA2606, TE3200 | **phones []** (koi phone juda nahi) |

## 2. Sirf recording (snapshot) par pakka hua, live nahi

Ye cheezein live website se nahi ho sakti thi: unke liye galat jawab ya band internet jaan-bujhkar banana padta hai. Isliye ye recorded jawaab aur labelled fixtures par jaanchi gayi:
- Checking ki khaas haalat: khaali list, dheema jawab, website error, 409 / 423, internet band, 3 second ki ghadi. Ye Phase 55 ki 74 jaanch hain (CHECKING.md).
- Light / Dark aur 360 / 390 chaudai ki photos. Salary Register ki nayi line ki photo: `look/p25/{light,dark}/salary-register-stuck.png`.
- `either` gate (Party type ya Party chuniye): website ki kisi phone report me abhi `either` nahi hai (W-34).
- "Naya app chahiye" screen (jab website ka bada version badle).
- Offline suite (website ke bina saari saved checks): neeche run line dekhiye.

## 3. Aapke phone par kya dekhna hai

PHONE-TEST.md kholiye aur har line par OK / Not OK lagaiye. Khaas taur par ye:
- **Install**, Darshan, Sign in, Light / Dark, tabs, "+" sheet, pull to refresh (A, B).
- Phone ka **Back**, Recent apps me Darshan, **PDF / Excel share** WhatsApp par, 2 minute baad PIN, Sign out (C).
- Naye reports, Important story, दिखाओ, **Check everything**, Guide line (D).
- **Naya (E):** Payments Register ke ant tak scroll karke PDF dabaiye. File share honi chahiye, chahe list neeche aur rows laati rahe. Salary Register me neeche "Salary payments" ke ant par ek saaf line aani chahiye, wahi 100 rows baar-baar nahi.

Blur, haptics, asli share box aur Android ka Back sirf phone par dikhte hain. Computer par ye pakke nahi ho sakte.

## 4. Website ki khuli baatein (pending.md)

App har aankda waise hi dikhata hai jaise website bhejti hai. Ye baatein website team ke liye hain:
- **W-32:** Company Insights ke 3 card apni report se alag hain: 133 vs 87 suppliers, 824 vs 605 parties, aur Supplier Bills ₹77,90,016.09 report me nahi.
- **W-38 (naya):** Salary Register ki doosri table "Salary payments (352)" me `page.table` nahi aata. Aage ka panna maangne par website pehla panna hi dobara bhejti hai, isliye phone par 352 me se sirf 100 rows dikhti hain.
- **W-39 (naya):** Checking me ek type chunne par "All Pending" 500 par ruk jaata hai: Bills 547 me se 500, Payments 1,473 me se 500.
- **W-40 (naya):** Salary slip / Salary TDS entry ka photo pata "Photos cannot be attached" bolta hai. App photo ki jagah chhupa deta hai.
- **W-42 (naya):** ek PDF ka kaam 3 minute "running" raha, phir "Server beech me ruk gaya" aaya (ek baar). Job ke jawaab me Owner ki 270 permission keys bhi aati hain.
- **W-41 / W-43 (jaankari):**
  - Website beech me ~25 minute so gayi (07:44–08:08 UTC).
  - Kuch jawab guide 5.4.2 bolte hain aur kuch 5.4.1. Iski notes nahi aayi.
- **Purani, abhi khuli:**
  - W-31: Checker ke Salary Register me payments table nahi.
  - W-33: Other income ke facts sab "text".
  - W-34: koi report `either` nahi bhejti.
  - W-35: job kabhi ruk jaata hai.
  - W-36: company code guide me nahi.
  - W-37: 5.4.1 notes nahi.

## 5. App me kya theek kiya (is phase me)

- **F-25-1 (Salary Register):** website wahi panna dobara bheje to app ab rows dobara nahi jodta. Pehle wahi 100 rows 20 baar judti thi. Ab table rukti hai aur saaf likhta hai: "Website ne aage ki rows nahi bheji: 100 of 352 dikh rahi hain."
  - Live dobara chalaya: PASS.
- **F-25-2 (badi file, lambi report):** Payments Register jaisi lambi list me PDF dabane ke baad list neeche rows laati rehti hai aur button dobara banta hai. Pehle isse background ka kaam beech me chhoot jaata tha aur file share nahi hoti thi. Ab kaam button se alag chalta hai, aur naya button wahi progress dikhata hai.
  - Live: Bills Excel aur Payments PDF dono share hui.

- **F-25-3 (Home Checking strip):** jinke paas Checking ka haq nahi hai (challan wale Site Supervisor), unhe dheemi internet par ek pal ke liye khaali "Checking me baaki" patti dikh jaati thi, phir gayab hoti thi. Ab woh patti sirf unhe dikhti hai jinki list me Checking hai.

## 6. Entry forms

**Entry forms (naya bill, payment, challan wagairah banana) app me abhi BAND hain.** App sirf dekhne, Checking aur reports ke liye hai. Jab aap phone test karke is sign-off ko **manzoor** karenge, tabhi entry wala phase shuru hoga. Create form ka "days" box bhi usi phase me banega (MAPPING.md).

## 7. Live pending (website par abhi nahi ho saka)

- `either` gate live (JRN-564): website ki koi phone report abhi `either` nahi bhejti (W-34).
- Asli Check / Flag / Reject: is phase me jaan-bujhkar roka gaya (likhna mana tha). Asli faisla website ke saath Phase 24 me ho chuka hai.

## 8. Phones aur sessions

- **phones []:** ST7301, WA2606 aur TE3200 teeno me (website se padha, 17 Dec ~08:50 UTC).
- **Sign out:** app ke sessions app ke andar se band kiye. Website ka `POST /sign-out` nahi bheja: woh us vyakti ke **saare** session (aapki website bhi) band kar deta, isliye wahan sirf token apne aap 8 ghante me khatam honge. Kisi ka account ya company band nahi ki gayi. Koi data likha nahi gaya.
  - Website tak sirf ye gaya: report jaanch ke kaam (Check everything, badi file) aur Checking entry kholne par uski 30 second wali ghadi.

## Run line (ant me)

tsc 0 · unit tests 127 / 127 (13 suites) · offline suite 70 PASS / 0 FAIL / 42 live-only (112 me se) · release check theek · REPORTS-CHECK.md "Phase 25" me har report ki line.
