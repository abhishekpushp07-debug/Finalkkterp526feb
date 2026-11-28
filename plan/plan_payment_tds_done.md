# SitePe — Payment me TDS: "Payment", "Payment + TDS", "Only TDS"

SitePe ke Payment module me TDS ki jagah banegi. Har nayi payment shuru me teen me se ek kind chunti hai, aur sirf usi ka form khulta hai.
TDS ka har rupaya us individual ki payment ginta hai. Isliye woh ledger, Dues & Advance Book, Total Party Dues card aur Current Status me apne aap judta hai.

(Pichhla 14 pockets wala plan poora ho chuka hai. Woh jyon-ka-tyon `/app/plan/plan_14_pockets_done.md` me rakha hai.)
(Ye plan bhi poora ho chuka hai — pockets 15-19 pass, 2026-11-28. Agla plan `/app/plan/plan.md` me hai.)

## Who it's for

- **Accounts team:** teen kaam, teeno Payments se: party ko payment, TDS kaat kar payment, aur baad me sirf TDS jama.
- **Checker:** har entry ek hi baar check karta hai. TDS ka hissa usi entry me dikhta hai.
- **Owner / CA:** ledger, Bank Book, Audit (CA), CA Master Book, CA Excel aur Tally me TDS ek hi rakam se dikhta hai.

## Core features and experience

### 1. Hamesha lagu niyam (golden rules)

1. Naya banate hue purana kuch nahi toot'ta. "Payment" kind bilkul aaj jaisi rehti hai. Koi purani entry, number ya formula nahi badalta.
2. Kaam chhote pockets me hota hai. Ek pocket pass ho, tabhi agla shuru hota hai. Har pocket apne hisse tak seemit rehta hai, taaki ek ko chhoone se doosra na hile.
3. Kaam Preview me hota hai. Live par tabhi jata hai jab owner deploy kare.
4. Test entries sirf test companies me banti hain, "TEST" naam ke saath. Koi data delete nahi hota.
5. Ek number har jagah ek hi dikhta hai. Kisi screen ke khulne ka samay nahi badhta.
6. Har pocket ke ant me seedha note likha jata hai. Jo saabit nahi hua, use "ho gaya" nahi likha jata.

### 2. Aaj ki haalat (app padh kar likhi gayi)

- Payment form me TDS ka koi box nahi hai. Usme sirf ek "Payment Amount" hai.
- TDS aaj sirf bill par likha jata hai:
  - Bill form ke **"Tax withheld (TDS)"** box me TDS likhte hain. Party ko bill − TDS dena banta hai.
  - Phir bill page ke **"Deposit TDS"** se TDS bank se Govt ko jama hota hai.
- Bill wala TDS yeh sab ghatate hain: ledger, Dues & Advance Book, Outstanding Payables, Supplier report aur Tax report.
- **Sirf Company Insights ka "Total Party Dues" card bill wala TDS nahi ghatata.**
  - Yeh card "bills − payments" ginta hai, aur bill ka TDS payment nahi hai.
  - Example: 10,000 ka bill, 200 TDS. Card 10,000 DUE dikhata hai, baaki sab jagah 9,800.
  - Party ko 9,800 dene ke baad bhi card 200 DUE dikhata rehta hai.
- Naye tareeke me TDS khud ek payment hai, isliye card use apne aap ginega. Card ka formula nahi badalta.

### 3. Teen tarah ki payment (shuru me hi chunna)

New Payment kholte hi teen bade button aate hain: **Payment**, **Payment + TDS**, **Only TDS**. Jo chuna, sirf uska form khulta hai. Save se pehle kind badal sakte hain.

| Kind | Bank se paisa kahan gaya | Party ke khate me kitna gaya |
|---|---|---|
| **Payment** | party ko | jitna party ko gaya |
| **Payment + TDS** | party ko, aur Govt ko TDS: usi din, usi bank se | dono ka jod (Kul) |
| **Only TDS** | sirf Govt ko TDS | TDS ki rakam |

Teeno kind Payments list me hi aate hain. Har jagah yeh payment ki tarah hi chalte hain, supplier ke liye bhi aur baaki individuals ke liye bhi.

### 4. Form

Form ka upar ka hissa teeno kind me aaj jaisa hai: Payment Type, tareekh, site, individual type, individual, Quick Note, company ka bank account aur photos.

- **Payment:** aaj ka form, bina kisi badlav ke.
- **Payment + TDS:** amount ke hisse me teen khaane:
  - **Paid to party** (jaise 99,000)
  - **TDS to Govt** (jaise 1,000)
  - **Total credited to party** (1,00,000, apne aap jud jata hai)

  Party ka NEFT reference aur party ka bank account aaj jaise rehte hain. TDS ke liye **"TDS challan no."** zaroori hai. Neeche chhoti line dikhti hai: "TDS = 1.0% of total".
