# Custom Report Contracts — SitePe Phase 2 Planning Companion

**Detailed revision:** this remains the field/decision index. [Resolved Custom Formula Decisions](deep_custom_decisions.md) and the [Event-Level Decision Book](deep_logic_contracts.md) now govern exact source interpretation, recommended metric changes and numerical bridges. In particular, “frozen” below does not preserve a stale source shortcut against a later approved source contract. Earlier conditional salary, retention and FD wording is resolved in those documents, not left to guesswork.

Custom features ki mehnat report mein tab preserve hoti hai jab label, mathematical formula, source meaning, timing aur drilldown ek hi business question ka answer dein.
Ye contracts main proposal ka part hain: abhi expected logic aur separately decidable proposals; current numbers correct hone ka certification nahi.

**Phase 1 completion scope:** this register contains 180 stable custom decisions:16CS,41IN,45CR,41CA,13BU,24EM. Dynamic CA08/23/32 children retain the parent ID plus the actual party-type/source identity, never their changing card position. These are decision IDs, not additional report entrypoints or newly approved code changes.

### Reference key used throughout this register

Older B-number shorthand names business-contract families, not additional reports. The governing equations are in the [Event-Level Decision Book](deep_logic_contracts.md):

| Key | Business family | Event Book sections |
|---|---|---|
| B1 | Actual cash, account custody and period rollforwards | 2–3,14; also [Cash/UPI Contract](collection_logic.md) |
| B2 | Invoice liability, withholding, retention and supplier advance | 4 |
| B3 | Government receipts, deductions and recognition | 5 |
| B4 | Payroll entitlement, advances, cash and employer cost | 6 |
| B5 | Loan principal, accrual and prepaid pools | 7 |
| B6 | FD principal/lien and BG exposure/charges | 8 |
| B7 | P2 entitlement, commission and actual collection | 11 |
| B8 | Stock, consumption, fuel and transfers | 9 |
| B9 | Exclusive recognised costs and source contribution | 9,14 |
| B10 | Work Programme progress, execution and requirements | 12 |
| B11 | Budget source actual versus manual planning actual | 13 |
| B12 | Review, evidence, reconciliation and closure states | 2.3,15,17–18 |

References to S10A01/02 in older rows mean CR01/CR02 here. The later resolved recommendations govern any conditional wording below. In particular, IN04 is recommended **bill-only supplier liability**, not silent inclusion of every native payable; IN18 means **positive unbilled residual**, not approval-pending count. The active-site and party-filter exceptions for Current Status remain distinct from historical all-site positions. Source-access restrictions always apply before any selected-site allocation or aggregation.

## 1. Custom management report ko standard accounting report samajhne ki galti nahi

Teen layers separate rahengi:

1. **Business fact:** actual bank movement, earned salary, original material receipt, actual retention release.
2. **Custom management interpretation:** effective revenue, Office-excluded field gross profit, Current Status transfer credit, particular planning categories.
3. **Presentation:** label, period, scope, subgroup, ratio, drilldown and export.

Fact galat ho toh report mein compensating invented number nahi. Interpretation user-defined ho toh generic accounting opinion se rewrite nahi. Label misleading ho toh label clarification aur formula change two separate approval decisions.

**Version decision:** existing frozen Current Status/Insights/Company Report version retains its declared formula. Proposed source-binding correction, different numeric input set or revised metric gets an explicitly approved interpretation/version where existing freeze demands it. The words “canonical”, “world best”, “P&L” or “reconciliation” do not grant permission to erase a custom rule.

## 2. Current Status / Part-B — individual contracts

### Exact business basis to preserve

For one selected authorised active site and declared period:

- **B** = external bill value, internal transfer bills excluded.
- **N** = eligible non-supplier independent payment cost; salary/loan mirrors and principal/advance non-cost movements not counted twice.
- **DK** = non-salary daily expense.
- **S** = salary amount on the frozen Current Status salary basis. Existing custom cash-oriented interpretation must not silently become payroll accrual; a source-correct salary-month variant is a distinct proposal.
- **W** = wallet expense, not wallet funding/transfer.
- **P** = P2 commission cost assigned to its documented Office/company scope.
- **BG** = source-supported BG charges, not guarantee amount.
- **GD** = permanently classified govt deductions: TDS + GST deduction + other; retention excluded.
- **G** = government gross receipt; **R** = retained amount from the corresponding recognition events.
- **OI** = source-supported other income, internal-transfer income excluded.
- **TS/TR** = completed/recognised internal transfer credit/debit on the existing management allocation basis. Physical dispatch/transit is separately reconciled.

Preserved latest custom relationships:

```
Other Cost          = DK + S + W + P + BG + GD
Non-Bill Total Cost = N + Other Cost
Total Expense       = B + Non-Bill Total Cost
Effective Revenue   = G − R
Transfer Net        = TS − TR
Status              = Effective Revenue + OI + Transfer Net − Total Expense
```

This sign convention means sending-site transfer credit improves site status and receiving-site internal allocation reduces it. Across the complete same-company paired scope, internal effect cancels. A selected subset can legitimately show a nonzero transfer net; that is not newly earned external income.

Loan interest, FD principal loss or employer CTC may belong to broader source-profit/report contracts but are **not silently appended to this frozen formula** merely because they exist elsewhere. Their absence/difference receives an explicit bridge or separately approved revised field contract.

### Independent field decisions

