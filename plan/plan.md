# Har Individual ka Hisaab: Business-Logic Audit, phir Challan-first Sudhaar (A–Z, module by module)

SitePe mein har party type ka hisaab owner ke tay niyam se chal raha hai ya nahi, yeh module-by-module jaancha jaayega. Party types hain: supplier, lender, labour contractor, staff, bank, govt, rented, transporter, consultant aur baaki.
Pehle sirf audit hoga aur ek guide likhi jaayegi. App mein koi bhi badlaav har module ke liye owner ki alag haan ke baad, ek-ek karke hoga.

## Kiske liye
- **Owner:** kharcha, baaki (due) aur advance ek hi sahi niyam se, har card, report aur ledger mein ek jaise number.
- **Checkers:** har "dena hai" wali entry aur uska challan, dono Checking mein. Koi bhi rakam bina check ke na nikle.
- **Accountant / CA:** party-wise ledger, dues aur advance list jo challan aur payment se seedhe milte hon.

## Core features aur experience

### 1. Owner ke tay niyam (audit inhi se naapega)
1. **Supplier**
   - Supplier ka challan hi **kharcha** hai, chahe bill mein convert hua ho ya nahi.
   - Rakam: convert hone tak challan ki, aur convert ke baad bill ki.
   - Supplier ka bill **sirf challan convert karke** banta hai, koi doosra raasta nahi.
   - Supplier ko **payment** sirf chukaana hai. Yeh baaki kam karti hai aur dikhane ke liye hai. Kharcha nahi ginti.
   - Supplier ka baaki / advance = bills (convert tak challan) − payments.
2. **Baaki saare individuals**
   - Ismein lender, labour contractor, staff, bank, govt, rented, transporter, consultant aur naye banaye types aate hain.
   - Inki **payment hi kharcha** hai.
   - Challan / bill sirf dikhane ke liye, aur ledger, dues aur advance list ke liye hai.
   - Inka baaki / advance = kul bill raised − kul payment.
3. **Har individual ka challan ban sake**
   - Challan banate waqt pehle party type chunna, phir us type ki party (lender ki bhi).
   - Challan ka woh type, jo bill mein convert hota hai, har type ke liye ho.
4. **Apne module wale individuals**
   - Jin types ka apna module hai (staff salary, labour contractor, lender, bank: audit pakka karega), unke module mein jo bhi "itna dena hai" bane, uska **apne-aap challan** challan list mein aaye.
   - Module wali entry aur uska challan, **dono Checking mein** jaayein (jaan-boojh kar doosri jaanch).
   - Misaal: labour contractor ka hisaab likha ki "1 crore Rahman ko dena hai". Woh entry Checking mein jaaye, uska challan apne-aap challan list mein bane, aur woh challan bhi Checking mein jaaye.
5. **Bina apne module wale individuals** ka bill sirf challan se banega. Audit inhe "apna module nahi" likh kar alag rakhega.
6. **Payment sirf do jagah se hogi**
   - **Payment module:** bank wali payments.
   - **Wallet module:** cash wali payments.
   - Dono payment hain. Dono payment list mein dikhein, Checking Dashboard mein jaayein, aur ledger mein ginein.
7. **Wallet ka category kharch** (bina party) Checking Dashboard mein aaye. Check sirf wahin se hoga, aur saare pending dikhenge (pehle se tay).
8. **Company card, site card aur reports mein yeh number dikhein:**
   - supplier ka baaki / advance
   - lender ka baaki
   - salary ka baaki
   - advance
   - baaki individuals ka baaki (= kul bill raised − kul payment)
9. **Cumulative real kharcha (sirf dikhane ke liye)**
   - Cumulative = aaj ka kharcha + Supplier ko chhod kar har individual ka due.
   - Aaj ka kharcha wahi rahega: Supplier ka bill (convert tak challan), aur baaki sab ko diya paisa, chahe payment ho ya advance.
   - Due = bill raised − payment, sirf jahan bill zyada ho. Rakam har party ki alag nikalegi, phir type-wise jodi jaayegi.
   - **Supplier ka due nahi joda jaayega.** Woh Supplier ke bill mein pehle se shaamil hai. Misaal: bill 20 lakh, payment 15 lakh, to cumulative mein 20 lakh hi.
   - **Advance ka koi lena-dena nahi.** Na ghatega, na judega. Ek party ka advance doosri party ka due kam nahi karega.
   - Card par click karne par breakdown dikhega: kharcha, aur har individual type ka kul due ek-ek line mein. Har party alag nahi dikhegi.
   - Site card par us site ka, aur company card par poori company ka.
   - Yeh sirf dikhane wala number hai. Kisi kharcha, profit, ledger, dues list ya export total mein joda ya ghataya nahi jaayega.
   - Kahan dikhega:
     - Insights mein naya tab, ek saaf card ke saath
     - company aur site ke cards
     - company reports mein ek alag line

