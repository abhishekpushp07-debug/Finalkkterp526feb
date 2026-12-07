# SitePe Lean Kaam-Kaaj + Deep Audit — "Bhaari kaam scripts karein, baatcheet mein sirf nateeja"
(Purana plan, 2026-12: Lean audit. Naya plan /app/plan/plan.md mein hai. Yeh sirf yaad ke liye rakha gaya hai.)

Aaj se SitePe ka har kaam (pocket, fix, test, audit) lean tareeke se hoga. Poori files padhna, ginti, loop aur milaan scripts karengi, aur baatcheet mein sirf woh aayega jo jawab ke liye zaroori hai.
Isi tareeke se poore platform ka gehra (A–Z) audit hoga. Jo galti milegi, woh golden rules ke saath chhote, alag-alag pockets mein wahin theek hogi. Koi report nahi banegi.

## Kiske liye
- **Owner:** report nahi chahiye. Chahiye ek sahi, halka aur tez platform, aur har pocket ke ant mein 2–4 line ka Hinglish saar: kya theek hua aur kaise jaancha.
- **Platform khud:** paise ka hisaab, Checking, permissions, client portal, CA portal, owner app, reports, files, backups, schedules aur screens.
- **Aage ka kaam:** baatcheet chhoti hone (compaction) ke baad bhi kaam wahin se chale. Kya padha gaya, kya baaki hai aur kaunsi script kya saabit karti hai, yeh sab files mein likha rahega.

## Core features aur experience
1. **Lean kit (bachaayi hui scripts, ek hi jagah)**
   - **Code ki ginti:** har file, uski lines, kis module ki hai, frozen hai ya nahi, aur khatre wale pattern. Jaise company filter na hona, Final-Rejected ka bahar na hona, raw database id bahar jaana, ya site-scope chhootna.
   - **Padhai ka hisaab (ledger):** har file ki sthiti (padhi / sirf scan / baaki) aur kaunsi lines padhi gayi. Koi file do baar nahi padhi jaayegi, aur koi chhootegi bhi nahi. Badli hui file apne-aap "phir padhni hai" ho jaayegi.
   - **Kam dikhana:** har output ek seema ke andar rahega (ginti + upar ki kuch lines). Totals, ranking aur milaan code se honge, andaze se nahi.
   - **Loop code mein:** N routes, N companies ya N files ek hi script mein jaanche jaayenge. Kisi cheez ka intezaar bhi ek hi script karegi.
   - **Privacy mask:** jo bhi output dikhe, usme phone, email, PIN, token aur link-keys `[PHONE_1]`, `[EMAIL_1]` jaise naamon se chhupe rahenge. Asli values kabhi baatcheet mein nahi aayengi. Secrets kabhi print nahi honge.
   - **Kit card:** ek panne ki soochi ki kaunsi script kya saabit karti hai aur kaise chalti hai. Isme aaj ki speed, same-answer, cross-company aur no-login wali jaanch-scripts bhi judengi. Jo script ek baar kaam kar gayi, use dobara likha nahi jaayega, bas phir se chalaya jaayega.
2. **Har kaam ka niyam (aaj se)**
   - Kaam shuru karne se pehle 3–6 jaanch tay hongi (ek ginti, ek test ya ek number).
   - Banane ke baad asli run se saboot liya jaayega.
   - Ek hi jaanch par 3 baar fail ho to kaam rukega aur kaaran bataya jaayega.
   - Har daave par nishaan lagega: **naapa**, **anumaan** ya **andaaza**. Jis kaam par "andaaza" ho, woh poora nahi gina jaayega.
3. **Deep audit ka tareeka (har module ek pocket)**
   - Pehle code ki ginti, phir hotspots ki soochi. Sirf hotspots ki zaroori lines padhi jaayengi.
   - Jaanch code se hogi: route-by-route, company-by-company, aur number-by-number milaan.
   - Galti milne par:
     - Chhoti, surakshit galti usi waqt theek hogi, pehle/baad ke saboot ke saath.
     - Badi galti apne alag pocket mein theek hogi.
     - Har fix ke saath ek pehredaar test bhi judega, taaki galti wapas na aaye.
4. **"Surakshit fix" ki seema:**
   - Fix kisi sahi number, permission, privacy, login/PIN, frozen module ya saved data ko nahi chhuega.
   - Agar koi number galat nikla, to use sahi karna apna alag pocket hoga. Sahi number haath se gin kar saabit kiya jaayega.