| ID / Field | Exact expected meaning | Preserve / proposed correction / required comparison |
|---|---|---|
| CS01 Bills | B by bill date; original face value and adjustments, no transfer-bill financial expense. | Preserve B meaning; every source in Bills detail sums to B. Header charges already inside B, not added in Other Cost again. |
| CS02 Non-Supplier Cost | N by relevant payment/cost event date; eligible independent expense movements only. | Do not include supplier payment, salary mirror, loan principal, FD funding or recoverable advance because party is “not supplier”. Exclusion list must explain payment total vs N. |
| CS03 Other Cost | DK+S+W+P+BG+GD on each component's declared date basis. | Detail presents all six components, with source ownership. P2 Office scope and salary cash/accrual difference explicit. No generic sum of “all expenses” plus components. |
| CS04 Transfer Net | TS−TR for the same business-recognition window and site set. | Source credit and destination debit shown separately. Transfer document date, dispatch date and receipt date not interchangeable. Cross-period transit explains timing. |
| CS05 Total Cost | N+Other Cost; **does not include B**. | Preserve this custom definition even if label differs from standard “total cost”. Formula explanation says non-bill cost; do not add B here and again in CS06. |
| CS06 Total Expense | B+N+Other Cost. | Equals CS01+CS05; no adding CS03 again. Expense subtotal is not a cash-out figure. |
| CS07 Gross Received | G from govt original entitlement/receipt events; no P2 gross deal value. | Same source cohort as govt receipt gross register. Later retention release does not recreate original gross. |
| CS08 Cheque Received | Net govt receipts, including recorded non-cheque channels if historical label uses “cheque” for net. | Proposed label “Net Govt Receipt” without changing numeric meaning. Does not mean all company receipts or merely physical cheques. |
| CS09 Other Income | OI on approved recognition/source date; include FD interest only once via its native source linkage. | No FD principal release, loan proceeds or internal-transfer credit included. Recognised income vs actual cash difference is explicit. |
| CS10 Status | (G−R)+OI+(TS−TR)−(B+N+Other Cost). | Preserve sign and custom meaning. Show “management status”, not bank balance or statutory profit. Row detail explains all operands. |
| CS11 Govt Expense context | GD permanent classifications within CS03, informational breakout. | Not an additional expense to CS06. Explicitly recoverable deduction excluded from permanent-cost portion. |
| CS12 Retention context | Retention used in effective revenue plus separately remaining receivable where shown. | Origin retained amount vs closing unreleased retention named separately; release/reversal changes closing not original history. |
| CS13 Transfer Sent | TS; internal allocation credit only. | Informational component of CS04, not independently added to company revenue. |
| CS14 Transfer Received | TR; internal allocation debit only. | Informational component of CS04, not additional supplier payable. |
| CS15 Company total | Sum eligible site rows for additive fields with same scope, including Office if selected/default contract includes it. | “All active sites” is not “all historical sites”. Unallocated/company-only components need explicit separate bridge, not unexplained difference. |
| CS16 Counts | Distinct business documents/events contributing to each field, by declared definition. | One mixed-site salary payment may appear as shares but is not multiple company payments. Subtotal rows not counted as sources. |

### Worked custom-status example

Site bill₹1,000; eligible non-supplier cost₹100; daily₹50; salary on this report's declared basis₹80; wallet₹20; BGcharge₹10; govt permanent deductions₹35. P2 Office expense not assigned to this construction site. Gross₹1,500; retention₹100; other income₹25; sent₹200; received₹50.

- Other Cost=50+80+20+10+35=₹195.
- Total Cost=100+195=₹295.
- Total Expense=1,000+295=₹1,295.
- Effective Revenue=1,500−100=₹1,400.
- Transfer Net=200−50=₹150.
- **Custom Status=1,400+25+150−1,295=₹280.**
- Govt net cash=1,500−100−35=₹1,365, which is not₹280.
- Without internal transfer allocation, source contribution would be₹130 on the same income/cost basis. That₹150 difference is legitimate management allocation, not company profit.

### Scope restrictions to preserve

- Current Status intentionally ignores party-type slicing in its custom computation. The UI must mark this filter not applicable here rather than pretending party-filtered totals changed.
- Site filtering and company permissions still apply. “Filter ignored by custom design” is not permission to ignore site access.
- Active-site operational view remains named as such. Historical site ledger and as-of receivable/loan/stock position must not silently inherit active-sites-only filtering.
- Historical salary inputs use their original stored allocation, not today's assignment. Correcting that attribution while retaining frozen cash basis is different from changing cash basis to accrual.

## 3. Company Insights — all 41 indicator decisions

The historical 41-indicator book contains both frozen formulas and marked TODO/placeholder ideas. The following table distinguishes the documented expression from its proposed trustworthy meaning. An old placeholder is not automatically an approved fact.

Common rule: applicable authorised site/date scope is shared with the underlying source; company-only balance is restricted to users allowed to see that balance. A Part-B-derived field inherits Part-B's documented party-filter exception, not permission bypass. Ratios never imply collection/profit performance if numerator and denominator represent unrelated businesses.

