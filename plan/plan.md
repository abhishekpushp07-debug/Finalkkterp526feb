# SitePe ERP — Complete Transaction Journeys aur 2 Lakh+ Concurrent-User Target

Construction company ka ERP jahan har entry ka purpose, poora lifecycle aur doosri entries par financial/operational effect clearly defined ho.
Ek hi business transaction ka result stock, parties, bank, projects aur reports mein consistently dikhe; speed aur capacity ke claims actual evidence ke bina na kiye jayen.

## Who it's for

- Company owner aur finance leadership: trustworthy balances, project costs, cash position aur company performance.
- Accounts team aur checkers: linked documents, corrections, settlements aur accountable approval history.
- Site engineers, supervisors aur store teams: actual material receipt, transfer, consumption aur site responsibility.
- Purchase, labour, payroll aur collection teams: apne work ka complete connection company accounts se.
- Auditors: figure ke peeche original documents, effective dates, changes aur responsible person tak traceability.

## Core features and experience

### 1. Feature-intent aur entry-impact register

Existing features ko sirf screen names se define nahi kiya jayega. Har transaction family ke liye ek clear business contract hoga:

- Feature kis real construction-business problem ko solve karta hai.
- Entry ka authoritative source kya hai aur kaunse documents usse linked hain.
- Kaun entry bana, edit, check, reject, cancel ya settle kar sakta hai.
- Draft, submitted, checked, partially completed, completed aur cancelled states ka exact meaning.
- Quantity, amount, liability, cash, cost aur income mein kya change hona chahiye — aur kya **bilkul nahi** badalna chahiye.
- Edit, partial completion, return aur reversal ke baad purane effects kaise adjust honge.
- Kaunse views is entry ko show karenge, kis date/site/company scope mein, aur pending checking kaise dikhegi.

Current documentation, worked examples aur established feature behaviour intent ka starting point honge. Existing useful workflows ko bina reason replace nahi kiya jayega. Conflicting totals ko acceptable behaviour nahi maana jayega.

### 2. Har entry ka complete impact map

Har transaction ke applicable effects in surfaces ke against explicitly defined honge:

1. Original document aur uski latest revision.
2. Linked upstream/downstream documents.
3. Checking status aur change history.
4. Party ledger aur outstanding balance.
5. Supplier/customer/subcontractor dues.
6. Bill-wise allocations aur settlement.
7. Advance aur overpayment position.
8. Bank book aur account balance.
9. Cash/petty-cash balance.
10. Stock quantity aur physical location.
11. Stock value aur goods in transit.
12. Site-wise balances.
13. Project/work-package cost attribution.
14. Applicable taxes, deductions aur retention.
15. Budget-versus-actual position.
16. Recognised income, cost aur profit views.
17. Period opening, movement aur closing balances.
18. Dashboard totals aur drill-down figures.
19. Detailed reports aur exported figures.
20. Supporting documents aur authorised visibility.

Har entry sabhi surfaces ko affect nahi karegi. Jahan effect nahi hona chahiye, wahan **“no effect” ka business reason** clear rahega. Ek transaction ko 20 jagah dikhana, usko 20 baar financially book karna nahi hai.

### 3. Connected construction-business journeys

