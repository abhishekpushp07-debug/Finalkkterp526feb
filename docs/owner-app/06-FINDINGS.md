# 06 — Findings, "Nahi bani", khud liye gaye faisle

Yeh panna website wale project ne likha hai. Website me kuch "theek" nahi kiya gaya; jo dikha woh yahan likha hai taaki owner tay kare.

## Findings (website me jo dikha)

| # | Kya dikha | Kahan | Pipeline kya karta hai |
|---|---|---|---|
| F1 | "Active Loans" card par click se Loan Aggregate popup khaali khulta hai (loan ki list sirf "Loan Aggregate Report" card ke saath aati hai). | Company Insights | Website jaisa: "Active Loans" se khaali list; "Loan Aggregate Report" se poori list. |
| F2 | Purana "route inventory" check (`tools/route_drift_guard.py`) is kaam se pehle se fail hai: uski suchi mahino purani hai (517 routes ki suchi, ~380 naye routes darj nahi). | Website ka andar ka tool | Chheda nahi gaya. Pipeline ke naye pate access-control ki asli suchi (`route_policies.json`) me darj hain. |
| F3 | Global history ka address har badlaav ke saath poora purana aur naya record (`old_values`, `new_values`) bhi bhejta hai; screen sirf badle hue fields dikhati hai. | Global history | Pipeline sirf badle hue fields bhejta hai; password / PIN / token / hash jaise naam wale field ka maan `[hidden]`. |
| F4 | Tax Summary (GST + TDS) me site ka filter nahi hai; yeh report hamesha poori company ki hai. | Government money | Website jaisa: site filter nahi. Site ke hisaab se TDS dekhna ho to TDS Register me site filter hai. |
| F5 | Bank Book (bank account), Loan & Interest (loan) aur Site Cost (site) ki chunne wali list ek baar me 25 naam deti hai; baaki naam ke **pehle akshar** likhne par aate hain (beech ke shabd se nahi milte). | Books | Pipeline wahi list poori kar ke deta hai (25-25 padh kar), search ke saath. Number wahi. |
| F6 | Bank Book ki table ka neeche ka "Money in" jod, upar ke "Money in" tile se zyada ho sakta hai: tareekh wali opening line table me alag line hai ("Opening added in period"). | Books → Bank Book | Dono number website jaise; Report check me alag-alag jaanche jaate hain. Guide me likha hai. |
| F7 | Global history me "Module" likhne wala box hai, list nahi; owner ko module ka andar ka naam (jaise `bills`) pata hona chahiye. | Global history | Website jaisa: likha hua. Global list `modules` alag se di gayi hai, app chahe to usse sujhaav de. |
| F8 | P2 reports ke "Party" filter me sirf Supplier type ke naam aate hain, ek baar me 80, search ke saath. Doosre type ke Individual chune nahi ja sakte. | P2 reports | Website jaisa. |
| F9 | Company Insights site-limited user ko website par mana hai ("needs company-wide access"), jabki uske paas report ka haq hota hai. | Company Insights | Pipeline ki suchi me site-limited user ko yeh group nahi aata. |
| F10 | PC ki nayi entry hamesha "Cash" (Factory Cash Wallet) me jaati hai; "Cash nahi" sirf purani entries me hai. Jis company me Factory Cash Wallet set nahi, wahan PC entry banti hi nahi. | PC | Website jaisa. Teen test companies me PC ka data nahi tha; PC reports chauthi test company me jaanchi gayin. |
| F11 | Universal Report me ek user ki sirf 3 books rakhi jaati hain; chauthi banane par sabse purani hat jaati hai. App se bani book website par bani book ko hata sakti hai. | Universal Report | Website jaisa. Guide me likha hai; hati hui book par saaf line aati hai. |
| F12 | Preview me kabhi-kabhi ek maang 35–70 second leti hai, jabki server ke apne record me wahi maang 1 second se kam ki hai. Yeh Preview ke network ki baat hai, pipeline ya website ke hisaab ki nahi. | Preview | Kuch nahi badla. Live par dekhna hoga. |
| F13 | CEO panel (platform ka apna sign-in; kisi company ka user nahi) Emergency Lock se safed **nahi** hota. Usme lock ki hui company ka naam, ginti aur bills / payments ki list pehle jaisi dikhti hai. CEO panel me lock kholne ka koi button nahi hai. | Emergency Lock | Chheda nahi gaya (plan ki list: owner, partner, staff, Super Admin, CA link). Owner chahe to CEO panel me bhi us company ke panne safed kiye ja sakte hain. |
| F14 | "5 galat code → 15 minute" ki ginti phone / computer ke network pate (IP) se hoti hai. Ek hi office WiFi ke sab log ek hi ginti me aate hain; aur alag-alag network se koshish karne wale ko har network par 5 koshish milti hain. | Emergency Lock, Link code | Plan jaisa ("us phone / computer se"). 6-digit code andaze se lage to sirf lock lagta hai; kholne ko 10-digit chahiye. |
| F15 | Lock / Open / Link code ki chhaap server ke gupt hisse (`JWT_SECRET_KEY`) se banti hai. Yeh gupt hissa kabhi badla gaya to purane code kaam nahi karenge: Security page "Set the codes again" dikhata hai. **Agar us waqt company lock ho, to Open code se nahi khulegi** (haath ka kaam). | Emergency Lock | Koi nayi secret key nahi banayi (plan: code Settings se, secret key se nahi). Live par is gupt hisse ko lock ke dauraan na badlen. |