| ID / Indicator | Documented formula or purpose | Proposed contract and decision boundary |
|---|---|---|
| IN01 Total Revenue | Part-B gross received + other income. | Preserve the frozen gross-based indicator with that label/basis. Effective recognised revenue=(gross−retention)+OI is a separately approved source-profit interpretation, not an unnoticed swap. Compare source gross and OI; no loan/FD principal/P2gross invention. |
| IN02 Total Expenditure | Part-B Total Expense. | Exactly CS06 same scope/version. Broader company cost including interest/FDloss cannot be appended without revised definition. Cash outflow stays separate. |
| IN03 Net Position | Part-B Status. | Exactly CS10, including latest documented retention/deduction and transfer-sign rules. Do not derive anew as IN01−IN02 if that omits retention/transfer. Build operand bridge. |
| IN04 Outstanding Payables | Historical bill face−bill paid amount. | Proposed true as-of contractual obligations: source allocations, opening, tax withholding, retention and native salary/loan obligations distinctly scoped. If keeping bill-only metric, label “bill payable” and do not imply all-company liabilities. |
| IN05 Outstanding Receivables | Historical bill value−govt gross received. | This can be a management funding/purchase-vs-receipt gap, not proof of client debt. Preserve formula only with explicit management-gap meaning; propose actual receivable as separately named source-entitlement metric. No fabricated client invoice to justify existing label. |
| IN06 Cash in Hand | Historical sum of bank balances. | Bank balance is not physical cash. Proposed label correction “Bank Balance” retaining exact bank basis; true physical cash comes from custody ledgers. As-of account balances must include movement history, not stored opening alone. Full company banking access required. |
| IN07 Total Bills | Count eligible external bills. | Match S10A01/02 population for same dates/scope; internal transfer bills and duplicate business versions not inflate count. |
| IN08 Total Payments | Count recorded payment documents. | Preserve declared register population; if expanded to all native disbursements, that is a separately named definition. Native+mirror not counted twice under economic-event count. Refund counts and net value separate. |
| IN09 Average Bill Value | Bill value/bill count. | Same external-bill numerator/denominator; not supplier-only amount divided by all-party count. No bills=not meaningful; frozen0 remains labelled no observations. |
| IN10 Collection Efficiency | Gross govt received/bill value×100. | Preserve as custom coverage ratio, not customer-invoice collection efficiency when B represents purchases. No cap at100%. ₹150receipt/₹100purchase=150% coverage, not150% debt collection. True collection efficiency requires same source entitlement cohort. |
| IN11 Cost to Revenue Ratio | Total Expense/Total Revenue×100. | Same frozen version of IN02/IN01, explicit gross/effective basis. Zero revenue cannot show “efficient0%”. Source-profit alternative separated. |
| IN12 Transfer Net Effect | Part-B transfer net. | Exactly CS04. Entire company paired scope expected0; selected site/subset may nonzero; no external revenue. |
| IN13 Other Costs | Part-B Other Cost. | Exactly CS03, not S10A bill “other charges”. Similar names do not imply equal values. Bill charges already in B. |
| IN14 Active Sites | Eligible active-site count. | Same authorised active-site population as Part-B, Office inclusion explicit. Site activity during period does not automatically change master active status. |
| IN15 Inactive Sites | Sites explicitly inactive. | Preserve declared lifecycle statuses; missing/archived/closed not auto-mapped without rule. Count authorised sites; no hidden-site counts leaked. |
| IN16 Total Parties | Distinct eligible party masters. | Current master count labelled point-in-time, not period financial activity. Staff-master alias not an additional party unless explicitly counting both master types. |
| IN17 Total Challans | Book conflicts between all-status count and excluding converted. | Proposed decision: operational total includes all eligible challan documents, with converted separately; unbilled amount/count remains S10A unbilled metric. Preserve frozen historical version explicitly rather than silently forcing one definition. |
| IN18 Pending Challans | Historical total−converted. | Proposed label “Unconverted challans” for that exact count. Genuine pending approval vs unbilled residual vs rejected/cancelled must be separate; partial conversion counted by residual eligibility, not blanket converted flag. |
| IN19 Unchecked Bills | Current all-time unverified bill backlog. | Preserve backlog basis, explicitly not selected-period bill count. Rejected proposals/recheck states distinguished. Related period-filtered alternative independently named. |
| IN20 Unchecked Expenses | Current all-time unverified expense backlog. | Same B12 control meaning; actual spent cash still included in full financial books. Clearly state whether daily-expense-only or all native expense families. |
| IN21 Days Since Last Activity | Today minus latest bill/payment business date. | Preserve limited definition “last bill/payment activity”; no activity=unavailable, future date not negative inactivity. Does not claim last user login or last stock activity. |
| IN22 Average Payment Days | Average(payment date−linked bill date). | Only actual matched bill-payment allocation pairs. Preserve unweighted mean if approved frozen definition; advances before bill shown separately, not falsely late. No matched pairs=unavailable. Amount-weighted measure requires separate label. |
| IN23 Average Bills per Month | Bill count/max(1, period-days/30). | Preserve this declared approximate-month convention; do not silently substitute calendar-month count. Count and interval same scope. Show denominator convention. |
| IN24 Average Payments per Month | Payment count/same month denominator. | Same population as IN08; native/mirror count definition consistent. Do not change source breadth only for this ratio. |
| IN25 Expenses per Month | IN02 expenditure/same month denominator; historical note offers alternative daily-only source. | Choose IN02 Total Expenditure, not ambiguous daily-only fallback. Label “Average management expenditure/month”; a daily-expense-only metric is separate. |
| IN26 Top Party Outstanding | Maximum party billed−paid. | Rank final residual, not highest billed party before payments. True-due variant includes opening/settlements and labels native scope. Advance balances not ranked as debt. Stable tie rule. |
| IN27 Top Site Expenditure | Historical bill value+daily expenses per site. | Preserve two-component historical measure with explicit label; proposed complete B9 site-cost ranking separately approved. Do not call it exhaustive expense if salary/wallet/interest omitted. |
| IN28 Stock Items Tracked | Distinct item identities in stock positions. | Distinct items vs stock positions separate. Same item in3sites=count1company item; count3positions. Compatible permission scope. |
| IN29 Low Stock Alerts | Quantity below positive configured minimum. | Preserve strict “below min” predicate; specialist reorder alert may use≤reorder threshold, so intentional difference documented. No configured threshold=not classified. |
| IN30 Challan Conversion Rate | Converted challan count/all eligible challans×100. | Denominator must include converted; cannot reuse an unbilled-only count. Partial conversion separate unless completed conversion. No challans=frozen0/no observations, not completed100%. |
| IN31 Retention Money | Historical placeholder retention purpose. | Proposed as-of **retention receivable from govt/client** net of releases/adjustments. Retention payable to suppliers separate, not netted. Source-origin retained amount shown only as origin subtotal. |
| IN32 Bank Guarantee Amount | Active guarantee exposure. | B6 outstanding guarantee face as ofcutoff; guarantees currentlyclosed may beactive historically. Not funded asset/cash. No invented BG from site label. |
| IN33 Advance Balance | Historical positive party opening balances. | That is opening-only, not true current advances. Proposed current unapplied supplier advances from actual dated issue/application/refund; staff advances separate. Old opening-only formula can remain labelled baseline but not advertise full advance balance. |
| IN34 Security Deposit | Historical placeholder deposit purpose. | Sum source-supported refundable security deposits outstanding, with paid/held orientation. FD lien, retention and deposit must not doublecount same resource. Unsupported source=unavailable, not0. |
| IN35 Overdue Bills | Due date<asof with positive unpaid contractual residual. | Real due-date/terms evidence required. No automatic30day due-date invention. Retainednotyetdue amount separate from immediate overdue. |
| IN36 Interest Accrued | Loan schedule interest. | B5 actual contract accrual through cutoff, not all future schedule rows or onlycurrentlyactive loans. Separate period accrued vs cumulative asof; includes correct site allocation and historical closures. |
| IN37 Overdue Amount | Sum overdue bill residuals. | Same population as IN35, residual after allocations/withholding as applicable; not wholebillface or independent max(0) clipping that hides correction errors. |
| IN38 Cash Burn Rate | Historical expenditure/company-active-months. | This is expenditure run rate, not actual cashburn. Preserve arithmetic with accurate label; actual cashburn variant uses B1external cash outflow over explicit comparable period. Numerator/denominator history mismatch not masked. |
| IN39 Highest Expense Category | Daily expense category withlargest amount. | Preserve daily-expense-only category universe unless expanded separately. Negative reversals retained; same category identity and period as underlying category table. |
| IN40 Expense Categories Used | Distinct category values with expense activity. | Current/all-time vs selected-period explicitly declared; blank=uncategorised, not dropped expense. Count categories, not rows. |
| IN41 MoM Revenue Change | Historical current-month billed vs previous-month billed. | This is change in billed/purchase value, not govt recognisedrevenue. Preserve formula with corrected name; proposed genuine revenue MoM separately compares same Rbasis. Zero prior month=no comparable %, frozen0 labelled. Partial current month vs fullpreviousmonth clearly stated. |