| Transaction family | Required business connection |
|---|---|
| Supplier advance, challan aur purchase bill | Advance party position se linked; material receipt se stock; invoice se liability. Challan-to-bill conversion dobara stock create na kare. Direct purchase bill physical receipt ko sirf once recognise kare. |
| Payments aur allocations | Partial payment, one payment against multiple bills, multiple payments against one bill aur excess advance consistently settle hon. Payment cash/bank ko change kare; already recognised purchase cost ko dobara expense na banaye. |
| Site transfer | Source stock, transit aur receiving-site stock connected hon. Same-company movement nayi company purchase, external payable ya profit create na kare. Partial receipt aur disputed/damaged quantity separately explainable ho. |
| Material consumption aur returns | Consumption correct site/work-package ko attribute ho; stock availability/value adjust ho. Return, correction aur reversal original movement se linked hon; negative or impossible physical movements silently accept na hon. |
| Subcontractor aur labour entries | Work/bill amount, deductions, retention, advance adjustment aur payment ek settlement journey ka part hon. Gross cost aur net payable ka difference visible ho. |
| Staff salary aur advances | Salary period, earnings/deductions, advance recovery, net salary aur bank/cash settlement linked hon. Salary ya advance recovery expense mein duplicate na ho. |
| Loans aur interest | Principal liability aur interest cost separate hon. Principal receipt income na bane; principal repayment expense na bane. Accrued interest aur paid interest dobara count na hon. |
| Government/customer receipts aur P2 | Gross entitlement, commission/deductions, retained amount aur actual bank receipt reconcile hon. Gross income, net receivable aur cash received interchangeable figures na hon. |
| Security deposits/FD | Record-only security registration aur actual cash-funded deposit distinguish hon. Funding, held amount, release aur applicable interest ka correct asset/cash effect ho. |
| Cash, bank transfers aur other expenses | Own-account transfer income/expense na bane. Petty-cash funding, actual spend aur return connected hon; expenses correct project/site aur payment source se linked hon. |
| Equipment/vehicle-related activity | Existing vehicle/site assignments, material/fuel usage aur related costs correct period/site par reflect hon; quantity consumption aur expense duplicate na hon. |

Purchase/spend, material consumed, cash paid, liability outstanding aur profit alag business meanings rakhenge. Reports inhe bina explanation add karke ek misleading “total expense” nahi banayengi.

### 4. Complicated cases normal lifecycle ka part honge

- Partial delivery, partial invoicing, partial settlement aur outstanding remainder.
- Cross-month entries, backdated documents, effective-date correction aur carried-forward opening balances.
- Quantity/rate changes, charges, discounts, applicable tax, deductions aur rounding differences.
- Different sites/work-packages, inter-site movement aur receiving-side confirmation.
- Returns, rejected entries, cancellation, reversal aur correction after downstream activity.
- Concurrent actions, repeated Save clicks aur uncertain network responses: ek intent se duplicate business entry nahi banegi.
- Unchecked versus checked entries: pending checking visible rahegi; official-looking totals mein inclusion policy hidden nahi hogi.
- Missing references, insufficient stock aur unauthorised actions: clear failure; partial success ko completed journey nahi dikhaya jayega.

### 5. Agreed correction policy

**Checked entry edit ho sakti hai, lekin edit ke baad dobara checking mandatory hogi.**

- Original value, revised value, actor, time aur correction reason traceable rahenge.
- Existing document identity aur source links preserve honge; silent renumbering nahi hogi.
- Original financial effects adjust honge; naya amount purane amount ke upar accidentally add nahi hoga.
- Affected quantities, allocations, balances aur views revised entry se reconcile honge.
- Jahan downstream use ke baad direct edit unsafe ho, original entry se linked adjustment/reversal use hoga — history erase karke correction nahi.
- Financial effective date aur edit/checking timestamp alag meanings rakhenge.

### 6. Scale, speed aur media experience

- Updated target: **200,000 (2 lakh) simultaneously active users, with growth beyond that**, realistic mixed reads, writes, uploads aur downloads ke saath. Sirf registered accounts, open tabs ya idle logins ko concurrent capacity ka proof nahi maana jayega.
- Millions of transaction records aur photos/documents ke saath search, date/site filters aur browsing usable rahen.
- Common list/detail actions lightweight hon; user ko poora historical dataset download karne ki zaroorat na ho.
- Long-running export, upload ya other heavy operation ordinary entry-saving ko freeze na kare.
- Photos ke lightweight previews hon; business-critical originals available rahen.
- Upload progress, clear failure/retry state aur saved attachment ki confirmation ho. Failed upload ko saved attachment na dikhaya jaye.
- Downloads permission-protected hon; ek company ka document doosri company se accessible na ho.
- Company, site aur date filters sirf visual filters nahi — visible data aur figures ki real boundary hon.
- Ek company ka bulk upload/export doosri companies ki ordinary entry-saving aur browsing ko unusable na banaye.
- Peak demand par heavy work ka clear pending/progress state ho. Overload ko silent data loss, duplicate entries ya misleading “saved” confirmation mein convert nahi kiya jayega.
- Higher user volume par bhi role permissions, checking history, financial correctness aur company isolation weaken nahi honge.

