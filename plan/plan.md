# Checking Golden Rule — Second Opinion (Phase 1 of 3)

Ek hi Checking niyam, har tarah ki entry par: Approve hone par value gini jaati hai. Ek aadmi akele reject nahi kar sakta; reject pehle Second opinion mein jaata hai, aur doosre checker ke bhi reject karne par hi entry final "Rejected" hoti hai.

## Who it's for
- **Checkers:** pehli baar check karte hain (Approve / Reject / Flag).
- **Second opinion checkers:** koi bhi doosra checker jisne woh entry na banayi ho, na pehla reject/flag kiya ho. Owner aur Super Admin bhi ho sakte hain.
- **Operators:** entry banane wale. Final Rejected entry ko Edit karke dobara bhej sakte hain.
- **Owner:** poora hisaab ek saaf niyam par dekhna chahte hain.

## Core features and experience

### A. Deep study: aaj kya galat hai
1. **Ek aadmi akele reject kar deta hai.** Ek click mein entry turant final "Rejected" ho jaati hai, aur koi doosri raay nahi li jaati.
2. **Second opinion sirf naam ka hai.** Flag ki hui entry usi queue mein rehti hai, aur koi bhi checker use Pass ya Reject kar sakta hai, chahe usi ne Flag kiya ho. System sirf entry banane wale ko rokta hai.
3. **Reject hone par bhi value judti rehti hai.** Lagbhag har report mein (bank book, P2, bills, baaki, CA aadi) rejected entry gini jaati hai. Sirf PC entries "reject = total mein nahi" chalti hain.
4. **Kuch rejected entries ka koi rasta nahi hai.** P2 collection ki cancel (minus) entry reject ho jaye to na edit hoti hai, na cancel. Woh "Correct and send again" mein hamesha atki rehti hai. Baaki minus/undo entries (payment, wallet kharch, salary ki reversal) mein bhi aisa ho sakta hai; Phase 2 mein ek-ek karke jaanch hogi.
5. **Reject hua kist / Fixed bill "Bill bana" mein gina jaata hai.** Yeh point 3 ka hi nateeja hai.
6. **Bill wale Individual ka TDS deposit Checking mein hai hi nahi.** Deposit karne par bill dobara Checking mein chala jaata hai, lekin deposit khud Pass ya Reject nahi hota. Uska Edit bhi nahi hai.
7. **Bina sudhare rejected entry pass ho sakti hai.** Koi screen ise nahi dikhati, par system rokta bhi nahi ki operator ke sudhare bina rejected entry baad mein pass ho jaye.
8. **Status dikhane wali jagahein sirf 4 haalat jaanti hain:** Pending, Checked, Flagged, Rejected. Isme Checking dashboard, Approval Workflow, Checking reports, Exceptions, Control dashboard aur Android owner app aate hain. Nayi "Second opinion" haalat har jagah dikhani hogi.

### B. Phase 1: Checking dashboard ka naya niyam
- **Approve:** value gini jaati hai (pehle jaisa).
- **Pehla Reject:** entry final nahi hoti, "Second opinion" mein jaati hai. Wajah likhna zaroori hai (pehle jaisa).
- **Flag:** entry seedha "Second opinion" mein jaati hai.
- **Second opinion tab:** Checking dashboard mein naya tab. Har entry ke saath pehle checker ka naam, uski wajah aur tareekh dikhegi.
- **Second opinion ka faisla:** koi doosra checker deta hai (entry banane wala aur pehla checker nahi).
  - Approve kare to entry Checked, value gini jayegi.
  - Reject kare to entry final "Rejected".
- **30 second aur checkbox:** pehle jaisa niyam second opinion par bhi lagega.
- **Paisa:** Phase 1 mein kisi report ki koi rakam nahi badlegi. Pending aur Second opinion wali entries pehle ki tarah gini jaati rahengi.
- **Rejected entry ko bina sudhare pass karna band hoga.** Operator Edit kare to entry phir se nayi Checking mein jayegi.
- **Har jagah nayi haalat dikhegi:** jahan bhi entry ki haalat dikhti hai (Checking counts, Approval Workflow, Checking reports, Exceptions, Control dashboard, Android owner app), wahan "Second opinion" sahi naam aur ginti ke saath aayega. Client portal pehle ki tarah koi Checking nishan nahi dikhayega.
- **Alag Pass/Reject wali screens:** jahan Checking dashboard ke bahar apna Pass/Reject button hai (jaise PC approval), wahan bhi yahi niyam lagega.

