# SitePe ERP — Source-to-Close Completion aur Report Reconciliation

Construction ERP jahan har business entry apne original source se final settlement, correction aur closure tak connected rahe.
Pehle source ka business logic sahi ho; phir reports usi source ko sahi meaning, date, site aur company scope mein dikhayen.

## Who it's for

- Owners aur finance heads: reliable cash position, liabilities, site costs aur profit.
- Accounts teams aur checkers: clear settlements, corrections, deductions aur pending work.
- Site engineers, stores aur equipment teams: material, usage, transfers aur site responsibility.
- Auditors: kisi figure se original transaction, linked effects aur change history tak pahunch.

## Core features and experience

### 1. Current position: kya available hai, kya abhi baaki hai

Available journeys ko unnecessarily dobara banana scope nahi hai. Neeche ka distinction existing documented position par based hai; kisi family ka core journey available hona uske har exception ki completion nahi hai.

| Area | Abhi available | Remaining scope |
|---|---|---|
| Materials aur supplier settlement | Advance, receipt/challan, bill, allocation, payment, transfer, consumption aur return ke connected core journeys | Purani entries ke mismatched links, cross-site adjustments, long-pending transfers/disputes aur affected corrections |
| Payroll aur staff advances | Salary accrual, stored site allocation, advance recovery, payout, ledger aur mixed-site access | Recovery reversal, older entry paths, correction ke baad dependent balances aur existing deduction liabilities ki consistency |
| Loans | Principal, dated interest, repayment aur correction ke connected paths | Legacy balances, drawdown corrections, cash-linked movements aur remaining old calculation paths |
| Receipts, retention aur fuel | Native receipt/retention settlement aur vehicle-fuel source journeys | Remaining reversal/correction cases, old entries aur equipment activity ke complete effects |
| Deposits, FD aur guarantees | Core funding/closure aur lien protection | Record-only versus actual funded deposit, principal loss/penalty, partial release/lien changes aur reversals |
| Equipment/vehicle activity | Existing vehicle/site records aur source-linked fuel activity | Existing equipment usage, assignment changes aur related charges ka complete site/period/settlement connection |
| Legacy P2 | Existing recorded gross, commission, net receipt aur Office cost ka reconciliation | Underlying genuine transaction ka validation, unresolved references aur source-supported correction/closure rules |
| Effects & History | Linked records, change history aur selected missing-posting warnings | Remaining source families ke documented expectations; missing, duplicate aur inconsistent effects ko clearly distinguish karna |
| Reports | Selected bank, ledger, salary, cost aur budget fixes | Poore existing report catalogue ki definitions, filters, openings, totals aur exports ka reconciliation |
| Capacity | 2,000 simultaneously active users ka objective | Measured capacity proof abhi pending; current capability ka certified claim nahi |

### 2. Custom rules ki authority

- User ke documented custom business rules aur worked examples primary reference rahenge.
- Jahan custom rule nahi diya gaya, clear accounting aur construction-business logic apply hoga: cash, cost, asset, liability aur income ke meanings alag rahenge.
- Existing incorrect behaviour ko sirf purana hone ki wajah se preserve nahi kiya jayega. Correction ka business reason clear hoga.
- Conflicting custom instructions ya genuine transaction evidence ke bina irreversible financial effect guess nahi hoga. Entry ko unresolved dikhaya jayega, complete nahi.
- Company Insights aur Current Status ke custom formulas ko generic dashboard formulas se replace nahi kiya jayega. Unke source inputs ki correction aur formula redesign alag changes hain.

### 3. Source-to-close ka exact meaning

Har included family mein original entry, checking, partial fulfilment, settlement, correction aur closure ek connected journey honge.

- Ek real money movement bank/cash mein ek hi baar count hoga.
- Purchase cost aur uska payment dobara expense nahi banenge.
- Advance, deposit aur loan principal ko ordinary income/expense nahi maana jayega.
- Quantity receipt, site movement, consumption aur return ka physical aur value balance explainable hoga.
- Gross entitlement, deductions, retained amount, net payable/receivable aur actual cash alag visible honge.
- Cross-month entry mein opening + movement = closing hoga; backdated correction ka effect relevant period se connected rahega.
- Multi-site allocations total source amount ko preserve karengi. Current assignment change purane recorded allocation ko silently redistribute nahi karega.
- Repeated Save ya interrupted action se duplicate business effect nahi banega. Incomplete action ko completed status nahi milega.
- Closed entry ka matlab sirf form save hona nahi: applicable delivery, settlement, outstanding aur corrections accounted for honge.