### Insights comparison examples

- Bill₹1,000, govt gross₹800, retention₹50: historical IN05 gap₹200 does **not** prove client owes₹200. Genuine retained receivable is₹50 plus any independently recorded unsettled client entitlement.
- PartyA billed₹1,000, paid₹950; PartyB billed₹600, paid₹100: largest due is PartyB₹500, not largest-billed PartyA₹50.
- One item across three sites yields IN28=1 distinct item. If all three site positions are below minimum, IN29may=3 alerts. Those counts are intentionally different.
- Bills₹100,000/2approximate months gives₹50,000 average billed value permonth only if metric defines amount; billcount20/2 gives10bills/month. Never format count or percentage as rupees.

## 4. Company Report / S10A — all 45 fields

This report is not Company Insights and not Current Status. Its historical aggregate fields have deliberately narrower source populations. “Same number expected” only applies when population, date, site, party and semantic basis match.

### Frozen filter meaning

- Period fields use each source's business date, not document creation date.
- General party-type view follows the declared current master classification and excludes records with no linked party from a party-type-specific result. Such excluded unlinked expenses remain visible in the unrestricted expense report.
- The historical party-summary exception may use stored document type because its contract is limited to bills/payments; that distinct classification rule is explicitly recorded. A move to uniform current-type classification requires a separate decision, not an unexplained subtotal change.
- Office is a normal site row when in scope. Internal transfer bills excluded from external bill totals.
- Checked/unchecked source records count where financially effective; checking controls separate.
- Cumulative outstanding section is through cutoff, while headline period difference is within selected window. These are not interchangeable.
- Top50party/site/item views are subsets; grand totals cannot silently become top50totals.

| ID / Field | Required formula / basis | Proposed clarification or comparison |
|---|---|---|
| CR01 Bills Total | Sum eligible external bill face by billdate. | D01/F02; face includes recorded charges/tax/discount. |
| CR02 Bills Count | Count same external bill population. | Average denominators use exactly this set. |
| CR03 Payments Total | Signed payment-register amount by paymentdate on declared source scope. | L04/Q22 with same native-source inclusion; company cash total may have more native families and needs bridge. |
| CR04 Payments Count | Count same register events; reversal count distinct from netvalue. | CR03source list; not number of allocation lines. |
| CR05 Expenses Total | Declared daily-expense register sum by expensedate. | Do not label all-company cost if broader salary/wallet/BG/P2 not included; E01 has broader meaning. |
| CR06 Expenses Count | Number of CR05 source records. | Same checked/type filters as amount. |
| CR07 Challans Total | Unbilled eligible challan value only. | Converted quantity/value not counted again beside bills; partial unbilled residual explicit. Operationalall-challan register differs intentionally. |
| CR08 Challans Count | Count eligible unbilled challans/residualdocuments. | Same eligibility asCR07, not converted-historycount. |
| CR09 Net Outstanding | Historical period CR01−CR03. | Preserve as **period bill-payment difference**. True closing due needs opening,allocation andnativecontract bridge; supplier purchase is not automatically receivable. |
| CR10 Material/Base Cost | Sum base eligible bill-line value before recorded header charges. | With mixed service/material bill, label base itemvalue or split; not physical stockvalue by assumption. |
| CR11 Labour Charges | Sum labour-charge component already in billface. | Informational decomposition, not extra labour paymentcost. |
| CR12 Transport Charges | Sum transport component already in billface. | Freight-line cost not added again if included asitem/landedcomponent. |
| CR13 Other Charges | Sum original bill other-charge component. | Not equal Part-B Other Cost; sharedlabel ambiguity resolved. |
| CR14 GST Amount | Sum original billed GSTcomponent. | Not govt-client GST deduction or supplier tax remittance; no guessedrate recalculation. |
| CR15 Discount Total | Sum original discountcomponent with source sign. | Formula subtracts discount once, not fromalready-netbaseagain. |
| CR16 Grand Total | CR10+CR11+CR12+CR13+CR14−CR15 under original bill's recorded component meaning. | EqualsCR01foridenticalset; component definition mismatch receivessourceexplanation,notplugnumber. |
| CR17 Cost Breakup Count | Count same bills contributingCR10–16. | EqualsCR02foridenticalfilters. |
| CR18 Party Name | Displayname ofidentifiedparty. | Same-name parties remain distinct; names not source linkage. |
| CR19 Party Type | Declared classificationbasis, stored-vs-current distinction above. | No unexplained regrouping acrosssections. |
| CR20 Party Billed | Sum billface forparty inwindow. | Party group sum plus other/unlistedparty population reconcilesCR01. |
| CR21 Party Paid | Sum eligibleparty payment inwindow. | Samegroup source population asCR03, excludingnonewithoutreason. |
| CR22 Party Outstanding | Historical CR20−CR21, perioddifference. | Truepartyclosing needs B2opening/allocations. Rename orprovidebridge, not silentlyclaimalltimepayable. |
| CR23 Party Bill Count | CountCR20bills. | Countstable acrosspagination. |
| CR24 Party Payment Count | CountCR21events. | Allocationlinecount not substituted. |
| CR25 Site Billed | CR01groupedbyhistoricalsite. | Sumvisiblecompleteauthorisedsites=CR01; inactivehistoricalsitepolicyexplicit. |
| CR26 Site Paid | CR03groupedbyhistoricalsite/allocationwhereappropriate. | Company-bank balance not allocatedbycurrentsite. |
| CR27 Site Expenses | CR05groupedbycostsite. | Narrowdaily-cost meaning retained; no silentall-costclaim. |
| CR28 Site Bill Count | CR02groupedbysite. | Onebillheader count, notlines. |
| CR29 Site Name | Stable siteidentity plusdisplayname, Office normalrow. | Renamingnotmergehistoricalsites. |
| CR30 Monthly Billed | SumCR01bybillmonth. | Allmonths sumperiodCR01; missingvalidactivitymonth maydisplay0. |
| CR31 Monthly Paid | SumCR03bypaymentmonth. | Crossmonthsettlement preserved; not moved tobillmonth. |
| CR32 Monthly Expenses | SumCR05byexpensedate month. | Ifshowingaccruedpayrollinstead, newdefinitionneeded. |
| CR33 Monthly Bill Count | CR02bybillmonth. | Samegranularity/filters asCR30. |
| CR34 Cumulative Billed by Type | Eligible billface throughasofcutoff, notfromdate-only. | Explicitcumulativeheading; openingcontract notduplicated. |
| CR35 Cumulative Paid by Type | Eligible signedpaymentsthroughcutoff. | Sameclassification/scope asCR34; oldpaymentnotexcludedbyperiodstart. |
| CR36 Cumulative Outstanding | HistoricalCR34−CR35. | Trueasofliability requiresopening,withholding,advances/nativeposition adjustments. Keeprawdifference labeluntilapprovedmeaningchange. |
| CR37 Cumulative Bill Count | CountCR34eligiblebills. | NotperiodbillcountCR02. |
| CR38 Expense Category | Stablecategory, blank→uncategorised. | No cost disappears due missingcategory. |
| CR39 Category Total | CR05sumpercategory. | Fullgroups sumCR41,notjusttopvisiblecategories. |
| CR40 Category Count | Countrecords contributingCR39. | Expensecountnotdistinctpartycount. |
| CR41 Expense Grand Total | SumallCR39categories. | EqualsCR05underidenticalfilters. |
| CR42 Stock Item Name | Identity/displayfromactualstocksource. | Aname-onlyunlinkeditemdoesnotmergewithmasteritem. |
| CR43 Stock Quantity | Proposed current/asof stock balance B8, notallreceivedchallanquantity. | Historicalchallan-derivedfallback onlymeans“received quantity”; mustnotclaimonhand. Formula/sourcechangeisexplicitapproval. |
| CR44 Stock Unit | UnitforCR43quantity; declaredconversionifused. | kg andbagsnotadded; unitlabelcannotbechosenfromrandomlatestrow. |
| CR45 Stock Source/Basis | Describes actualbalancevsreceipt-derivedquantityandcutoff. | Incompletefallbacknotgreencompletevaluation; no sourcefieldpretending fullreconciliation. |