## Global list jo website ki report ke filter me nahi hai (owner ka point 8)

Poori table: `03-GLOBAL-LISTS.md` → "Kis report ke filter me kaun si global list hai". Saar:

- **Supplier / Individual ki poori list filter me:** sirf Universal Report, Dues & Advance Book aur Individual ledger me. P2 reports me adhoori (F8). Current Status, Company Insights, Bank Book, Cash Day Book, PC, TDS Register, Tax Summary me Individual ka filter hai hi nahi.
- **Individual types:** Universal Report aur Total Party Dues me poori; Dues & Advance Book me sirf woh types jo us book me aaye hain.
- **Items aur Item categories:** sirf Universal Report me.
- **Sites:** zyaadatar reports me poori. Nahi hai: Company Insights (panne par), Bank Book, Loan & Interest, Lender Statements, P2 reports, Salary TDS baaki, Tax Summary (F4), Employee tracking, Global history. Site Cost me adhoori (F5).
- Company Insights ke popups, Concurrent reports aur Checking me filter ki list "report ki apni" hai: sirf woh naam jo us report me aaye hain.

Pipeline ne inme se koi filter apni taraf se nahi joda (website aur app ka number ek rahe). Jodna hai ya nahi, owner tay kare.

## "Nahi bani"

| # | Kya | Kyun |
|---|---|---|
| N1 | Reports Hub ki catalog reports (Quick Reports 26, Full Reports 59, Expense Reports 9, Inventory Reports 10) pipeline me nahi hain. | Owner ki report list (plan ka section 5) me nahi hain. Inka zyaadatar data Universal Report ki books me hai. Chahiye to owner bataye kaun si. |
| N2 | ~~Checking me ek entry ko khol kar uski poori detail app me dekhna.~~ v4 me ban gaya (`01-PIPELINE.md` §13). | Plan me Checking "ginti aur list" tak hai. Website par entry kholna "review shuru" bhi karta hai (likhne wala kaam), isliye app me nahi. |
| N3 | Salary TDS jama karna / cancel karna, Universal Report ka view save karna, chapters ka usual order badalna. | Likhne wale kaam hain; v4 me sirf Create (4.2 se 13), photo aur Checking khule. |
| N10 | App se edit, delete, cancel, Settings; supplier ka Bill. | v4 Phase 1 plan: app se sirf 7 nayi entry + Checking. Supplier ka maal sirf Challan se. |
| N11 | Bina internet ke form bhar kar baad me bhejna; push / SMS. | Plan: internet zaroori; koi nayi paid seva nahi. |
| N4 | Android app "धर्म" khud (Darshan parda, 20 photos, keypad, Home, report screens). | Plan: App Agent banata hai, is guide se. Yahan sirf website ki taraf ka kaam aur guide. |
| N5 | Live par owner ke asli Lock code aur Open code. | Sirf owner khud, Live par, Settings → Security me type karta hai. Tab tak Live par Emergency Lock band hai. Preview me sirf test company ke test code hain. |
| N6 | Unlink ya Lock hote hi phone ko usi pal khabar (push). | Koi push seva nahi jodi gayi (plan: koi nayi seva nahi). Khula app agli maang par ya 1 minute ke andar (`/alive`) Darshan par aata hai. |
| N7 | "Phone par rakha sab mit jaata hai" ki guarantee server se. | Server phone ke andar kuch nahi mita sakta. Guide me likha hai ki app kya, kab mitata hai (`05-APP-RULES.md` section 7); yeh App Agent ki zimmedari hai. |
| N8 | Open code kho jaye to app ke andar se kholna ("forgot code"). | Plan: aisa koi raasta nahi banega. Tab database me haath ka kaam chahiye. |
| N9 | Link code ko SMS / OTP se phone number par bhejna. | Plan: SMS / OTP nahi. Suraksha Owner ke Approve, ek baar ke code aur PIN se hai. |