### 4. Har source ke applicable downstream effects

Har family ke liye ye clear rahega ki kin jagahon par effect hona chahiye aur kin par nahi:

1. Original entry aur revision.
2. Linked documents aur fulfilment status.
3. Checking aur history.
4. Party ledger aur outstanding.
5. Bill allocation aur settlement.
6. Advances aur overpayments.
7. Bank balances.
8. Cash/petty cash.
9. Stock quantity aur location.
10. Stock value aur transit.
11. Site attribution.
12. Project/work-package cost, jahan existing workflow support karta hai.
13. Deductions aur applicable liabilities.
14. Retention aur deposits.
15. Budget actuals.
16. Income, recognised cost aur profit.
17. Period openings aur closing balances.
18. Dashboard summaries.
19. Detailed reports aur exports.
20. Supporting references aur authorised visibility.

Har source ko sabhi 20 jagah financial posting dena zaroori nahi. “No effect” bhi valid outcome hai jab business reason clear ho. Same transaction ka multiple screens par dikhna multiple financial bookings nahi hai.

### 5. Legacy P2: source ke bina invented posting nahi

- Existing custom distinction preserve rahega: gross amount, withheld commission, net receivable aur actual collection alag figures hain.
- Documented example: gross ₹20,000 − commission ₹15,000 = net receivable ₹5,000. ₹5,000 collection ko ₹20,000 bank receipt plus invented ₹15,000 cash payment nahi banaya jayega.
- Commission ki existing Office attribution preserve rahegi, jab tak documented custom rule usse change na kare.
- Receipt, cancellation aur correction original commercial transaction se connected honge. Cancellation collected cash ko silently erase nahi karegi.
- Legacy entry ka genuine underlying transaction clear na ho toh “source unresolved” status milega. Missing evidence ko fictional invoice, receipt ya backdated cash entry se fill nahi kiya jayega.
- Source validation ke naam par paper/fictitious invoice workflow expand nahi hoga. Existing name ya total alone commercial correctness ka proof nahi hai.

### 6. Corrections aur disposable trial records

- User ki permission ke mutabik identified disposable trial records delete ya replace kiye ja sakte hain; unhe unnecessarily preserve karke wrong business result maintain nahi hoga.
- Cleanup connected journey ko cover karega. Sirf original row hata kar orphan payment, stock, ledger effect ya false closing balance nahi chhodega.
- Company settings, permissions aur documented custom rules cleanup ka hissa nahi hain. Blanket company-wide wipe assumed nahi hai.
- Actual operational records ke corrections traceable rahenge. Checked entry badalne par rechecking mandatory hogi.
- Downstream settlement ya use ke baad unsafe direct edit ke badle linked correction/reversal hoga; amounts sirf report mein hide karke reconciliation nahi ki jayegi.

### 7. Source-first reporting aur warnings

- Source ki galti ko report mein compensating number daal kar cover nahi kiya jayega.
- Source complete hone ke baad bhi report ke date basis, filters, grouping aur opening/closing rules separately correct hone chahiye. Source correctness automatically har report ko correct nahi banati.
- Cash paid, accrued cost aur stock consumed ke differences explainable honge; unhe zabardasti equal nahi kiya jayega.
- Budget salary ka existing cash basis aur salary cost ka accrued basis preserve rahega. Overlapping planning categories ko consolidated company expense nahi kaha jayega.
- Screen aur export same authorised scope aur definitions follow karenge.
- Missing-posting warning existing source facts se niklegi; operator se duplicate entry ya extra reconciliation form nahi maangegi.
- Unpaid due ko missing payment nahi kaha jayega. Missing automatic posting, inconsistent amount aur restricted visibility alag states honge.
- Company/site permissions totals, details, history aur exports sab par apply hongi; hidden records ka amount bhi leak nahi hoga.

## User flow

1. User authorised company/site mein apna existing business task kholta hai.
2. Entry relevant original transaction ya preceding document se linked hoti hai.
3. Save par status aur actual applicable effects visible hote hain; duplicate posting nahi hoti.
4. Receipt, usage, release, recovery ya payment se journey aage badhti hai; partial balance clearly rehta hai.
5. Effects & History mein source, linked movements, corrections aur missing/inconsistent posting ki warning milti hai.
6. Authorised correction se dependent figures update hote hain; checking status aur history meaningful rehte hain.
7. Journey close hone par outstanding aur applicable balances explainable hote hain.
8. User report ke figure se usi source aur movement tak pahunch sakta hai; report independent financial entry nahi banati.