### 2. Business-logic audit (testing wala audit nahi)
Har module aur har party type ke liye guide mein ek chhota panna likha jaayega:
- **Niyam:** upar wala niyam us module par kya kehta hai.
- **Aaj kya hota hai:** test data par naapa hua, aur code se dekha hua.
- **Farak:** kahan niyam se alag hai, ya kya bana hi nahi.
- **Sudhaar ka prastaav:** kya banega ya badlega, kaunsi screen aur kaunse number.
- **Khatra:** kaunse purane number badlenge, kya frozen module chhoota hai, kya do jagah ginti ho sakti hai.
- **Haan chahiye:** kis cheez par owner ki alag haan zaroori hai.

### 3. A–Z soochi (har akshar ek pocket)
| | Pocket | Kya jaancha jaayega |
|---|---|---|
| A | Party types | Saare types; kiska apna module hai; challan mein type-pehle chunaav |
| B | Challan | Har type ka challan; bill wala challan type |
| C | Challan → Bill | Supplier bill sirf convert se; challan/bill rakam ka farak |
| D | Supplier kharcha | Site/company kharcha mein challan (convert ke baad bill) |
| E | Supplier payment | Payment kharcha nahi, sirf chukaana |
| F | Supplier baaki / advance | Ledger, dues/advance list, cards |
| G | Payment module (bank) | Har type ki payment: list, Checking, ledger |
| H | Wallet module (cash) | Party ko cash payment: payment list, Checking, ledger |
| I | Wallet category kharch | Checking Dashboard tak pahunch |
| J | Lender | Moolkoot/byaaj "dena hai" kahan banta hai; challan; payment = kharcha |
| K | Labour contractor | Deal / kist ka "dena hai"; auto-challan; payment = kharcha |
| L | Labour register | Roz ki labour entry ka hisaab |
| M | Staff salary | Salary slip = "dena hai"; auto-challan; payment = kharcha |
| N | Staff advance | Advance aur uski wapsi |
| O | Bank | FD/BG charges, byaaj: "dena hai" aur payment |
| P | Govt | Govt ka "dena hai" aur payment |
| Q | Rented (kiraya) | Challan se bill; payment = kharcha |
| R | Transporter, consultant, naye types | Bina module: sirf challan se bill |
| S | P2 counterparty | P2 deal ka party hisaab niyam mein kahan baithta hai |
| T | Opening balance | Har type ka shuru ka baaki / advance |
| U | Party ledger | Har type ka ledger niyam se |
| V | Dues aur advance list | Total party dues, type-wise |
| W | Checking Dashboard | Module entry + auto-challan dono; dono payment raaste |
| X | Company aur site card | Naye baaki / advance number; Cumulative kharcha ki line |
| Y | Insights reports | Concurrent Supplier / Concurrent Party mein kaun aaye; naye baaki lines; naya Cumulative kharcha tab |
| Z | Excel, CA book | Upar ke sab number exports aur CA book mein same |

## User flow
1. Owner plan ko haan karta hai.
2. Audit A se Z tak chalta hai. App mein kuch nahi badalta.
3. Har kuch pockets ke baad owner ko 2–4 line ka Hinglish saar milta hai: kya sahi mila, kya farak mila.
4. Audit poora hone par guide taiyaar hoti hai. Usmein har module ka panna aur sudhaar ke phases hote hain, saath mein har phase mein kya banega.
5. Owner guide dekh kar ek-ek module ke sudhaar ko haan karta hai. Pehla module Supplier hoga.
6. Har sudhaar Preview mein banta hai, jaancha jaata hai, aur owner ke publish karne par hi Live par jaata hai.