## User flow
1. Operator entry banata hai. Woh Pending rehti hai aur value gini jaati hai.
2. Checker entry kholta hai, 30 second dekhta hai, checkbox lagata hai:
   - Approve: Checked. Kaam khatam.
   - Reject (wajah ke saath): Second opinion tab mein.
   - Flag (wajah ke saath): Second opinion tab mein.
3. Doosra checker Second opinion tab kholta hai. Pehle checker ki baat padhta hai, 30 second dekhta hai:
   - Approve: Checked.
   - Reject: final Rejected.
4. Final Rejected entry list mein "Rejected" naam se dikhti hai. Operator chahe to Edit karke dobara bhejta hai, aur woh nayi Checking mein jaati hai.

## UI/UX feel
- Checking dashboard ka look, rang aur flow pehle jaisa rahega. Sirf ek naya tab "Second opinion" aur uski ginti judegi.
- Pehle checker ka faisla ek chhote, saaf card mein dikhega: kisne kiya, kab, aur kyun.
- Jo button kaam nahi kar sakta (jaise apna hi reject kiya hua) woh band dikhega, chhote kaaran ke saath ("Doosra checker hi faisla karega").
- Labels English mein, chhote aur seedhe rahenge.

## Implementation phases
**Phase 1 (MVP, abhi banega): Checking ka do-aadmi niyam.** Upar section B jaisa. Paisa nahi badlega, sirf Checking ka rasta badlega. Har jagah nayi haalat sahi dikhegi. Phase 1 ke baad poora regression hoga (website, Android owner app, client portal) aur Owner ko dikhaya jayega.

**Phase 2 (baad mein, ek-ek module): final Rejected ki value kahin nahi judegi.** Har module apna alag pocket hoga. Pocket se pehle aur baad mein Preview test data par milaan hoga.
- Modules: Bills (kist / Fixed "Bill bana" bhi), Challans, Payments, Daily Kharch, Wallet top-up / transfer, P2 deal aur collection (cancel entry bhi), Salary slip / payment / TDS deposit, Labour Register aur Subcontract bills, Loans, FD / BG, Other income, Site transfer, Stock entries / counts, Opening balance, Staff advance, Govt receipt.
- Har pocket mein website reports, Android owner app, CA book, Tally, Universal Book aur client portal, sab ek saath sahi honge.
- Har pocket se pehle Owner ko seedhi bhasha mein bataya jayega ki uska jude hue hisaab par kya asar hoga. Jaise rejected bill par payment ho chuki ho to woh party ka advance dikhega.

**Phase 3 (baad mein): bache hue kaam.**
- Bill wale Individual ka TDS deposit apni Checking entry banega (bill dobara Checking mein nahi jayega). Edit button milega (wajah ke saath, history mein, dobara Checking). Aage ki tareekh chalegi. Final Rejected deposit kisi bhi hisaab mein nahi judega.
- Atki hui entries (jaise P2 ki rejected cancel entry) ka sahi rasta niklega.
- "Correct and send again" list naye niyam ke saath milayi jayegi.
- Ek aadmi ke kiye purane rejects ki list Owner ko dikhayi jayegi.

## Assumptions
- Second opinion **koi bhi doosra checker** dega (Owner ka faisla). Entry banane wala aur pehla reject/flag karne wala usi entry ka second opinion nahi de sakte.
- Pending entries ki value pehle jaisi gini jayegi (Owner ka faisla). Second opinion ka intezaar kar rahi entry bhi gini jayegi, jab tak final Rejected na ho.
- Second opinion Approve bhi kar sakta hai. Uska faisla pehle checker ke faisle se upar hai.
- Second opinion mein bhi wajah likhna, 30 second aur checkbox, teeno lagenge.
- Jo entries aaj tak ek aadmi ne reject ki hain, woh jaisi hain waisi rahengi. Unki value ya haalat Phase 1 mein nahi badlegi, kyunki PC jaise jagah unki ginti pehle se tay hai. Phase 3 mein unki list Owner ko dikhegi.
- Final Rejected entry delete nahi hoti. History aur list mein "Rejected" naam se rehti hai.
- Final Rejected entry ko Edit karne ka maujooda niyam rahega: Edit karne par entry dobara Checking mein jaati hai.
- Agar company mein ek hi checker hai, to Second opinion wali entries tab tak ruki rahengi jab tak koi doosra checker na ho. Tab tak woh Pending ki tarah gini jaati rahengi.
- Live par kuch nahi badlega jab tak Owner redeploy na kahe. Sab kaam pehle Preview par hoga.
