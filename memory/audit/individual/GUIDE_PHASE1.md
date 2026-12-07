# Har Individual ka Hisaab — Phase 1 Business-Logic Audit (Guide)

Date: 2026-12-07 · Preview only · app, data aur Live mein kuch nahi badla.
Plan: `/app/plan/plan.md` (owner ke 9 niyam). Pichhle manzoor niyam: `/app/plan/plan_final_guideline_2026-11-26.md` (26 Nov, Pocket 1 live rule `backend/kharcha_live.py`).

Kaise naapa:
- Data: Preview test company ST7301 (sabse zyada data), wallet ke liye WA2606. Sirf padha, kuch likha nahi.
- Tools (read-only): `backend/tests/tools/lean/individual_audit.py ST7301 WA2606` (Mongo), `individual_audit_http.py` (owner login, sirf GET: card, Dues book, Insights).
- Card ka number: `/api/dashboard/company-report/current_status_v1` (2020-01-01 se 2026-12-31).
- Preview mein transporter / consultant / rented type nahi hain. Inka hisaab code se dekha; bank / govt / naye type ek hi raaste par chalte hain.

---

## Saar (sabse zaruri baatein)

| # | Kya mila | Kitna bada |
|---|---|---|
| F1 | Labour contractor, subcontractor, bank, govt aur owner ke banaye har type (transporter, consultant, rented...) ki **payment kahin kharcha mein nahi ginti**. Inka bill bhi kharcha nahi (yeh sahi hai). Natija: inka kharcha 0. | **Bada.** ST7301: 71 payment, ₹6,55,777. Card par "Non-supplier payments" sirf ₹2,550. WA2606: wallet se subcontractor ko ₹2,000 bhi gayab. |
| F2 | Card "Advance to Supplier" ko kharcha ginta hai (ST7301 ₹1,91,261). Naya niyam: supplier ki payment kabhi kharcha nahi. | Faisla chahiye (26 Nov ka niyam alag tha) |
| F3 | Staff ka kharcha aaj **salary jo bani** hai (ST7301 ₹54,66,819), payment nahi (₹8,26,291). Naya niyam: payment = kharcha. | Faisla chahiye. ST7301 Total Expense ₹46,40,528 kam hoga |
| F4 | Lender ka kharcha aaj **byaaj jo due hua** hai; mool ki wapsi kharcha nahi. Naya niyam: payment = kharcha (isme mool bhi aa jaata). | Faisla chahiye |
| F5 | Challan form mein sirf maal (stock) wale item. Contractor / transporter / consultant jaise service wale individual ka "challan" **Labour Register** ki entry hai. Staff aur lender ka challan kahin nahi. | Naam aur jagah ka faisla |
| F6 | Supplier ke ledger aur Dues book mein **sirf bill** hain, bina-bill challan nahi. Card par woh challan kharcha hai. | ST7301: 127 challan, ₹30,675 |
| F7 | Wallet ka category kharch Checking Dashboard mein nahi (Roznamcha Expense Review page par hi check hota hai). | Pehle se tay; Phase 2 Wallet |
| F8 | Insights: "Concurrent Party (Except Suppliers)" mein sirf staff + lender. Contractor, subcontractor, bank, govt, naye type "Concurrent Supplier" mein jaate hain. Card ki "Supplier payment (sirf jaankari)" mein bhi contractor ki payment judi hai. | Dikhane ka badlaav |
| F9 | Card par supplier / lender / salary / baaki individuals ka **baaki** nahi dikhta. Cumulative kharcha bana hi nahi. | Naya kaam (Phase 3) |
| F10 | Purani P&L wali ginti (`profit_engine`: Site Performance report, Profit Settings API) abhi bhi contractor ka **bill** kharcha ginti hai, challan aur advance nahi. ST7301: ₹1,27,19,618 vs card ₹1,25,64,296. | Ek number har jagah nahi |