## UI/UX feel

- Existing SitePe screens aur familiar workflows preserve honge; cosmetic redesign primary scope nahi hai.
- Mobile par daily entry simple aur readable; desktop par accounts comparison clear aur dense.
- Amount, quantity, date basis, source reference aur pending balance consistently labelled honge.
- Warnings visible aur specific hongi, lekin unnecessary blocking alerts ya new data-entry burden nahi badhega.
- “Complete”, “partially settled”, “source unresolved” aur “access restricted” ka meaning clearly alag hoga.
- Missing information ko fake zero, green success ya confident completion label mein hide nahi kiya jayega.

## Implementation phases

### Phase 1 — MVP: remaining existing source journeys complete karna

**Approval ke baad abhi sirf ye phase build hoga.**

- Existing deposits/FD/guarantee exceptions aur equipment/vehicle-related source journeys ke remaining connections.
- Payroll recovery, loans, retained settlements, cash movements aur materials ki identified legacy/correction gaps.
- Legacy P2 underlying source validation, supported correction/closure behaviour aur unresolved-source distinction; fictional commercial records nahi.
- In families ke applicable bank, cash, party, stock, liability, site cost aur period balances ka connected result.
- Existing Effects & History mein relevant missing/inconsistent posting coverage.
- Included journeys ko faithfully dikhane ke liye zaroori existing ledger/report corrections; full report catalogue overhaul is phase mein nahi.
- Identified disposable trial journeys ki coherent cleanup, jahan correct state ke liye zaroori ho.

**Phase 1 ka outcome:** included source families ordinary aur defined correction/partial/closure states mein financially connected hon. Unresolved external evidence ko explicitly pending rakha jaye. Isse poore ERP ya 2,000-user capacity ki completion claim nahi hogi.

### Phase 2 — broader report reconciliation

- Existing reports ka family-wise reconciliation: party/bill dues, bank/cash, stock, project/site cost, budget, payroll, loans, receipts, deposits aur company performance.
- Har report ka purpose, date basis, inclusion rules, scope aur opening/movement/closing treatment explicit ho.
- Source → ledger → summary → detail → export ke figures reconcile hon; legitimate cash-versus-cost differences clearly explained hon.
- Existing custom dashboards ke formulas preserve karte hue input consistency aur authorised drill-downs complete hon.
- Sirf source-supported figures publish hon; report catalogue expansion ya arbitrary new metrics default scope nahi hain.

### Phase 3 — measured capacity aur operating reliability

- Pehla capacity milestone **2,000 simultaneously active users** hai, sirf registered users ya idle sessions nahi.
- Normal business activity ke saath responsive entry, dependable saving, company isolation aur consistent balances maintain hon.
- Heavy reporting ordinary entry work ko unusable na banaye; overload mein clear pending/failure state ho, silent loss ya duplicates nahi.
- Capacity statement measured evidence tak limited rahega. Earlier 200,000+ ambition longer-term aspiration rahegi, is proposal ki achieved capability ya unconditional promise nahi.

Private storage/off-server backups abhi inactive backlog hain. Unka activation aur Site Lifecycle/CEO dashboard is build scope mein include nahi hai; unhe active/complete nahi dikhaya jayega.

## Assumptions

- Latest user priority **sources first, broader reports afterwards** hai. Sirf Phase 1 abhi build karne ka proposal hai; Phase 2 aur Phase 3 separate scope hain.
- Documented custom rules primary authority hain. Undocumented choices mein conservative, explainable business logic use hoga; new tax rates, legal entitlement ya unsupported cash movements invent nahi honge.
- “World best” ka practical meaning financial correctness, complete connected journeys, clear status, trustworthy corrections aur usable experience hai—blanket perfection certificate nahi.
- Trial entries delete/replace karne ki permission identified disposable records aur unke linked effects tak limited hai. Actual customer/company records, settings aur permissions ka destructive reset assumed nahi hai.
- Existing currency, units, numbering, rounding, Office attribution aur established salary allocation rules preserve honge unless a documented business contradiction requires correction.
- Existing supported equipment/deposit workflows complete honge; new depreciation system, rental marketplace ya unrelated business modules add nahi honge.
- Genuine supporting source unavailable ho toh unresolved status acceptable hai; fabricated financial completion acceptable nahi.
- New login system, new financial-service integration, cosmetic rebrand, storage activation aur automatic backup activation Phase 1 ka part nahi hain.
- 2,000-user capacity abhi unverified hai. Significant new spending ya destructive operational change is approval ki automatic permission nahi hai.