Planning targets: ordinary warm list/detail actions generally under 2 seconds; common read responses ka 95th percentile target under 500 ms in the agreed workload. Yeh objectives hain, achieved performance ka claim nahi. Large-file transfer speed connection aur file size par depend karegi.

**Current position:** Na earlier 2,000-active-user target, na updated 200,000-active-user target, aur na millions-of-files handling abhi certified hai. Smaller-scale success ko 2-lakh-user proof nahi maana jayega. “And more” growth objective hai, unlimited capacity guarantee nahi.

Capacity acceptance mein ordinary and peak activity, simultaneous changes to the same business records, large histories, media activity, company isolation aur recovery behaviour included honge. 2-lakh target ke liye suitable operating capacity aur storage availability required hain; sirf application changes se itna scale guaranteed nahi hota.

### 7. Data protection aur daily recovery

- Roz ek automatic, protected recovery copy, running application se separate durable storage mein.
- Database information ke saath attachment references aur required originals ki recoverability preserve ho.
- Backup status mein last successful recovery point, failure aur protection gap clearly visible hon.
- Sirf archive ban jana “recoverable backup” nahi maana jayega.
- Company users ko global database wipe/restore ka access nahi milega.
- Daily backup se up to 24 hours ki changes last recovery point ke baad reh sakti hain; **zero data loss ka unconditional promise nahi hoga**.
- Required secure configuration absent ho to status explicitly “not active/blocked” rahega, fake success nahi.

### 8. Reports business journeys ke baad

Existing ledgers aur views ko connected figures dikhane ke liye correct rakhna foundation ka part hai. Full report catalogue ka redesign/expansion complete business journeys establish hone ke baad hoga.

Har report ka explicit purpose, inclusion rules, effective dates, opening/movement/closing treatment aur drill-down path hoga. Screen, export aur underlying entries same scope mein same figures dikhayenge. Financial reports silently truncated ya pending-checking entries ko silently final nahi dikhayengi.

## User flow

1. User apni company, authorised site aur relevant business task select karta hai.
2. Entry standalone duplicate record ke bajay relevant previous document/journey se linked hoti hai.
3. Save ke baad clear document identity, lifecycle status aur applicable next action milta hai.
4. Authorised checker review karta hai; rejection/correction original entry se connected rehti hai.
5. Receipt, conversion, transfer, consumption, allocation ya settlement journey ko aage badhata hai.
6. Affected balances aur views same business result dikhate hain; user figure se original entry tak pahunch sakta hai.
7. Edit hone par revised effects reflect hote hain, checking pending hoti hai aur correction history available rehti hai.
8. Journey complete tab maana jata hai jab required fulfilment/settlement aur applicable effects accounted for hon — sirf ek form save hone par nahi.

## UI/UX feel

- Existing SitePe identity aur familiar workflows preserve hon; unnecessary redesign nahi.
- Mobile par daily entry work fast, readable aur stable ho; desktop par dense accounts easy to compare hon.
- Clear action labels, visible states, source references aur meaningful drill-downs.
- Amounts, quantities, period filters aur pending-checking indicators consistently labelled hon.
- Source-data mismatch, failed save, stale figure ya missing backup protection hide na ho.
- Large lists, long company names, multiple line items aur heavy attachments ke saath layout usable rahe.

## Implementation phases

### Phase 1 — MVP: complete materials-to-settlement foundation

**Abhi build hone wala scope:** existing feature-intent/impact register aur pehla fully connected construction-accounting slice:

- Supplier advance → challan/material receipt → conversion/direct bill → partial/final payment → supplier settlement.
- Related stock → inter-site transfer/receipt → consumption/return → site/work-package attribution.
- Shared correction/rechecking rules, traceability, period carry-forward aur permission boundaries.
- Is slice ke existing ledgers, balances aur dashboard figures ka consistent result.
- Usable mobile flows, lightweight browsing, reliable save/upload states aur daily-recovery capability where required secure configuration is available.

Is phase ko poore ERP ya 200,000-user certification ki completion nahi kaha jayega. Yeh ek complete connected foundation hai, disconnected screens ka collection nahi.

### Phase 2 — remaining existing journeys aur capacity completion

- Same complete-lifecycle standard labour/subcontractors, salary/advances, loans/interest, receipts/P2, deposits/FD, cash aur existing equipment/vehicle activity par apply ho.
- Cross-module corrections, period transitions aur company/site access uniformly behave karein.
- Daily recovery aur private media protection ke outstanding activation blockers resolve hon.
- Full mixed-workload **200,000+ active-user objective** aur large data/media experience evidence-backed ho; unsupported scale claims na hon. Smaller capacity milestones intermediate evidence honge, final acceptance ka substitute nahi.

### Phase 3 — reports, one by one

- Party/bill-wise dues, bank/cash, stock/movement/value, project/work-package cost, budget, salary, loans/interest, receipts/deductions/deposits aur company performance reports.
- Har report agreed business definitions se derive ho, existing mistaken totals ko copy karke nahi.
- Report → movement → source document → correction/checking history tak traceability.
- Screen/export consistency aur complete scope visibly clear ho.

## Assumptions

- Approved policy: checked financial entries may be edited, with preserved history and mandatory rechecking.
- “Sab data delete” ko replaceable **test/workspace business data** reset ki permission maana gaya hai, live customer/company records delete karne ki permission nahi. Existing business configuration, role rules aur feature-intent documentation preserve rahenge. Is plan ke dauran koi deletion execute nahi hua hai.
- Fresh business activity ek coherent, completed operating journey ka part hogi; random disconnected entries progress ka substitute nahi hongi.
- Existing documented construction workflows and company-specific rules authoritative starting point hain. Safety-critical ambiguity mein irreversible action block hoga, guessed financial posting nahi.
- Existing company currency, units, tax configuration aur numbering conventions preserve honge; new country/tax assumptions introduce nahi honge.
- New login system, new unrelated modules aur cosmetic redesign is scope mein nahi hain.
- Daily backup scheduling company time zone follow karega where already configured; otherwise default 02:00 UTC daily hoga.
- Storage configuration previously skipped hai; private uploads aur automated off-server recovery ko abhi active nahi maana jayega. Unavailable configuration silently replace ya fabricate nahi hogi.
- Current storage capability se resumable giant-file uploads, unlimited file size, instant massive exports ya guaranteed physical deletion assume nahi kiye gaye hain. Hiding an attachment and permanently deleting its stored copy alag operations hain. Verified deletion support ke bina automatic permanent deletion promise nahi hoga.
- Existing unverified dashboard summaries financial authority nahi hongi; correct source-based figures ko optimistic fast-but-wrong totals par priority milegi.
- Speed numbers planning targets hain. “100% complete” sirf explicitly scoped journeys aur their applicable effects ke liye use hoga, whole-company zero-risk guarantee ke liye nahi.
- Latest user instruction earlier 2,000-user target ko **200,000+ simultaneously active users** se replace karti hai. Yeh demanding capacity objective hai, achieved status ya unconditional warranty nahi.
- No further product questions are needed for this proposal. Unspecified choices conservative defaults follow karengi: correctness before optimistic speed, original records before destructive correction, company isolation before convenience.
- High-volume operation depends on available operating resources, storage limits and authorised running costs. Destructive live actions ya substantial new spending ko “go deep” ki blanket permission nahi maana jayega.
- Is proposal ke baad sirf Phase 1 MVP build scope hai; Phase 2 aur Phase 3 separate completion phases hain.