- **Only TDS:** sirf "TDS to Govt" aur "TDS challan no.". Party ka bank account nahi maanga jata, kyunki paisa Govt ko gaya.
- **Save tab hi hoga jab:**
  - rakam 0 se zyada ho;
  - Payment + TDS me dono hisse 0 se zyada hon;
  - TDS par challan no. likha ho;
  - bank chuna ho.

  Kami ho to saaf sandesh aata hai aur kuch save nahi hota.
- **Bill wale TDS ki yaad:** jis party ke bill par pehle se TDS kata hai aur Govt me jama karna baaki hai, uske form me ek amber line aati hai:
  > "Is party ke bill par ₹200 TDS pehle se kata hai, Govt me jama karna baaki. Woh bill page ke 'Deposit TDS' se jama hota hai; yahan TDS kaatne se do baar katega."

  Yeh sirf jaankari hai; save nahi rukta.

### 5. Kahan kya dikhta hai

| Jagah | Payment + TDS (99,000 + 1,000) | Only TDS (1,000) |
|---|---|---|
| Payments list | Ek line, chip "Payment + TDS", rakam 1,00,000, neeche "TDS ₹1,000" | Ek line, chip "Only TDS", rakam 1,000 |
| Payment ka page | Dono hisse aur challan no. | Rakam aur challan no. |
| Individual ki ledger | Do line, ek hi entry number: Payment 99,000 · TDS 1,000 (challan) | Ek line: TDS 1,000 (challan) |
| Bank Book | Do debit line: party ko 99,000 · "TDS deposited" 1,000 | Ek debit line: "TDS deposited" 1,000 |
| Dues & Advance Book, Total Party Dues card, Outstanding Payables | "Payment hua" me 1,00,000 | "Payment hua" me 1,000 |
| Current Status / company status | Baaki payments ki tarah | Baaki payments ki tarah |
| Total Expense / profit-loss | Bill wali party (jaise supplier): koi naya kharcha nahi, kyunki kharcha bill se ginta hai. Baaki individuals: TDS ka hissa wahin judta hai jahan unki payment judti hai. | Wahi niyam |
| Checking | Ek entry, ek baar check, dono hisse saamne | Ek entry, ek baar check |
| Audit (CA), CA Master Book "TDS with Govt", CA Excel, Tally | Bank ka paisa In Audit me. TDS "TDS deposited" me challan ke saath. "TDS with Govt" me kata = jama, isliye "jama karna baaki" nahi badalta. Tally voucher balanced. | Wahi niyam |

- **Sudhaar (edit):** correction reason aaj jaisa likhna hota hai. Kind bhi badal sakte hain. Entry wapas Checking me jaati hai.
- **Cancel:** poori entry cancel hoti hai, dono hisse saath. Bank Book ki dono line ulat jaati hain.
- **Bill page se "Pay":** Payment ya Payment + TDS chun sakte hain. Bill Kul rakam se chukta hota hai.

### 6. Bill wala TDS (owner ka faisla: dono jagah rakho)

- Bill form ka "Tax withheld (TDS)" aur bill page ka "Deposit TDS" jyon-ke-tyon rehte hain. Inke number, ledger aur card par inka asar nahi badalta.
- Bill wala TDS aur payment wala TDS do alag raaste hain. Ek TDS sirf ek raaste se jaana chahiye. Payment form ki amber line (section 4) yahi yaad dilati hai.

## User flow (example: Bechin, supplier)

1. **Din 1:** ₹1,00,000 Bechin ko bheja, TDS nahi kata.
   Payments → New → **Payment** → 1,00,000.
   Ledger: Payment 1,00,000.
2. **Din 2:** ₹99,000 Bechin ko, ₹1,000 Govt ko.
   **Payment + TDS** → 99,000 + 1,000 → Kul 1,00,000.
   Ledger: Payment 99,000 · TDS 1,000. Bank Book me do line.
3. **Kuch din baad:** Din 1 ka TDS ₹1,000 Govt ko jama.
   **Only TDS** → 1,000 aur challan no.
   Ledger: TDS 1,000. Bank Book: "TDS deposited" 1,000.
4. Teeno entries Payments list me aati hain. Checker har entry ek-ek baar check karta hai.
5. Dues & Advance Book aur Total Party Dues card, dono me Bechin ka "Payment hua" = 2,01,000.

## UI/UX feel

- Payment form ka aaj ka hara, shaant roop rehta hai.
- Shuru me teen bade card ek line me aate hain (phone par ek ke neeche ek). Har card par icon, naam aur ek line ki paisa kahan jaata hai. Chuna hua card gehra dikhta hai, baaki halke.
- Payment + TDS ke teen khaane ek line me hote hain. "Total credited to party" mota likha hota hai aur apne aap bharta hai.
- TDS ki ek hi pehchaan wali chip har jagah dikhti hai: list, ledger, Bank Book aur Checking me.
- Labels aaj ki tarah English me; madad ki lines Hinglish me.
- Sab kuch phone ki chaudai par poora chalta hai.

## Implementation phases

