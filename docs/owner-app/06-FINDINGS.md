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
| N2 | Checking me ek entry ko khol kar uski poori detail app me dekhna. | Plan me Checking "ginti aur list" tak hai. Website par entry kholna "review shuru" bhi karta hai (likhne wala kaam), isliye app me nahi. |
| N3 | Salary TDS jama karna / cancel karna, Universal Report ka view save karna, chapters ka usual order badalna. | Likhne wale kaam hain; pipeline sirf padhta hai. |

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