**F1 ki jad:** payment save hote waqt `routers/transactions.py::settles_liability` aur `wallet_payments.py::_payable` har "bill wali" type (supplier ke alawa bhi) ki payment par `cost_basis = liability_settlement` likhte hain. Yeh 23 Nov ka purana niyam hai ("bill wali party ka kharcha = bill"). 26 Nov ke live niyam (`kharcha_live.payment_query`) mein aisi payment kharcha se bahar hai, aur bill sirf Supplier ka ginta hai. Isliye beech ke type kahin nahi ginte. Test `test_kharcha_live_iter271.py` ne payment seedha DB mein daali (bina `cost_basis`), isliye yeh pakda nahi gaya. Asli entries 1 Jan 2027 se shuru hongi, isliye abhi koi asli number galat nahi hua. Live par alag se naapa nahi.

## Owner ke faisle (Phase 2 se pehle)

| # | Sawaal | Aaj | Naya niyam | Sujhaav |
|---|---|---|---|---|
| D1 | Contractor, bank, govt aur naye types ki payment kharcha mein ginein (F1)? | Kahin nahi ginti | Haan, payment = kharcha | Haan (dono niyam yahi kehte hain) |
| D2 | Supplier ko bill + challan se zyada diya paisa (advance) kharcha rahe? | Haan, jab tak bill na aaye | Nahi | Owner bataye |
| D3 | Staff: salary jo bani, ya payment? | Salary jo bani | Payment | Owner bataye |
| D4 | Lender: byaaj due, ya payment (mool samet)? | Byaaj due | Payment | Owner bataye |
| D5 | Service wale individual ka challan: Labour Register hi rahe (naam saaf ho), ya Challan list mein bhi dikhe? | Sirf register | Har type ka challan | Owner bataye |
| D6 | Supplier ke baaki / advance mein bina-bill challan jude? | Nahi | Haan | Haan |
| D7 | Concurrent reports: Supplier report mein sirf Supplier, baaki sab Except Suppliers mein? Bank / Govt kahan? | Payable sab supplier mein | — | Owner bataye |

**Owner ke jawab (7 Dec):**
- D1, D3, D4: Supplier ko chhod kar har individual ko diya har payment kharcha hai, advance bhi, bill chahe zero ho ya kuch bhi. Isme contractor, staff ki salary, lender, bank, govt aur naye types sab aate hain. Payment module (bank) ho ya Wallet (cash), dono payment list mein dikhte hain aur dono kharcha hain.
- D2: supplier ka advance sirf dikhega ("itna advance diya"), kharcha nahi ginega. Supplier ki har payment payment list mein dikhegi, par kharcha nahi.
- D6: bina-bill challan kharcha hai aur supplier ke baaki mein bhi judega. Ledger mein aise challan ka rang alag hoga (peela).
- Abhi baaki: D5 aur D7.

D3 aur D4 se Cumulative kharcha (niyam 9) seedha judta hai. Aaj salary jo bani wahi kharcha hai. Agar staff ka due bhi joda, to wahi rakam do baar gin jaayegi. Payment wala niyam ho to "kharcha + due" = har party ka (bill aur payment mein jo bada ho), aur koi dohra nahi.

---

## Pocket pages

### A · Party types
- **Niyam:** saare types; kiska apna module; challan mein pehle type, phir party.
- **Aaj:** 7 default types (supplier, subcontractor, labour_contractor, staff, lender, bank, government). Naya type banane par `{code}_bill` aur `{code}_payment` apne aap bante hain (`routers/party_types.py`). Staff aur lender ko chhod kar har type "bill wali" (payable) hai. Challan, Bill aur Payment form mein pehle Party Type, phir party.
- **Apna module:** staff (Salary), lender (Loans), labour contractor / subcontractor (Labour Register, Deals, Subcontracts), supplier (Challan, GRN, stock). Bank ke FD/BG party se jude nahi (sirf bank ka naam). Govt (receipt = income) aur naye types ka apna module nahi.
- **Farak:** koi bada nahi. "Bill nahi banta" (no_bill) ka nishaan code mein hai par screen par nahi, aur kisi type par laga nahi.
- **Haan chahiye:** nahi.