## Khud liye gaye faisle

| # | Faisla | Kyun |
|---|---|---|
| D1 | Pipeline website ke apne address ko server ke andar, usi user ke sign-in se padhta hai. | Ek hi formula, ek hi haq, ek hi number. Pipeline me koi doosra hisaab nahi. |
| D2 | Jahan website ki screen khud jod lagati hai (jaise "Recognised Income", ya popup me chune hue suppliers ka Grand Total), pipeline wahi jod usi kram me lagata hai aur guide me likhta hai. | App ko koi hisaab na lagana pade. |
| D3 | Guide me test companies ke naam "Test company A / B / C / D" likhe hain; namoonon me phone number, IP aur PAN mita diye jaate hain. | Guide me koi code, phone ya asli data nahi likhna. |
| D4 | Universal Report ka apna darwaza hai (`/universal/...`), website ke book-maker ka seedha raasta. | Badi book pehle banti hai, phir padhi jaati hai — website jaisa. Koi doosra hisaab nahi. |
| D5 | "Mera samay" aur "Mahine ka score" har sign-in kiye user ko milte hain. | Website par bhi yeh do panne sab ke liye khule hain. |
| D6 | Government money = TDS Register (bill, payment, Salary TDS, Govt TDS) + "Salary TDS — Govt ko dena baaki" + Tax Summary (GST + TDS). | Website par inhi teen jagah yeh poora hisaab hai. "TDS with Govt" = TDS Register ka "Govt TDS" tab; "Govt ko dena baaki" = "Individual TDS to deposit" aur Salary TDS baaki. |
| D7 | PC reports ko sach ke number se jaanchne ke liye chauthi test company (wallet wali) me 3 test PC entries (₹4,700.75) aur 1 test officer banaye gaye, website ke apne form ke raaste. | Kisi test company me PC ka chalta data nahi tha. Is se us test company ka Current Status theek utna hi badla (PC cost ₹4,700.75). |
| D8 | Ek test company me 2 test PC officers bane the (entry nahi ban payi: Factory Cash Wallet set nahi); unhe "inactive" kar diya gaya. | Test company saaf rahe. |
| D9 | Report check har report ka apna hai; `GET /check` ek saath sab chalata hai. Raat ka koi apne-aap chalne wala check nahi bana. | Plan: koi naya apne-aap chalne wala kaam nahi. |
| D10 | Code ki chhaap: PBKDF2-HMAC-SHA256 (2 lakh chakkar), jisme server ke gupt hisse se nikli chaabi milti hai. Database me sirf chhaap hai; code kahin nahi. Link code aur phone ki `device_key` ki bhi sirf chhaap rakhi jaati hai. | Plan section 12: jo sirf database ya backup padhe use code na mile. Ek hi code hamesha ek hi chhaap deta hai, isliye code akela bhi apni company dhoondh leta hai. |
| D11 | Lock ka jawab = status `451`, khaali `detail`. Website `451` milte hi safed ho jaati hai; app Darshan par. | Ek hi saaf nishaan, jo kisi aur error se nahi takrata, aur jisme koi shabd nahi. |
| D12 | Open ke baad lock se pehle ke saare sign-in (website aur app) khatm: sab apne PIN se dobara aate hain. Jude phone jude rehte hain. | Plan: "sab log apne PIN se dobara sign-in karte hain". |
| D13 | Phone ka `token` 8 ghante tak, sirf memory me, aur sirf `/api/owner-app/v1/...` par chalta hai. | App sirf padhne ke liye hai; phone kho bhi jaye to us token se website par kuch likha nahi ja sakta. |
| D14 | Phone par galat PIN ki ginti us phone ki apni hai; user ke website wale PIN ki ginti nahi badalti. | Jiske haath phone lage woh galat PIN daal kar owner ko website se bahar na kar sake. |
| D15 | Lock ke dauraan: mail / summary / alert nahi jaate (baad me bhi nahi bheje jaate); photos hatane wala raat ka kaam ruka rehta hai; raat ka backup, monthly statement / book aur employee report banna chalta rehta hai. | Plan: mail band, backup chalu, kuch delete nahi. Apne-aap banne wali report rukne se baad me khaali din reh jaate. |
| D16 | Lock / Open / code set hone ka record sirf Security page par (aakhri 50), sirf Owner ko. Phone ka Approve / Link / Unlink Record history me likha jaata hai. | Plan point 38. Phone kisne joda yeh owner ko history me dikhna chahiye; lock ka zikr kahin aur nahi. |
| D17 | "Android app" aur "Security" panne sirf Owner ke liye hain; Super Admin ko bhi nahi khulte. | Plan: "Sirf Owner". |
| D18 | "Choose a different code" ki 3 koshish har company ki, har din (IST) ki hain. | Plan section 12, point 5. |
| D19 | App ka keypad: phone juda nahi → 8 ank Link code; juda hai → 4 ank PIN. 10 second kuch na type ho to ank bhool jao. | Plan me ek hi chhupa keypad hai; app ko pata hona chahiye ki kab kya bhejna hai. |
| D20 | Unlink / purane Link code ki line mitayi nahi jaati; "unlinked" / "expired" likh kar rakhi jaati hai (chhaap hata kar). | Kuch delete nahi; history bani rahe. |
| D21 | Test company (wallet wali) me test Lock / Open code set hain aur website wale project ki test file unhe padhti hai; doosri kisi company me code set nahi. | Plan: mechanism test company me test code se jaancha jaata hai. Asli code owner Live par dalta hai. |
| D22 | User website par band ho to uska khula app `401` paata hai (Darshan), aur dobara chaalu hone par wahi phone bina naye code ke khulta hai. | Plan: "usi pal band". Unlink alag cheez hai; band hona Unlink nahi. |
| D23 | Jaanch = website ka apna save chalta hai aur usi pal `journal` se poora wapas hota hai (number series, wallet, stock, history sab pehle jaise). Sirf ek "rolled_back" command line rehti hai (jaise website ki kisi rok di gayi save ki). | Website ke saare niyam aur number bina dobara likhe; app me koi hisaab nahi. |
| D24 | App ka save key website ke save me `app:{type}:{key}` banta hai; wahi key + wahi values = wahi ek entry. | Network toote ya do tap ho to bhi ek hi entry. |
| D25 | App se photo 10 tak (website par entry 30 tak le sakti hai); sirf JPG / PNG / WebP. | Plan: "ek entry par 10 tak", phone par chhoti karke. |
| D26 | Individual Bill me supplier, Tax Office aur Lender party nahi; party ka asli type website se padha jaata hai (sirf app ka bheja type nahi). Website par "Seedha New Bill" band ho to Jaanch website ki wahi line deta hai. | Plan: supplier ka maal sirf Challan se; website ka switch hi sach. |
| D27 | Checking ka faisla website ke `verify` se: 30 second ghadi, confirm box, Flag / Reject ka reason, apni entry nahi, 2nd Opinion — sab website ka. | Ek hi Checking, do jagah se. |
