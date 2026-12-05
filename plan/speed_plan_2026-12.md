# SitePe World-Best Speed Plan — "Har screen kam se kam 5 guna tez, 1 lakh log tak taiyaar"

(Copy kept on 2026-12-06. Phase 1 was finished in Preview on 2026-12-06; results are in /app/memory/speed/SPEED_MAP.md section 7. Phases 2 and 3 below are still waiting for the owner's go-ahead.)

SitePe ke har hisse ki gehri jaanch (deep audit) karke use kam se kam 5 guna tez banana: screens, reports, entries, files, login aur owner app, sab.
Saath hi platform ko is tarah taiyaar karna ki 1 lakh log ek saath logged-in hon, tab bhi sab smooth chale aur har number bilkul sahi rahe.

## Kiske liye
- **Owner / Super Admin:** Dashboard, Company Insights, Site-trace, Dues book, owner app aur all-entries Excel, jo sabse bhaari hain.
- **Staff, checkers, supervisors:** din bhar entries, lists aur Checking. Inhe har tap par turant jawab chahiye.
- **Client portal aur CA portal ke log:** bahar se aakar reports padhne waale.
- **Aane wali nayi companies:** jab hazaron companies judengi, tab bhi pehli company jaisi speed milni chahiye.

## Core features aur experience
1. **Speed ka naksha (pehle naap, phir kaam):** har screen, har report, har entry-save aur har file ka aaj ka samay naapa jaayega. Ye asli test data par hoga. "5 guna tez" isi naap ke saamne gina jaayega, andaze se nahi.
2. **Screen turant khule (frontend):**
   - App ki files chhoti aur dabi hui (compressed) aayengi.
   - Ek baar aayi files browser mein yaad rahengi.
   - Har page sirf apna hissa laayega, poori app ek saath nahi.
   - Agli sambhavit screen ki taiyaari pehle se ho jaayegi (pre-loading), jaise login ke baad Dashboard.
3. **Jawab halka aur dabaa hua (server):** server ke jawab compress honge aur jaldi bante hain. Har request par login/permission ki jaanch baar-baar database se nahi, balki ek surakshit yaad se hogi. Ye yaad permission badalte hi turant naye niyam leti hai.
4. **Database ki gehri jaanch:** har bhaari query ka "kaise dhoondha" (explain) dekhna:
   - sahi index lagana
   - sirf zaroori fields laana
   - ek-ek party ke liye alag query ki jagah sab ek saath laana
   Koi data delete ya badla nahi jaayega.
5. **Canonical hisaab, ek baar:** har number ka ek hi asli hisaab-engine rahega, jaisa aaj hai. Ek request mein wo hisaab ek hi baar chalega (jaise Site-trace mein loan report abhi 56 baar banti hai). Jawab hubahu same rahenge.
6. **Tez shared yaad (Redis):**
   - Bani hui report sabhi servers ke liye ek jagah yaad rahegi. Data badalte hi wo yaad apne-aap purani ho jaati hai, isliye purana number kabhi nahi dikhega.
   - Login ki seema, "ek waqt mein ek bhaari file" aur background kaam bhi isi se sabhi servers par ek jaise rahenge.
   - Redis band ho jaaye to app MongoDB se sahi chalta rahega, bas thoda dheema. Login ki seema kabhi khuli nahi chhoti.
7. **Kai workers, kai servers:** ek server mein kai workers honge, aur zaroorat par kai server (replica). Har server ek jaisa aur "khaali haath" hoga, yaani koi zaroori yaad sirf ek server mein band nahi rahegi. Isliye load badhne par server jode ja sakte hain.
8. **Bhaari kaam alag line mein:** bade Excel aur bhaari reports background mein banenge ("aapki file ban rahi hai"), taiyaar hone par alert aayega, aur baaki website par koi asar nahi hoga. Raat ke shaant samay mein agle din ki bhaari reports pehle se taiyaar rakhi jaayengi (warm-up), taaki subah turant khulein.
9. **Speed ka pehredaar (regression):**
   - Har pocket ke saath "same answer" ka saboot: saare routes ke jawab, files aur totals, pehle aur baad mein.
   - Har screen ki speed-seema test mein likhi jaayegi. Agar aage koi badlaav kisi screen ko dheema kare, to test fail hoga.
   - Monday mail mein haftay ki dheeri reports ki line, aur dheemapan badhne par owner ko laal banner.

## Speed ke lakshya
"5 guna" ka matlab: aaj ke naap se kam se kam 5 guna kam samay. Jo cheez aaj hi bahut tez hai, uske liye 5 guna ki jagah neeche ki "seema" lakshya hogi.

| Kaam | Lakshya (jo bhi zyada sakht ho) |
|---|---|
| Normal list / detail / entry save | 5 guna tez, ya server par 50 ms se kam (95% requests) |
| Bhaari report (Insights, Site-trace, Dues book, Universal) | 5 guna tez; yaad se 0.3 sec, pehli baar 2 sec ke andar |
| Owner-app Report check | 5 guna tez (aaj ~2.5 sec se 0.5 sec ke aas-paas) |
| App pehli baar khulna (4G phone) | 1.5 sec ke andar; doosri baar 0.5 sec ke andar |
| All-entries Excel | 5 sec ke andar, website par koi asar nahi |
| 1 lakh logged-in log (lagbhag 5,000 requests har second) | koi error nahi; upar ki seemayein bani rahein |
| Galat number | zero |

## User flow (log kya mehsoos karenge)
- Staff login karta hai. Dashboard pehle se taiyaar hai aur turant khulta hai. Entry save hote hi list mein dikh jaati hai.
- Owner subah Insights kholta hai. Raat mein taiyaar ki gayi report turant aati hai. Koi entry badli ho, to naya aur sahi number hi aata hai.
- Owner bada Excel maangta hai. "File ban rahi hai" dikhta hai, owner kaam karta rehta hai, aur file taiyaar hone par alert aata hai.
- Hazaron log ek saath hon, tab bhi kisi ki screen atakti nahi. Bahut zyada bheed ho to saaf sandesh aata hai, kabhi adhoora ya galat number nahi.

## UI/UX feel
- Screens, buttons, reports aur shabd wahi rahenge; bas sab tez hoga.
- Sirf naye sandesh: "aapki file ban rahi hai / file taiyaar hai", aur "abhi bahut log hain, thodi der mein koshish karein". Ye app ki abhi ki shaili aur English labels mein honge.

## Implementation phases
Har phase chhote, alag-alag pockets mein, ek-ek karke chalega.
- Ek pocket doosre ko nahi chhuega.
- Har pocket ke saath uska "pehle / baad" saboot aur wapas jaane ka point hoga.
- Jawab zara bhi badla to pocket wahin rukega.
- Agla pocket tabhi shuru hoga jab pichhla pura aur pakka ho.

### Phase 1 — MVP (abhi banega, sirf Preview mein): naap + sabse bade faayde
| Pocket | Kya hoga | Kya nahi badlega |
|---|---|---|
| 1. Speed ka naksha | Har route, har screen, har file ka aaj ka samay; app files ka size. "Pehle" ke number yahi honge. | Kuch nahi |
| 2. App files halki | Compression, browser-yaad, har page ka alag hissa, agli screen ki pre-loading. | Screens ka roop |
| 3. Server jawab halke | Jawab compress, tez JSON, login/permission jaanch ki surakshit yaad. | Permissions, PIN, niyam |
| 4. Database jaanch | Har bhaari query ka explain, sahi index, sirf zaroori fields, ek saath padhna. | Data (kuch delete nahi) |
| 5. Hisaab ek baar | Site-trace, owner-app check, Insights, Dues book, Universal, Current Status: har report ka apna pocket. | Har report ka jawab hubahu |
| 6. Shared niyam | Login seema, Excel seema, background kaam ek baar: Redis ke liye taiyaar, abhi MongoDB par. | Login ka tareeka, samay-sarni |
| 7. Kai workers | Preview mein kai workers, phir hazaron nakli logon ka load test. | Data, permissions |
| 8. Speed pehredaar | Har screen ki speed-seema tests mein; same-answer saboot ka poora set. | Kuch nahi |

### Phase 2 — Redis aur kai server (Preview)
- Alag Redis service jodna (Preview aur Live ke liye alag database aur alag key, surakshit card se). Shared report-yaad, login seema, file seema aur background kaam sab servers par ek jaise.
- Redis ke bina bhi sahi chalne ka saboot (jaan-boojh kar Redis band karke test).
- Bhaari files aur reports ki background line, "file taiyaar" alert, aur raat ki warm-up.
- Servers ko "khaali haath" banana aur kai servers par Preview load test.

### Phase 3 — Ek baar Live, raat ka chhota Live test, 1 lakh ki taiyaari
- Saare badlaav ek hi baar Live par.
- Raat ke shaant samay Live par chhota load test, sirf ek alag nakli test company par, sakht request-seema ke saath. Koi bhi error badhte hi test turant rukega.
- Test ke baad wo nakli company aur uska saara test data hata diya jaayega. Asli companies ke data ka pehle/baad milaan hoga ki kuch nahi badla.
- 1 lakh logon ka hisaab: ek server kitna sambhaal sakta hai (naap se), aur 1 lakh ke liye kitne server, kitna bada database aur kitna Redis chahiye, uski saaf report.
- Speed nigrani chalu: Monday mail ki line aur laal banner.

## Assumptions (jo faisle bina pooche liye gaye)
- "1 lakh concurrent" = 1 lakh log ek saath logged-in, jinme sabse busy second mein lagbhag 5,000 requests aati hain. Ye aam aadat par aadharit andaza hai.
- Phase 1 aur 2 ke saare badlaav sirf Preview mein. Live par saara kaam aakhir mein ek hi baar jaayega (aapne pehle se manzoori di hai).
- Live test sirf ek alag nakli company par hoga, raat mein aur chhota. Test ke baad sirf wahi company aur uska test data hataya jaayega. Iske alawa Live par kuch bhi delete nahi hoga.
- Preview mein hazaron tak nakli log chalaye jaa sakte hain. Poore 1 lakh ka saboot "ek server ki naapi hui kshamata × servers ki sankhya" se diya jaayega, kyunki ek test machine se 1 lakh log asli roop mein nahi bheje ja sakte.
- 1 lakh ke liye kai server aur bada database chahiye. Agar Emergent hosting par itne server ya bada database na mil sake, to report mein saaf likha jaayega ki aur kya chahiye.
- Redis ek bahar ki managed service hogi (jaise Upstash ya Redis Cloud). Iska account aur key aapse aakhir mein surakshit card se li jaayegi. Tab tak sab MongoDB par sahi chalega.
- Login ki seema Redis band hone par bhi "band" (fail closed) rahegi.
- Yaad (cache) hamesha data-revision se bandhi rahegi. "Thoda purana number chalega" jaisa koi niyam nahi.
- Frozen modules (jaise Labour Deals, Real Stock Status) ke andar koi badlaav nahi. Unhe tez karna ho to sirf bahar se.
- Kisi bhi report, file ya total ka jawab nahi badlega. Sirf samay badlega.
- Raat ki warm-up sirf padhti hai, kuch likhti ya badalti nahi.
- Data kam karne ke liye koi purana record delete nahi hoga (na History, na entries).