### Ranking and ratio meaning

- Historical party ranking: billvalue descending, stable party tie; “Top Party Outstanding” elsewhere ranks **due**, so rankings need not agree.
- Historical site comparison ranking: billed+daily-expense descending, not complete profitability. Keep label truthful.
- A top50table's displayed rows may not sum wholecompanyheadline. Required bridge: all-filtered total, shown-subset total, remaining population total/count without leaking inaccessible records.
- Monthly zero fill only for known valid empty months. Missing permission/data source is not zero activity.

## 5. Detailed Company Analysis — dynamic “40-point” report and drilldowns

Number of cards can change with configured party types and income sources. Approval uses stable business names below, not cardposition. Every dynamic “per type/per source” instance inherits its own parent's formula and access rules.

### Company-level bridge to preserve

- Site Other Cost follows Current Status's declared component/basis version.
- **Company Other Cost = sum eligible site Other Cost + explicitly company-only accrued interest + legitimate unallocated salary component not already in site rows.** Unallocated is not licence to put hidden-site salary in Office. If actual sourceallocation exists, use it; unresolvedallocation staysidentified.
- **Company Total Cost = eligible non-supplier cost + Company Other Cost.**
- **Company Total Expense = external bills + Company Total Cost.**
- **Company Total Revenue = effective govt revenue + eligible otherincome.**
- **Company Net Profit = Company Total Revenue − Company Total Expense.**
- **Field Gross Profit (Office-excluded custom view)** = effective govt revenue for the report scope − external bills on non-Office sites − eligible non-supplier cost on non-Office sites − Other Cost on non-Office sites − separately included company-level accrued interest − genuinely unallocated salary not already included. This is the documented detailed-analysis variant, not the same formula as B9 gross profit. In particular, excluding Office costs does not automatically mean excluding every Office receipt from the inherited revenue operand. Any change to that asymmetry requires this report's separate decision; it is not silently “standardised”. Company-level amounts remain subject to authorised scope.
- “All payments” is a paymentregister metric; it is not the non-supplier cost operand above. Same label used differently must be corrected, not supplierpayments addedtocost.