### B · Challan
- **Niyam:** har type ka challan; challan bill mein convert ho.
- **Aaj:** Challan form har type leta hai, par item sirf maal wale (`reject_service_items`), aur party ki categories ke andar. Service party (contractor, transporter, consultant) par sirf service categories hoti hain, isliye unka challan Challan form se nahi banta. Unka challan **Labour Register** entry hai (number LR..., Checking mein jaati hai, Challan list mein nahi). Register supplier, staff, lender ko chhod kar har type leta hai. ST7301: 274 challan, sab supplier ke.
- **Farak:** staff aur lender ka challan kahin nahi. Transporter / consultant ke liye "Labour Register" naam ulajhata hai.
- **Haan chahiye:** D5.

### C · Challan → Bill
- **Niyam:** Supplier ka bill sirf challan convert karke.
- **Aaj:** seedha "New Bill" band hai (owner ka switch, `bill_switch.py`). Bill challan se, Labour Register se, Deal ki kist se, Subcontract se, ya receipt adjustment se banta hai. ST7301 supplier bills: 147 challan se, 4 purane seedhe. WA2606 ke 14 seedhe bill tests ne switch kuch pal chalu karke banaye. Kai challan → ek invoice bhi convert hi hai.
- **Farak:** switch chalu ho to supplier ka seedha bill bhi ban sakta hai (switch har type par ek saath lagta hai). Register / kist se bane transporter jaise type ke bill ka bill_type "subcontractor_bill" likha jaata hai (sirf naam).
- **Haan chahiye:** kya supplier ke liye switch hamesha band rahe?

### D · Supplier kharcha
- **Niyam:** challan hi kharcha; convert tak challan ki rakam, baad mein bill ki.
- **Aaj:** bilkul yahi (`kharcha_live.supplier_events`): challan apni tareekh par, bill par sirf farq. Rejected / cancelled nahi ginta. ST7301 card Bill Value ₹68,81,157.
- **Farak:** nahi (card, Insights, Universal Book). Purani P&L ginti alag hai (F10).

### E · Supplier payment
- **Niyam:** payment sirf chukaana; kharcha nahi.
- **Aaj:** payment kharcha nahi. Card par "Supplier payment (sirf jaankari)" ₹50,79,378. **Par** bill + challan se zyada diya paisa "Advance to Supplier" (₹1,91,261) kharcha mein judta hai, jab tak bill na aaye. Opening advance bhi.
- **Farak:** F2. "Supplier payment" mein contractor / subcontractor ki payment bhi judi hai (F8).
- **Haan chahiye:** D2.

### F · Supplier baaki / advance
- **Niyam:** bills (convert tak challan) − payments.
- **Aaj:** Ledger aur Dues & Advance Book sirf bill − payment (ST7301 supplier: bill ₹68,54,337, diya ₹44,30,356, dues ₹26,15,242, advance ₹1,91,261).
- **Farak:** bina-bill challan baaki mein nahi (F6: 127 challan, ₹30,675).
- **Khatra:** ledger aur dues book kai reports ka engine hai (`universal_book.positions`); jodna ho to sab ek saath badlenge.
- **Haan chahiye:** D6.

### G · Payment module (bank)
- **Niyam:** bank ki payment har type ko; payment list, Checking, ledger.
- **Aaj:** cash Payment module se band (sirf bank), cash wallet ya Daily Kharch se. Har payment Checking mein jaati hai aur party ke ledger mein aati hai. Salary aur loan ki payment apne slip / loan se judti hai.
- **Farak:** F1 (beech ke type ki payment kharcha nahi). Lender ko "loan repayment" ke bina saadi payment bhi ban sakti hai, aur woh kharcha ginti hai (chhota).

