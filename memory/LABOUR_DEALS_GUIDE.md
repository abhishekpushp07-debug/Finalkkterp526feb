# Labour Register ke Deals — guide (owner plan 2026-11-29, pockets L1–L7; Preview me bana, Live par owner ke deploy ke baad)

## Deal kya hai
- **Deal = ek site + ek contractor.** Ek site aur ek contractor ka ek hi deal hota hai; usme hisse jodte / band hote rehte hain.
- Deal banana **zaroori nahi**. Bina deal ke register bilkul pehle jaisa chalta hai. Purani saari entries "Bina deal" hain; unme kuch nahi badla.
- Deal aur hisse **sirf Owner aur Super Admin** banate / badalte hain (Labour Register → "Deals" tab → "Naya deal"). Koi naya haq nahi bana.

## Hissa aur uska tareeka
Har hisse ka naam owner deta hai (jaise "Plinth tak", "Pehli chhat") aur har hisse ka **ek** tareeka hota hai:

| Tareeka | Entry ki rakam | Bill kaise banta hai |
|---|---|---|
| **Fixed amount** | ₹0 (haazri aur kaam dono sirf record) | "Fixed deal ki kist" se, kul Fixed rakam tak |
| **Haazri par** | ginti × rate (pehle jaisa) | "Register se bill" (entries se, pehle jaisa) |
| **Kaam par** | matra × rate (pehle jaisa) | "Register se bill" (entries se, pehle jaisa) |

- Haazri / Kaam wale hisse par us hisse ke **apne rate** likhe ja sakte hain (zaroori nahi). Na likhe hon to contractor ki rate list ka rate entry me aata hai.

## Rozana entry
- Site aur contractor chunne par, deal ho to **"Hissa"** chunna hota hai (ya "Bina deal").
- Hisse ka tareeka apne-aap lagta hai; "Rakam kis par" ka button tab nahi dikhta.
- Fixed hisse ki entry par **"Fixed deal"** ka nishaan hota hai. Woh Checking me jaati hai, par "Bill baaki" me nahi ginti aur "Register se bill" ki list me nahi aati.
- Entry ka hissa bill banne tak badla ja sakta hai; badalne par entry dobara Checking me jaati hai.

## "Fixed deal ki kist"
- Button: Labour Register ke upar **"Fixed deal ki kist"**, ya Deals tab me hisse ki line par **"Kist ka bill"**.
- Site, contractor, hissa chuno → **Fixed rakam, Ab tak ka bill, Baaki** dikhta hai → kist ki rakam, tareekh, GST % → pehle saaf line me batata hai kya banega, phir "Haan, bill banao".
- Saari kist mila kar Fixed rakam se zyada nahi ho sakti (do log ek saath dabayein tab bhi ek hi banti hai).
- Kist ka bill ek aam register bill hai: Checking, GST, "Individual TDS withheld", Audit switch, payment, ledger sab pehle jaise. Uski line aur rakam bill form se nahi badalti.
- Kist ka bill wahi bana sakta hai jo aaj "Register se bill" bana sakta hai. "Seedha New Bill band" wala switch ise nahi rokta.

## Badlaav (kuch delete nahi hota)
- Har badlaav **wajah ke saath** deal ki "History" me likha jaata hai (kisne, kab, kya se kya).
- Fixed rakam badh ya ghat sakti hai, par **ab tak ke bill se kam nahi**.
- Jis hisse me entry ya bill ban chuka, uska **tareeka nahi badalta**: use "Band" karke naya hissa jodiye.
- **"Band"** hisse me nayi entry aur nayi kist nahi banti; uski baaki rakam dikhti rehti hai. Owner / Super Admin use dobara **"Chalu"** kar sakte hain. Band hisse ki purani entry me sudhaar ho sakta hai.

## Kaun kya dekhta hai
- **Owner, Super Admin aur jo bill bana sakte hain:** Fixed rakam, bill bana, baaki, tulna aur History.
- **Munshi / baaki log:** sirf hisse ka naam, tareeka aur Chalu / Band. Fixed rakam nahi dikhti. (Haazri / Kaam wale hisse ka apna rate unhe dikhta hai: wahi rate unki entry me bharta hai.)
- **Phone par:** Deals tab me har hissa ek chhote block me dikhta hai (naam, tareeka, Fixed / Bill bana / Baaki, buttons); side me khiskana nahi padta.

## Contractor report
- Jis contractor × site ka deal hai, uski line ke neeche **hissa-wise** table: tareeka, entries, haazri, kaam, entries ki rakam, aur Fixed hisse ke liye Fixed rakam / bill bana / baaki.
- Fixed hisse ki **tulna** (sirf jaankari, paise par koi asar nahi): "haazri ke hisaab se ₹X · kaam ke hisaab se ₹Y · Fixed ₹Z".
- Upar ki line ke purane number (Kul rakam, Bill bana, Bill baaki) entries se hi bante hain, pehle jaise. Excel me nayi sheet "Hisse".

## Faisle jo build me liye gaye (owner dekh le)
1. **Reject hua kist ka bill ginti me rehta hai.** Aaj ke bill ke niyam me rejected bill bhi contractor ke baaki me rehta hai (operator use theek karke dobara bhejta hai), isliye uski rakam hisse ke "bill bana" me ginti rehti hai. Sirf "cancelled" bill apni rakam "baaki" me lautata hai. (Aaj app me bill cancel karne ka button nahi hai.)
2. Kist ke bill me GST % bill banate waqt hi lagta hai (jaise "Register se bill" me); baad me bill ki rakam nahi badalti.
3. Hisse ka naam badalne par us hisse ki entries par naya naam dikhta hai; pehle bane kist ke bill ki line par purana naam rehta hai.
4. Contractor report me woh deal bhi dikhta hai jiski us mahine koi entry nahi par kist ka bill bana ho.

## Jaanch
- `backend/tests/test_labour_deals_iter333.py` (7 jaanch, ST7301): deal sirf Owner banata hai; ek site + contractor ka ek deal; entry hisse ke tareeke se; Fixed entry ₹0 + Checking + bill list se bahar; munshi ko paisa nahi dikhta; kist Fixed se zyada nahi (do saath me bhi); kist ka bill lock; badlaav ke niyam + history; report hissa-wise.
- Purane register ki jaanch (`test_labour_register_iter268.py`, `_roles_iter269.py`): 13 pass, bina kisi badlaav ke.