| ID / Card or drilldown | Required meaning | Proposed justification/correction boundary |
|---|---|---|
| CA01 Gross Govt Receipt | Sum originaleligiblegross,receiptcohort. | B3/CS07; no P2grossorloandraw. |
| CA02 Retention Amount | Originalretentioninperiod; distinct closingreceivableifshown. | Originamount not remainingbalance afterrelease; no doubleexpense. |
| CA03 Net Govt Receipt | Gross−deductions−retention fromoriginalsource. | Actualbankreceiptbridge, not effectiveprofitrevenue. |
| CA04 GST Deduction | Client/Govt recordedGSTdeduction,classificationvisible. | SeparatepurchaseGSTandtaxwithheldfromsuppliers. |
| CA05 TDS Deduction | Client/Govt recordedTDSdeduction. | Permanentexpenseasdocumenteddefault; explicitrecoverableclassificationseparate. |
| CA06 Other Deductions | Recordedotherdeduction components. | Refundable/permanentclassificationexplained; not automaticallymiscellaneouscashspend. |
| CA07 Total Supplier Bills excluding Transfer | Definedexternalbills bybilldate. | Supplierlabel vsall-externalbilltypes mustmatchpopulation; no internaltransferorsecondchallancost. |
| CA08 Payment—each Party Type | Actualdatedpaymentregisterevents forthatdefinedtype. | Type-specificdrilldownsum=card; not generalnon-supplier sitebreakdownreusedforeverytype. |
| CA09 Total Payments—All Types | SumCA08includingexplicitunclassifiedwhereapplicable. | Doesnotbecomeexpenseoperandwithoutcostclassification. |
| CA10 Daily Kharch | Non-salary expense source netofcorrections. | B9component; salarymirror notduplicated. |
| CA11 Wallet/Roznamcha Expenses | Wallet-funded expenses,notcashissuedtocustodian. | Z03/Z04sameevents; fundingexcluded. |
| CA12 Total Salary Paid | Datedpayouts,withgross/net/source allocationcontext. | B4cash; distinctfromearnedcostandCTC. |
| CA13 P2 Commission | DatedOfficecommission postingsandvalidcontras. | P04/B7; noncashwithholding; construction-siteslice notcompanywideleak. |
| CA14 BG Charges breakout | Datedsourcechargecost,notBGface. | G05; no expense-mirror duplicate. |
| CA15 Govt Expense breakout | Permanentclientdeductions includedinsideOtherCost. | B3; informationalbreakoutnotaddedtwice. |
| CA16 Unallocated Salary | Onlygenuinelyunallocatedsourceamount, distinctfrominaccessibleallocation. | Site+unallocated=companysource; neverreassignhistoricalsourcebasedontoday'smaster. |
| CA17 Other Cost to Company | Companybridge above, exactcomponentcoverage. | Drilldowntotal=card, includinglabelledcompany-onlyamounts; no omittedinterestthenunexplainednetprofit. |
| CA18 Total Expense | Externalbills+eligibleindependentnon-suppliercost+CA17. | Label“Bills+AllPayments” correctedifformulausescost-onlyN; no double supplierpayments. |
| CA19 Gross Profit—Office Excluded | Namedfieldprofit formula, Officepolicy andcompany-onlycosts explicitlylisted. | Compareonlysamefieldscope; freezeversionbeforeanyratio/basechange. |
| CA20 Gross Margin | CA19/divisor specified as effective revenue for thiscustomview×100. | Not silentlyuse netbankreceipt; zero/non-comparable explained. |
| CA21 Net Profit—All Income/All Cost | Effectivegovtrevenue+recognisedotherincome−CA18. | Principal/advances/FDfundingnotincome/cost. B9differences tracedcomponentbycomponent. |
| CA22 Net Margin | CA21/(effectivegovtrevenue+otherincome)×100. | Sameperiod/scope/source; no averageofsitepercentages. |
| CA23 Dues—each Party Type | Positivecontractualresiduals fortype,advancesseparate. | B2/B4/B5nativeobligations; “bills−allpayments” notuniversallylender/salarydue. |
| CA24 Total Dues—all Party Types | Sumvalidpayableresiduals withnoduplicatedstaff/party identities. | CA23sum; don'tnetsupplierdebtwithotherpartycredittohideobligation. |
| CA25 Total Salary Paid—All Staff | SameeventdefinitionasCA12 foridenticalscope. | Twoentrypoints mustagree; no additionalexpensebecausecardduplicated. |
| CA26 Bills as % of Net Receipt | Externalbillface/netgovtreceipt×100. | Preserve customcashcoverageratio; notmargin,notcashspendratio. >100allowed; denominator0notgoodperformance. |
| CA27 Active Fixed Deposits | Countinstruments plusfundedprincipalremainingatcutoff; recordonlyseparate. | G01; partialrelease notoriginalface; no futureinterestcapitalisedwithoutsource. |
| CA28 Active Bank Guarantees | Activeexposureasof,count+face/reducedobligation. | G04; notliquidbalance; linkedFDseparateasset. |
| CA29 Active Loans | Distinguishsanctioned/originalamount,drawnandremainingprincipal. | B5/R01; inactivecurrentloanmayhavehistoricalbalance. No“loanamountfallback”inventingdisbursement. |
| CA30 Interest Expense—Accrued | Actualperiodaccrualbyoriginalcontract/source. | B5; notwholefuturescheduleorinterestcashonly. |
| CA31 Other Income Total | Recordedrecognisedotherincomeexcludinginternaltransfers/principal. | SumCA32categories+unclassified; FDinterestsourceonce. |
| CA32 Other Income—each Source | Sameeligiblepopulationrestrictedtothesourceclassification. | Card/detail/totalmatch; currentcategoryrenamecannotmergesame-namedifferentoriginsimproperly. |
| CA33 Material Recent Rates | Latestcomparableitem/unitpurchasebusinessdatewithinexplicitwindow. | Q04/N06; pricecomparisonnotvaluingallstockatthelatestrate. |
| CA34 Concurrent Supplier Aggregate | Supplier→site billed,settled,residual plusindependentadvance. | Displaystatus=payment−bill iflegacycontractretained; positiveadvance/negativedue clearlylabelled andopening/withholdingbridgegiven. |
| CA35 Concurrent Non-Supplier Individual Aggregate | Partytype→individual→site; native salary/loan obligations whenincluded. | No lenderloandrawtreatedasbill; samepersonsalarymaster+partynotdoublesources. |
| CA36 Concurrent Site Supplier Report | Site-selectedsupplieraggregate,asof/windowdeclared. | CA34samefiltermustmatch,notunfilteredsuppliercarddetail. |
| CA37 Concurrent Site Party Report | Site-selectedall-party sourcepositions. | CA35/V41; hiddenmixed-site amountsnotincluded. |
| CA38 Loan Aggregate Report | Originalterms plusactualdraw/principalpaid/outstanding,accrual,cashinterest,prepaid,duedate/refund/closure. | R01/D11; allcomponentsfromsamecontractasof,notmixcurrentschedulewithpastprincipal. |
| CA39 Aggregate All Expense Report | B9mutuallyexclusivecostpopulation; BGcharges andFDloss includedwhereapprovedfamilycoverageclaims“all”. | Existingomittedfamilyvsalreadyincludedcomponent explicitlyidentified; no silentcustomformulaalteration. Supplierpaymentinformationalexcluded. |
| CA40 Site Summary rows | CS01–CS10samebasis/scope pluscompany-onlybridge. | Companyheadline neednot equalrawsitesum if explicitcompany-onlyitems; unexplaineddifference unacceptable. |
| CA41 Embedded Total Party Dues drilldown | ExactlyCA24definition,withsource/cutoff/advance/withholdingbreakdown. | No date-filteredheadline→alltime detail orcurrent-allocation staffshortcut. |