### H · Wallet → party (cash)
- **Niyam:** wallet ki party payment bhi payment hai: list, Checking, ledger.
- **Aaj:** har party wale wallet kharch ki ek payment banti hai (WA2606: 17/17, ST7301: 9/9). Woh Checking mein jaati hai aur ledger mein aati hai. Staff ko wallet se diya kharcha ginta hai. Supplier ka nahi (sahi).
- **Farak:** F1 yahan bhi: contractor / subcontractor / naye type ko wallet se diya paisa kharcha nahi ginta.

### I · Wallet category kharch
- **Aaj:** Checking Dashboard mein nahi. Roznamcha Expense Review page par check hota hai (WA2606: 10 unchecked, 2 checked, 1 rejected).
- **Farak:** F7. Pehle se tay: sirf Checking Dashboard se, saare pending. Phase 2 Wallet pocket.

### J · Lender
- **Aaj:** "dena hai" = loan liya (mool) + byaaj (lender ledger, Dues book). Kharcha = byaaj due (card par alag line). Mool ki wapsi kharcha nahi. Loan drawdown, repayment, rate change Checking mein jaate hain. Challan nahi.
- **Farak:** F4. Challan / auto-challan nahi.
- **Haan chahiye:** D4.

### K · Labour contractor
- **Aaj:** "dena hai" Labour Register entry (haazri / kaam) se, aur Deal ki Fixed kist se. Entry Checking mein jaati hai, phir "Register se bill" banta hai aur woh bill bhi Checking mein jaata hai. ST7301: 83 register bill, 37 subcontract bill, 14 kist bill.
- **Farak:** F1, payment kharcha nahi (₹6,55,777). Entry Challan list mein nahi (26 Nov ko owner ne "sirf register mein" kaha tha).
- **Khatra:** Labour Deals frozen hai. Sudhaar sirf ginti (kharcha) mein hoga, deal ke andar nahi.

### L · Labour register
- **Aaj:** roz ki entry kharcha nahi, stock nahi; bill hone tak badal sakti hai; Checking mein jaati hai (ST7301: 656 entries).
- **Farak:** nahi.

### M · Staff salary
- **Aaj:** salary slip Checking mein jaati hai. Kharcha = salary jo bani (₹54,66,819, Other cost ke andar). Payout kharcha nahi (₹8,26,291 diya). Staff ka baaki ledger aur Dues book mein. Challan nahi.
- **Farak:** F3.
- **Khatra:** Salary module frozen. Badlaav sirf card ki ginti mein hoga, salary ke andar nahi.
- **Haan chahiye:** D3.

### N · Staff advance
- **Aaj:** advance kharcha hai jab tak salary mein adjust na ho (Non-supplier payments ke andar). Wapsi minus mein. Advance Checking mein jaata hai.
- **Farak:** D3 ke saath tay hoga.

### O · Bank
- **Aaj:** BG charges aur FD ka nuksaan kharcha hain (Other cost). FD/BG bank party se jude nahi. Bank party ki payment liability_settlement, yaani kharcha nahi (F1). Preview mein bank party ki koi entry nahi.
- **Farak:** F1.

### P · Govt
- **Aaj:** govt receipt income hai; TDS / GST / dusri katautiyan kharcha. Govt party ko payment bhi F1 ke raaste kharcha nahi ginti. Preview mein 0 entry.
- **Farak:** F1.

### Q · Rented, R · Transporter, consultant, naye types
- **Aaj (code se):** naya type "bill wala" banta hai. Challan = Labour Register entry (party par service category ho tab). Bill "Register se bill". Payment liability_settlement, yaani kharcha nahi (F1). Insights mein "Concurrent Supplier" mein dikhte hain. Apna module nahi.
- **Farak:** F1, F5, F8.

### S · P2 counterparty
- **Aaj:** P2 ka counterparty sirf supplier ho sakta hai. Commission office site ka kharcha. P2 ki lena-baaki supplier ke ledger / dues mein nahi; P2 apne hisaab mein.
- **Farak:** nahi. P2 apne niyam par hi rahega.