### Phase 1 — abhi banega (5 chhote pockets, isi kram me)

| Pocket | Kaam | Pass hone ka matlab |
|---|---|---|
| 15 | Saving: teeno kind, save ke niyam, Checking, sudhaar, cancel | "Payment" wali entry aaj jaisi hi save hoti hai. Kul = party + TDS. Har galat entry saaf sandesh ke saath rukti hai aur kuch save nahi hota. |
| 16 | Form: teen button, do naye form, amber line | Aaj ka Payment form nahi badla. Teeno form phone par chalte hain. |
| 17 | Dikhna: Payments list, payment page, ledger, Bank Book, Checking | Ek entry ki rakam har jagah ek. Bank Book me utna hi jo bank se gaya. |
| 18 | CA: Audit (CA), CA Master Book, CA Excel, Tally | TDS har jagah ek rakam. Tally voucher balanced. |
| 19 | Milaan: Dues Book, Total Party Dues card, Outstanding, Current Status, Total Expense, bill wala TDS | Payment-TDS wali party par card = book = ledger. Purani entries ke sab number pehle = baad. |

### Phase 2 — iske baad (owner ke kehne par)

- Loan se judi payment (mool + byaaj split) par byaaj ka TDS.
- TDS register: individual-wise aur quarter-wise, Excel ke saath (26Q / 26AS se milaan ke liye).
- TDS section (194C, 194J, 192, 194A…) aur rate se apne aap rakam.
- TDS ka hissa party wale bank se alag bank se.
- Payments list me kind ka filter.

### Phase 3 — aage

- "TDS banta hai par kata nahi" ki yaad: jaise Bechin ka Din 1, yaani kis party ka kitna TDS abhi baaki hai.
- Har mahine 7 tareekh se pehle TDS jama karne ki yaad.
- Form 16A / 26AS se milaan.

## Assumptions

1. "Payment + TDS" me TDS usi din, usi bank se Govt ko jata hai (owner ka Bechin wala tareeka).
2. "Only TDS" bhi bank se Govt ko gaya paisa hai, aur us individual ki payment ginta hai.
3. Teeno kind har individual type par chalte hain: Supplier, Subcontractor, Labour contractor, Staff, Lender, aur owner ke banaye type.
4. Har report me TDS ka hissa usi entry ke payment wale hisse ki tarah ginta hai. Kisi report ka formula nahi badalta.
5. TDS par challan no. zaroori hai. Ek challan me kai individuals ka TDS ho sakta hai, isliye wahi challan no. dobara likha ja sakta hai.
6. Phase 1 me party ka hissa aur TDS ek hi bank se jaate hain.
7. Loan se judi payment par Phase 2 tak sirf "Payment" kind milta hai. Lender ko bina loan link wali payment par TDS kaat sakte hain.
8. "Only TDS" kisi bill, salary slip ya loan se nahi judta; seedha individual ke khate me jaata hai. "Payment + TDS" bill aur salary slip se jud sakta hai, aur Kul rakam se bill / slip ka baaki ghatta hai.
9. Purani cash payment "Payment" kind hi rehti hai. TDS sirf bank se ja sakta hai.
10. Tareekh ka niyam aaj ki payment jaisa hai; koi nayi rok nahi.
11. Koi naya haq nahi banta. Jo aaj payment bana sakta hai, wahi teeno kind bana sakta hai. Checker aaj jaise check karta hai.
12. Ledger me Payment + TDS do line me dikhta hai (ek hi entry number), taaki party ke statement me TDS alag dikhe.
13. Bill wala TDS ka raasta jyon-ka-tyon rehta hai. Total Party Dues card me bill-TDS wala farq waisa hi rehta hai, aur card owner ki haan ke bina nahi badalta.
14. Amber line sirf jaankari hai; save nahi rokti.
15. Screens ke label English me; madad ki lines Hinglish me.
16. Kaam Preview me hota hai; Live par owner ke deploy karne par jaata hai.

## Pocket notes (2026-11-28, Preview only)

- **Pocket 15 — pass.** Saving: 23/23 tests. Galat entry saaf sandesh ke saath rukti hai, kuch save nahi hota. "Payment" wali entry me koi naya field nahi judta.
- **Pocket 16 — pass.** Teen card, do naye form, amber line. Tester ne har flow chalaya (iteration_301), phone par bhi.
- **Pocket 17 — pass.** List, payment page, ledger (do line, ek entry number), Bank Book (do debit line), Checking chip. 6/6 tests.
- **Pocket 18 — pass.** Audit (CA) me TDS "TDS deposited" challan ke saath; "TDS with Govt" me kata = jama; Tally balanced. 4/4 tests; purana bill-TDS journey 51/51.
- **Pocket 19 — pass.** Bechin: "Payment hua" 2,01,000 — Dues Book, card, ledger, Current Status sab ek. Paanch test companies ke purane number pehle = baad (0 farq), speed wahi.
- Live par abhi kuch nahi gaya; owner ke deploy karne par jaayega.