### Example: why “all payments” is not “all cost”

Supplier bill₹1,000, supplier payment₹700, independent subcontract workcash₹100, salaryearned₹80/salarypaid₹40, wallet expense₹20, loanprincipalrepayment₹200, interestaccrued₹10.

- Cash out includes₹700+₹100+₹40+₹20+₹200 plusactualinterestcash ifpaid.
- Source cost includes₹1,000+₹100+₹80+₹20+₹10=₹1,210, assuming these are distinct events.
- Adding bill₹1,000and supplierpayment₹700 as expenses produces false₹700doublecost.
- Ignoring salaryearned because only₹40paid understates earnedcost by₹40.
- A frozen cash-oriented management variant may use salarypaid₹40, but must label and bridge that₹40difference instead ofclaimingidenticalaccruedP&L.

## 6. Budget Planner — separate decisions per actual-basis family

Each row uses **actual till yesterday + actual today** on its defined basis. If manualoverrideexists, override replaces thatbucket; it is not addedtotheautomaticnumber. Originalautomaticactual remainsexplainable. Budget−effectiveactual=remaining; negative meansoverbudget, notclampedzero.

| ID / Budget row | Expected actual definition | Non-negotiable difference from profit |
|---|---|---|
| BU01 Salaries | Datedsalarycashpaid minusdatedcashreversals. | Januaryearned100.01/paid40,Februarypaid60.01 stays40/60.01planning; not100.01/0. |
| BU02 Interest | Existingmanualplanningactual until specificsource automationapproved. | Do not choosecashinterestoraccrual silently; anynewautobasisseparatelynamed. |
| BU03 FD | Manualcash/depositplanningrow; noautomaticsourceinvented. | FDfundingnotordinaryexpense; releasingprincipalnotrevenue. |
| BU04 BG | Existingmanualplanningrow. | BGface,FDlienandactualcharges aredifferent; nosubstitutedsum. |
| BU05 Land | Existingmanualplanningrow. | No landpurchaseassumed fromP2deal orpartyname. |
| BU06 PC | Existingcustommanualcategory preserved byname. | No expansionofabbreviationorfinancialmeaning invented. |
| BU07 Agreement | Existingmanualplanningrow. | Agreementface notassumedpaidcost. |
| BU08 Daily Kharch | Nonsalarydailyexpenses byexpensedate. | Doesnotmeanallcompanyexpense; mirrors/sourcealreadycountedonce. |
| BU09 P2 Amount Sent | Automaticunavailable withoutactualsource-linked outgoingregister. | Grossdealvalue isnotamountsent. Manualplanningnumber doesnotcreatebankmovement. |
| BU10 P2 Commissions | DatedOfficecommissioncost/contras. | Noncashwithholding; don'tequate to actualcashbudgetoutflow. |
| BU11 Each Site row | Existingsite-taggedexpense-entrybasis, datebounded. | OverlapsDailyKharch/companycategories; site rowisnotautomatically fullsiteP&L. |
| BU12 Row totals/variance | Sumofrow'seffectivebuckets; budget−actual. | Sourcebasis label visible; unavailableautoactual≠known0. |
| BU13 Grand planning totals | Rawsum ofplanningrows onlyiflabelledpotentiallyoverlapping. | Nevercallconsolidatedexpense unlessmutuallyexclusivecostcategoriesapproved. |

Examples:

- Auto till-yesterday₹100, manualoverride₹120, today₹10 → effectiveactual₹130, not₹230.
- Todayis1February: Januaryactual stops31January; Februarytill-yesterday0. Today'sFebruarypaymentdoesnotincreaseJanuarybudget.
- SiteAexpense₹50 appearsinDailyKharch₹50andSiteArow₹50. Rawtabletotal₹100isnotactualcompanyspend₹100.

## 7. Embedded reports and source-state views outside named catalogues

These are included because financial work can be undermined through a misleading dashboard/drilldown even when main reportlist iscorrect. They are not newmodules.