## User flow
1. Owner area batata hai, ya sirf "continue" kehta hai. Tab audit neeche wale default kram mein chalta hai.
2. Scripts ginti aur jaanch karti hain. Baatcheet mein sirf nateeje aate hain.
3. Galti mile to woh chhote pocket mein theek hoti hai. Pehle/baad ka saboot liya jaata hai aur pehredaar test judta hai.
4. Pocket ke ant mein owner ko 2–4 line ka saar milta hai. Phir agla pocket shuru hota hai.

## UI/UX feel
- App ki screens, shabd aur buttons wahi rahenge. Koi screen tabhi badlegi jab galti usi screen mein ho.
- Owner se baat chhoti aur Hinglish mein hogi. Koi PDF, lambi report ya badi soochi nahi.

## Implementation phases
Har kaam chhote, alag-alag pockets mein hoga. Ek pocket doosre ko nahi chhuega. Agla pocket tabhi shuru hoga jab pichhla poora aur pakka ho.

### Phase 1 — MVP (abhi banega, sirf Preview mein)
| Pocket | Kya hoga | Kya nahi badlega |
|---|---|---|
| 1. Lean kit | Ginti, ledger, kam dikhana, privacy mask, loop/poll aur kit card ki scripts. Aaj ki maujooda jaanch-scripts kit card mein judengi. | App ka koi hissa nahi |
| 2. Poore code ki ginti | Har file ki lines, module, frozen-nishaan aur khatre wale patterns. Ledger mein sab files "baaki" ke roop mein darj hongi. | Kuch nahi |
| 3. Chhota trial (sirf padhna) | Ek jaana-pehchana niyam parkha jaayega: Bills aur Payments ke har total, ledger aur export mein Final-Rejected bahar rahe, aur Pending/Second Opinion gine jaayein. Har jagah code se dhoondh kar test data par milaan hoga. | App ka koi hissa nahi |
| 4. Trial ka fix (agar mile) | Trial mein mili chhoti, surakshit galti apne pocket mein theek hogi, pehle/baad saboot aur pehredaar test ke saath. | Baaki sab |

### Phase 2 — Poora A–Z deep audit + fix (Preview)
Default kram (owner koi aur area bataye to woh pehle):
1. Paise ka hisaab: bills, payments, ledgers, dues.
2. Checking aur Rejected niyam.
3. Permissions aur privacy: company, site-scope, client portal, CA portal.
4. Reports aur exports.
5. Owner app aur website ka milaan.
6. Files, backups aur schedules.
7. Screens.
8. Speed.

Har module ek pocket hai. Har pocket mein jaanch, fix, saboot, pehredaar test aur ledger update hoga.

### Phase 3 — Hamesha zinda rehne wala audit
- Badli hui file ledger mein apne-aap "phir padhni hai" ho jaayegi.
- Har Live release se pehle poori jaanch-scripts ek saath chalengi: same-answer, cross-company, no-login, trip-budget aur speed-seema.
- Live par kuch bhi tabhi jaayega jab owner deploy kare.

## Assumptions (jo faisle bina pooche liye gaye)
- "Har kaam mein" ka matlab hai ki naye feature, bug fix, test aur audit, sab isi tareeke se honge.
- Owner ke liye koi report nahi banegi. Ledger aur notes sirf kaam ko aage chalaane ke liye memory folder mein rahenge.
- **Galat number ka fix rukega nahi.** Haath se gine saboot ke saath woh apne pocket mein theek hoga, aur owner ko saar mein ek line milegi.
- **Kuch cheezein bina owner ki haan ke nahi badlengi.** Frozen module ke andar ka badlaav, owner ka tay kiya business niyam, kisi bhi data ko delete karna, ya Live par koi kaam. Inke liye owner ko sirf ek line likhi jaayegi.
- Trial ka area (Bills/Payments mein Final-Rejected ka niyam) is plan ka apna chunaav hai, kyunki yeh chhota, jaana-pehchana aur bahut zaroori niyam hai.
- Test data ke phone aur email bhi baatcheet ke output mein chhupaaye jaayenge.
- Doosre tool ki 55-page PDF wali shaili nahi apnaayi jaayegi. Sirf uska "ledger + pocket notes + saboot" wala tareeka liya jaayega.
- Pichhli Speed Plan ke Phase 2 aur 3 band nahi hue hain. Woh /app/plan/speed_plan_2026-12.md mein surakshit hain, aur owner ke kehne par aage chalenge.
- Upstash Redis ki keys save hain, par Speed Plan Phase 2 tak istemaal nahi hongi.
- Saara kaam Preview mein hoga. Koi deploy nahi.