### T · Opening balance
- **Aaj:** party ka opening baaki / advance Dues book aur ledger mein. Supplier ka opening advance card par "Advance to Supplier" mein judta hai. Opening entries Checking mein jaati hain.
- **Farak:** D2 ke saath.

### U · Party ledger
- **Aaj:** staff → staff ledger, lender → lender ledger, baaki sab → bill + payment ledger. Isme challan ya register entry nahi.
- **Farak:** supplier ke liye F6. Baaki ke liye niyam ke mutabiq (bill raised − payment).

### V · Dues aur advance list
- **Aaj:** wahi ledger engine. Type-wise jod, dues aur advance alag (kabhi aapas mein ghata-badha nahi). ST7301: contractor dues ₹3,64,769 + advance ₹6,55,777 (alag-alag parties).
- **Farak:** F6.

### W · Checking Dashboard
- **Aaj:** challan, bill, payment (wallet wali bhi), Daily Kharch, govt receipt, staff advance, salary slip, salary payment, loan, FD/BG, P2, other income, site transfer, stock, wallet top-up / transfer, PC, Labour Register, opening balance, Drive file.
- **Farak:** wallet category kharch nahi (F7). Supplier challan ka bill banne par challan queue se hat jaata hai; bill check hota hai. Module ka "dena hai" aur uska bill, dono Checking mein jaate hain sirf Labour Register / Deal ke liye. Salary slip aur loan ka challan nahi banta.

### X · Company aur site card
- **Aaj:** Bill Value (supplier challan / bill), Advance to Supplier, Non-supplier payments, Other cost (Daily Kharch, wallet category, salary jo bani, P2, BG, govt), PC, Site transfer, Total Expense, Supplier payment (jaankari). ST7301 Total Expense ₹1,25,64,296.
- **Farak:** baaki (supplier / lender / salary / baaki individuals) ki line nahi. Cumulative nahi. F1 ki wajah se Non-supplier payments bahut kam.

### Y · Insights reports
- **Aaj:** Concurrent Supplier = supplier + labour contractor + subcontractor (+ bank, govt, naye type). Concurrent Party (Except Suppliers) = staff + lender. ST7301: supplier report mein 80 supplier, 81 contractor, 9 subcontractor.
- **Farak:** F8, D7. Cumulative kharcha ka tab nahi.

### Z · Excel, CA book
- **Aaj:** Company card ka Excel, Universal Book, Site Trace aur Insights card wale engine (`compute_partb_site_table`) se hi chalte hain, to wahi number aate hain. CA book bank / cash book hai, kharcha ka niyam usme nahi lagta. Site Performance report aur Profit Settings API purane P&L engine par hain (F10). Screen par inka link nahi mila.
- **Farak:** F10.

---

## Phase 2 ka kram (har module ki alag haan ke baad, Preview mein)

1. **Supplier** (C, D, E, F, Y): D2, D6, D7 ke hisaab se. Bina-bill challan baaki mein; advance ka faisla; Concurrent reports ki grouping.
2. **Beech ke individuals ki payment = kharcha** (F1, D1): sirf ginti, chhota aur saaf badlaav. Contractor, bank, govt aur naye types. Purani payments par bhi lagega (test data). Saath mein asli API se payment bana kar test, taaki yeh dobara na chhoote.
3. **Lender** (J): D4.
4. **Labour contractor** (K, L): F1 ke baad kuch nahi tootta. D5 (register ka naam / Challan list).
5. **Staff salary aur advance** (M, N): D3.
6. **Bank aur Govt** (O, P): F1 se theek ho jaayega. FD/BG ko bank party se jodna alag faisla hai.
7. **Rented, transporter, consultant, naye types** (Q, R): F1 + D5.
8. **Wallet** (H, I): category kharch Checking Dashboard mein (pehle se tay).
9. **Phase 3:** cards par baaki ki lines, Cumulative kharcha (D3/D4 ke baad), purana P&L engine (F10) card wale niyam par.