| ID / Existing experience | Expected contract | Individual proposal |
|---|---|---|
| EM01 Main Dashboard KPI cards | Billface, actualpaid, receiptgross/net, count andcheckingbacklog eachdeclared. | No allcardamountsumcalledbusinesscost; periodcontrolsthecardsitclaims. |
| EM02 Main Dashboard monthly trend | Same-sourcebill/payment/receiptseriesbyownbusinessmonth. | Crossmonthsettlementlegitimate; no mixingcreateddatewithpaymentdate. |
| EM03 Site Spending chart | EitherB1cashspend orB9recognisedcost, explicitlyone. | Nameanddetailmustmatchesbasis; sourcepaid/consumed/accruednotmerged. |
| EM04 Expense Category chart | Declaredpopulation: daily-onlyorfullcostcomponents. | Categorysum=charttotal; wallet/P2/loan/FDcostnotomittedunderall-costlabel. |
| EM05 Top Parties/Party Distribution | Rankbydeclaredbills/payment/due metric, notambiguousamount. | Sameparty/filtercohort andunknownseparate. |
| EM06 Recent Activity | Latestbusinessactions,notfinancialtotals. | Duplicateauditmirrordoesnotfakeextraactivity; historicaleventlinkretained. |
| EM07 Outstanding Payables screen | B2/B4/B5asofcontractualobligations,sourcefamilybreakdowns. | SameasF11withsamecutoff; overdue,retained,tax,advanceseparate. |
| EM08 Outstanding Receivables screen | B3/B7andexplicitcustomerreceivableevents. | SameasF12; originalmanualentitlementnotsilentlydoublewithgovt/P2nativeentitlement. |
| EM09 Primary Party Ledger | Fullapplicable nativejourney andopening/closingposition. | SamecontractasV38; eachrole'sdirectionexplicit. |
| EM10 Staff Advance list/detail | B4issue,recovery,refund,reversal,outstanding byasof. | No salarycostorbankmovement onnoncashrecovery;overpaymentcreditdistinct. |
| EM11 Salary Home cards | Earnedcost,due,advance,staffcount separatelydefined. | Oldsubtitle“payments made” notvalidifCost-to-Companyshowsgrossaccrual; CTCemployercontributionmeaningseparatelyapproved. |
| EM12 Loan dashboard/detail | B5principal/accrued/cash/prepaid/due/refund/nextdue andhistoricalstatus. | Loanmasterorforecastnotactualcash; zero principalalone≠complete. |
| EM13 FD/BG overview | B6asset,exposure,lien,charges andforecast separate. | FD+BGgrandtotal notliquidasset; instrumentdatesexplicit. |
| EM14 P2 Dashboard/Supplier Summary | B7gross,commission,net,periodcollections,closingpending. | SameP01/P02/P03definitions,notdealdaterestrictiononallreceipts. |
| EM15 Inventory Dashboard/Stock Ledger | B8onhand/transit/usage/stockvalue/thresholdcontrols. | Receipt-derivedquantityneverpresentedasphysicalclosingstock. |
| EM16 Transfer KPI view | B8actualquantitiesbyjourneystate andpairedvalue. | SameT01/T02; partialdeliverynotcompletequantity. |
| EM17 Work Programme progress/material/reconciliation views | B10noBOQ,overlapallowed,storedprogress,materialneedandexecution. | User reconciliationreasonnotphysicalstockadjustment. Manualexecutionidentifiedratherthanunearnedproof. |
| EM18 Equipment/Vehicle cost andfuel detail | Historicalassignment/sourceusage,date,paidcostandmaterialfuelallocation. | Samefuelpurchase/consumptionnotdoubleexpense; currentassignmentdoesnotmovehistoricalcost. |
| EM19 Other Income summary | Nativeincomeclassificationandactualcashseparate. | FDinterestonce,notprincipal/P2gross/loandraw/internaltransfer. |
| EM20 Other Expenses summary | B9mutuallyexclusivecostfamiliesandperiods. | SameD05/E01basisorclearlystatednarrowervariant. |
| EM21 Checking screens | B12controlstateoforiginalsourcesandchangedrecords. | Financialeffectsnotdeletedbecauseunchecked; mirrordoesnotaskoperatorforsecondverificationentry. |
| EM22 Effects & History | Expectedapplicableeffects,existinglinks,missing/duplicate/inconsistent/restricted/unresolved distinction. | No blanketmissing-paymentwarning forunpaidobligation; no auto-certificatefromzeroresidual. |
| EM23 Report Hub/Catalogue | Actualavailableentries,retiredreplacements andcorrectreportname. | Listcountsnotplaceholdermarketingnumbers; same-namevariantsidentifybasis. |
| EM24 CSV/Excel/PDF exports | Sameapprovedreportcontract,sources,cutoff,scope,andfull/pagepopulation. | No standaloneformula,hiddenamounts,zeroedmissingfields orsilentrowlimit; asyncgenerationdoesnotexpandpermissions. |

## 8. Known documentary conflicts and proposed resolutions

These are conflicts in available descriptions/definitions, not a live defect report. No numeric change is authorised by observing a conflict alone.

The proposed business interpretation is specified in the relevant row; there is no fallback instruction to choose whatever number the existing screen happens to show. Where two frozen reports intentionally differ, both definitions and their bridge survive. Where a metric has no source-backed meaning, the proposal explicitly narrows its label or marks the measure unavailable instead of inventing an answer.

| Conflict | Proposed resolution |
|---|---|
| OldWorkProgramme BOQ/15reports vsdedicated rebuilt NOBOQ/10reports | NOBOQ/10currentreportcontracts govern; noBOQcreation/financialEVM revival implied. |
| P2 grosscash story vsnet-settlementamendment | Net₹5,000storygoverns;₹15,000withheldcommission notcash. |
| CurrentStatus source-income/netposition outdatedformula note vsretention/deduction customrules | Preserve explicit latestcustomidentity inCS10; anyfrozenversiondiscrepancylabelled/separatelyapproved, notgenericprofitreplacement. |
| “Cash in Hand” backed bybankbalances | Relabelbankbasis orapproveactualcustodyvariant; nevercallbankbalancephysicalcash. |
| Purchasebills−govtreceipts calledreceivable | Keepasnamedmanagementgap; true sourceentitlementreceivable separatelydefined. |
| “All Payments” inexpenseformula text | Actualcostoperandiseligibleindependentcost,notallsupplier/principalpayments; labelandformulaalignmentneeded. |
| Salaryhistoricalcash vsnewsourceearnedcost | Twoexplicitmeasuresandtimingbridge; frozenformula requiresseparateapprovaltochangebasis. |
| SalaryCTC recalculatedwithcurrentmasterflags | Proposedslip-supportedhistoricalcontributionsandallocation; no automaticnewtax/employerliabilityfrommissingdata. |
| Stockfallback sumsreceivedchallans | Labelreceivedquantityonly,orapproveactualstockbalancecontract; notfakeonhand. |
| Alltime sourcepositions vswindow-only activity | Separateasofclosingandperiodmovement; retainedhistoricalsource includedwhenobligationstillopen. |
| “41 KPIs” placeholderlist vscompletefeatures | Treatmissingavailableinputasexplicitunavailable; noinvented0orverifiedbadge. |

## 9. Approval meaning for this companion

- Each CS/IN/CR/CA/BU/EMentry is independentlydecidable, alongside itsparentnamedreport.
- Approving a numericformula also fixes itsmeaning/date/scope, notjustthealgebra.
- Approving labelclarification doesnotauthorise source mutation ornewfinancialposting.
- Proposedmetricswithunavailableunderlyingfacts remainunavailable; thisplan doesnotinvent a newcapturemodule to manufacturethosefacts.
- Existingoperativefinancialjourneys stayusable whilefuture reportreview proceeds.