## UI/UX feel
- Audit ke dauraan app ki koi screen, shabd, button ya number nahi badlega.
- Guide saral Hinglish mein hogi. Har module ka ek chhota panna hoga: Niyam / Aaj / Farak / Sudhaar / Khatra / Haan chahiye.
- Baad ke sudhaar maujooda screens mein hi judenge. Naya sirf wahi aayega jo niyam ke liye zaroori ho, jaise auto-challan ka nishaan aur cards ke naye baaki / advance number.

## Implementation phases

### Phase 1 — MVP (abhi): Business-logic audit + guide
- A se Z tak har pocket ka audit. Test data aur code dono se naapa jaayega, sirf padhna.
- Har pocket ka panna guide mein usi waqt likha jaayega.
- Ant mein guide ke saath Phase 2 ka kram aur har module ka "kya banega" owner ko diya jaayega.
- App, data, Live, kuch nahi badlega.

### Phase 2 — Module-by-module sudhaar (har module ki alag haan ke baad)
- Kram:
  1. Supplier (C, D, E, F aur Y ka supplier hissa)
  2. Lender (J)
  3. Labour contractor (K, L)
  4. Staff salary aur advance (M, N)
  5. Bank aur Govt (O, P)
  6. Rented, transporter, consultant aur naye types (Q, R)
  7. Wallet (H, I)
- Har module ek alag pocket hai. Pehle owner ko bataya jaayega ki kya banega, phir Preview mein banega aur jaancha jaayega. Doosra module tabhi shuru hoga jab pehla pakka ho.

### Phase 3 — Sab ek saath jode
- Ek universal tareeka: kisi bhi module ka "dena hai" apne-aap challan banaye (W).
- Company aur site card, aur Insights reports mein saare naye baaki / advance number (X, Y).
- **Cumulative real kharcha:**
  - Insights mein naya tab, breakdown ke saath.
  - Company aur site card par ek line.
  - Company reports mein ek alag line.
  - Sirf dikhane ke liye, kisi total mein nahi judega (X, Y).
- Ledger, dues/advance list, Excel aur CA book ka aapas mein milaan (T, U, V, Z).

## Assumptions (jo faisle bina pooche liye gaye)
- "Audit" ka matlab owner wala business-logic audit hai: tay niyam ke hisaab se app chal raha hai ya nahi. Yeh testing wala audit nahi hai.
- Audit Preview ke test data aur code par hoga. Koi entry banegi, badlegi ya delete nahi hogi.
- Bank aur Govt "baaki individuals" ke niyam par chalenge: payment kharcha, bill / challan dikhane aur baaki ke liye (owner ka jawab).
- Supplier ka kharcha aur baaki: convert tak challan ki rakam, convert ke baad bill ki rakam (owner ka jawab).
- Cumulative kharcha mein due har party ka alag nikal kar type-wise joda jaayega. Ek party ka advance doosri party ka due kam nahi karega (owner: "advance ko bhool jao").
- Cumulative kharcha Phase 3 mein banega. Uske liye zaroori aaj ke kharcha aur due ke number Phase 1 ke audit (X, Y) mein pehle hi naap liye jaayenge.
- Frozen modules (Labour Deals, Loans, Roznamcha, Salary, Bills / Payments entry aadi) audit mein sirf padhe jaayenge. Phase 2 mein unke andar ka koi bhi badlaav us module ki alag haan ke baad hi hoga.
- Jab Phase 2 mein koi niyam badlega, to woh poore purane test data par bhi lagega, kyunki asli entries 1 Jan 2027 se shuru hongi.
- Pehle tay hua "Wallet kharch Checking mein" (sirf Checking se check, saare pending) Phase 2 ke Wallet pocket mein banega, audit ke baad.
- "Concurrent Supplier / Concurrent Party" reports ka grouping badlaav audit (Y) ke baad Supplier pocket mein tay hoga.
- Tez cache (Upstash Oregon database) aur CEO login ke chhote-bade akshar wala sudhaar is plan ka hissa nahi hain. Woh alag rehte hain.
- Pichhla Lean audit plan /app/plan/lean_audit_plan_2026-12.md mein surakshit hai.
- Saara kaam Preview mein hoga. Live par sirf owner ke publish karne par jaayega.
