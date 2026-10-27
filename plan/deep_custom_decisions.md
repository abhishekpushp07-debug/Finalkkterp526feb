# Custom Formulas — Resolved Recommendations and Exact Difference Bridges

This is the calculation-level refinement of the earlier custom KPI table. Report names and card counts are not the subject of approval; each number's meaning and source consequences are.

**Phase 1 — documentation only.** This document resolves recommendations, not live application results. The approved planning scope does not implement the source-cost Current Status proposal or approve every downstream metric change. The original register IDs remain the separate decision boundaries.

## 1. Authority: preserve custom meaning, not accidental shortcuts

The source contracts for retained invoices, recovered advances, earned loan interest, funded FD releases and explicitly classified govt deductions are later, specific business rules. An older note saying “sum paid amount”, “all active loans” or “gross−retention” does not overrule those rules for an explicitly newer source variant.

Three different decisions must stay separate:

| Decision | Example | What approval allows |
|---|---|---|
| Preserve custom arithmetic | Current Status transfer sent−received; non-bill Total Cost separate from Bills. | Keep those meanings, even if different from a conventional P&L. |
| Correct source interpretation | Actual loan accrued interest instead of projected full schedule; net P2collection instead of grosscash. | Make the approved business fact accurate; do not add a financial transaction to balance a report. |
| Change a metric's meaning | Cash-salary management index becomes earned-salary cost index; purchase-gap becomes true client receivable. | Separate explicit report/field approval and clearly named interpretation; not an invisible migration. |

“Frozen” protects an agreed interface/meaning. It does not certify every old implementation detail. Conversely, “source-correct” is not permission to change every management formula without the report's decision.

## 2. Current Status: one exact recommended target, one labelled comparison

### 2.1 Proposed target for a source-cost interpretation

Keep the existing ten-field structure and custom transfer sign. For new payroll sources, salary cost uses earned gross at original allocation/date; legacy sources without a supported earned-cost contract remain separately labelled legacy-basis amounts. This is an explicit proposal for the source-cost interpretation, not a claim that the old cash-oriented version already does it.

```
B  = external source bill cost
N  = independent non-supplier cost not already owned by another component
H  = daily expense + earned payroll cost + wallet expense
     + Office P2commission + BGcharges + permanent govt deduction expense

Non-bill Total Cost = N + H
Total Expense      = B + N + H
Recognised Income  = source-recognised govt income + recognised other income
Transfer Net       = sending allocation credit − receiving allocation debit
Current Status     = Recognised Income + Transfer Net − Total Expense
```

Source-recognised govt income means default gross−deferredretention, plus recognition on deferred collections, while explicitly earned retention stays earned at origin. Recoverable deductions are not permanent expense. The display must still show original gross and actual net cash separately.

**Explicit non-additions:** loan interest and FD principal loss do not silently enter H if the established Current Status field set excludes them. They appear in the CurrentStatus→company-profit bridge, or become separately approved additional components. Employer CTC does not replace payroll gross unless that metric change is separately approved.

### 2.2 Cash-oriented historical comparison

If the existing cash-salary management version is retained, it substitutes actual salarycash for earned salarycost. Historical source allocations still remain original. It must be named as that basis and must not claim identical source-cost profit.

The proposal does **not** offer an arbitrary run-time switch that can make every number convenient. Each report version has one fixed meaning. A user may approve the source-cost interpretation without approving a rewrite of the frozen comparison view.

### 2.3 Exact bridge using the company illustration

| Measure | Amount | Why |
|---|---:|---|
| Current Status, cash-salary comparison | 632 | Uses salarycash40; excludes companyinterest8/FDloss1. |
| Add earned-but-unpaid salary cost | −60 | Earned100−paid40. |
| Current Status, proposed source-cost interpretation | **572** | Same structure; earned payroll100. |
| Accrued loan interest outside Part-B | −8 | Company financing cost. |
| Recognised FD principal loss outside Part-B | −1 | Actualsource loss, not principalwithdrawal. |
| Full source net contribution | **563** | Recognisedrevenue952−fullcost389. |

Zero unexplained residual. No supplier cash is subtracted again. No loan principal, FD principal or internal transfer is inserted as cost.

## 3. Gross profit is not one universal number

Two currently documented business meanings must not silently share one unspecified headline:

### Source gross contribution

`Recognised govt revenue − all eligible non-interest source costs.`

Company illustration:900−381=**519**. This includes Office overhead when the report is company-wide; otherincome52 and loaninterest8 explain net563.

### Custom field gross profit, Office-cost excluded

`Effective/recognised govt revenue for declared scope − field externalbills − field independentcost − field OtherCost − separately included companyinterest − genuinely unallocated salary not already included.`

On the source-cost version of the illustration:

- Revenue900.
- Fieldbill200.
- Fieldothercost160 = earnedpayroll100+daily20+wallet10+govtdeductions30.
- Companyinterest8.
- Fieldgross=900−200−160−8=**532**.

Difference from sourcegross519 is **Office non-interest overhead21 minus interest8 =13**. Officeoverhead21 is P2commission15+BG5+FDloss1. Netprofit bridge is532+otherincome52−Officeoverhead21=563; interest must not be subtracted again because this fieldgross formula already included it.

**Recommended presentation:** retain distinct “Field Gross Profit” and “Source Gross Contribution” basis names where both exist. Do not call both “Gross Profit” without revealing their component selection. Existing Office-revenue scope asymmetry is an explicit metric decision, not silently fixed through an expense change.

## 4. Company Insights: exact resolved decision for every indicator

The earlier formula book remains evidence of the old custom definition. The proposed result below is the explicit recommendation; a “legacy comparison” is labelled, not presented as equally authoritative current financial truth.

| ID | Recommended business meaning and exact inputs | Numeric/error boundary the report must explain |
|---|---|---|
| IN01 Revenue | Preserve gross-govt+recognised-other-income as **gross-based management revenue** for this frozenindicator. Originalgross events only; no settlementmirror gross duplication. | Illustration1,000+52=1,052, not source-recognised952. Retention100 explainsdifference. |
| IN02 Expenditure | Exactly the approved CurrentStatus TotalExpense version, not independentlyrecomputed. Source-costproposal380; cash-salarycomparison320. | Addingloaninterest8/FDloss1wouldmake389 and is a separatelynamedcompanycostmeasure. |
| IN03 Net Position | Exactly CurrentStatus includingrecognition/retentionandtransferadjustments. | Proposed572 vs grossrevenue1,052−expense380=672; deferredretention100 explainsgap. Do not imply plainRevenue−Expense. |
| IN04 Payables | Recommended current **bill supplier liability**, afterwithholdingandallocatedsettlements, separatedcurrent/held. Othernativepayablesremaininfullcompanypayablesreport, not silentlyaddedtothisbill-onlyindicator. | RetainedexampleFebruarytotal100/current0/held100; notbillface1,000or120includingtax. |
| IN05 Receivables-labelled gap | Preserve documentedB−govtgrossasmanagementpurchase-fundinggap; proposedlabel/basisclarification, notautomaticlegalreceivablecreation. | Illustration200−1,000=−800; itdoesnotmeanclienthasan₹800advanceornegative receivable. Actualsourceclaimsseparate. |
| IN06 Cash in Hand | Recommended “Bank balance—existing scope” explanation: actualeligiblebankposition, notphysicalcash. Dateiscurrent/asofaccountcutoff, notbilldatewindow. | Bankbalance100+cashcustody20areseparatestores; thisbank-onlyindicator100cannotclaimphysicalcash120. |
| IN07 Bills Count | Distincteligibleexternalbillorigins inbilldatewindow; correctedversionsnotextrasources;allfinanciallyeffectivecheckingstates. | Onebillwiththreeitems=count1; internaltransferbillnotexternalbill2. |
| IN08 Payments Count | Distincteconomicpaymentevents in theindicator's declaredpaymentregisterscope; allocation/mirrorrowsnotextra. | Onepaymenttwoallocations=count1. Wideninglegacyregistertoallnativecashrequiresclearcoveragelabel. |
| IN09 Average Bill | Sumeligiblebillface/IN07count, bothsamepopulation. | Bill100+300,count2→200; missingfacepreventscompleteaverage,notface0. |
| IN10 Collection Efficiency-labelled ratio | Preservegrossgovtreceipts/externalbillface×100 ascustomfundingcoverage. | Illustration1000/200×100=500%; notinvalidbyitselfandnotinvoicecollectionefficiency500%. No100%cap. |
| IN11 Cost Ratio | IN02/IN01×100 usingexactapprovedversions. | Proposed380/1052×100; not389/952unlessmetricseparatelychanged. Denominator0=non-comparable. |
| IN12 Transfer Net | Sumapprovedsendingcredits−receivingdebits, samecutoff/scopeasCurrentStatus. | A+30/B−30/company0. SelectedA30notcompanyprofit30. |
| IN13 Other Costs | Exactly CurrentStatusH; namedbreakdownandhistoricalallocation. | Proposed180 vs cash-salary120. Bill“othercharge”doesnotbelonghereagain. |
| IN14 Active Sites | Distinctauthorisedactive-sitemastersinCurrentStatusscope; Officeinclusionexplicit. | Sitehasnoactivitybutactive→stillactivecount; nohidden-sitecount. |
| IN15 Inactive Sites | Distinctauthorisedmasterswhoseactualstatusisinactive; not“allnotactive”unlessstatuscontractso defines. | Historicalinactive-sitepayablesstayelsewhere;countfilterdoesnotdeletefinancialhistory. |
| IN16 Parties | Distinctpartyidentitiesineligiblemasterpopulation. | Staffmasteraliasnotanotherpartyidentity; samenamecouldbetwodistinctparties. |
| IN17 Challans | Recommendedoperationalall-statuscountwithconverted/unbilledpartition. Frozenunbilled-onlycountkeepsitsownlabelratherthanbeingusedasconversiondenominator. | Tenchallans,sixconverted→total10/unbilled4. Acount4cannotbetotalforrate6/4. |
| IN18 Pending Challans | Recommendedpositiveunbilledresidualdocumentcount; approvalpendingseparate. | Onepartiallybilledchallan10units/billed6remainsunbilled4 andcount1. Rejectedproposalnotautomaticallypayable. |
| IN19 Unchecked Bills | Currentapplicablebillreviewbacklog, notselectedperiodfinancialabsence. | Checkedbillamountedited→onebillneedingrecheck,notsecondbill. |
| IN20 Unchecked Expenses | Currentapplicableexpense-reviewbacklog indeclaredsourcefamilycoverage. | Nativeexpensepluspaymentmirrorstillonecostreviewowner; actualspentcashnotremoved. |
| IN21 Days Since Activity | Dayssince latesteligiblebill/paymentbusinessdate,cutoffexplicit. | Norelevantactivity=unavailable; notinfiniteor0“activetoday”. Futuremisdatedsourceflagseparately. |
| IN22 Average Payment Days | Unweightedmeanofactualmatchedinvoice-paymentallocationpair lags, with advance-before-billpairs separatelyidentified. Amountweightedalternative notsilent. | ₹100paidday1/₹900paidday10:unweighted5.5days,weighted9.1days; labelsdecidewhichmetric. |
| IN23 Bills/Month | Eligiblebillcount/max(1,inclusivewindowdays/30), preservingtheapproximate-monthcustomrule. |20bills/60days=10perapproxmonth. Calendar-monthaverageisanewmeaning. |
| IN24 Payments/Month | IN08/max(1,inclusivewindowdays/30), samepopulationascount. | No countofpaymentallocationlinesinflatevelocity. |
| IN25 Expense/Month | ApprovedIN02expenditure/max(1,inclusivewindowdays/30). | Notdaily-expense-onlynumeratorwhenheadlineclaimsCurrentStatusexpenditure. |
| IN26 Top Outstanding Party | Largestpositivebill-supplierliabilityafteropening/withholding/allocations,scopeexplicit. | PartyAface1000/paid950due50;Bface600/paid100due500→B,notA. |
| IN27 Top Site Expenditure | Preservehistoricalbillface+dailyexpensemeasurewithtwo-componentcoverage, not fullsourcecost. | IllustrationSiteA220; fullsourcecostSiteAisadifferentmetric. |
| IN28 Stock Items | Distincteligibleitemidentitiesacrossstockpositions. | Oneiteminthreestages/twositesstill1item,possibly6positions. |
| IN29 Low Stock | Countconfiguredpositionswithusableqtystrictlybelowtheirmin;exactcomparisonshown. | Qty10/min10notbelow;minimumunknownnot“healthy”. |
| IN30 Conversion Rate | Fullyconvertedeligiblechallans/alldocumentsinthesameorigincohort×100; partialsseparate. |6of10=60%,not6/4=150%. Cancelled/non-convertiblepopulationexcludedwithreason. |
| IN31 Retention Money | Recommendedclientretentionpositionthroughcutoff; earnedreceivableanddeferredclaimshownseparately. | Original100/released40→remaining60; originheld100notcurrentretention60. Supplierretentionpayableexcluded. |
| IN32 BG Amount | Actualguaranteeexposureoutstandingasofcutoff,notFDcollateralorfees. | BG500/FD100/lien60indicator500; sourcecancellation/reductionnotcash. |
| IN33 Advance Balance | Recommendedunappliedsupplieradvanceposition:opening+cashissued−applied−refunded±contras. | Advance200/applied150→50, not originalopening200. Staffadvanceisaseparatefamily. |
| IN34 Security Deposit | Source-supportedrefundabledepositbalancewithpaid/helddirection; no source→unavailable. | FDlien100alreadyencumbersFDasset; do notcountitasanotherdepositasset100unlessdifferentactualdeposit. |
| IN35 Overdue Bills | Countbillswithpositivecontractuallydue-nowresidual anddue date<cutoff;dateunavailableseparate. | Fullyheldretention100/current0notordinaryoverduebill100withoutrelease/terms. |
| IN36 Interest Accrued | Actualearnedloaninterestinexplicitwindow/cutoffpercontractandsite; current/closedloanirrelevanttohistoricaleligibility. | January31remains31afterFebruaryclosure;prepaid69notcost. |
| IN37 Overdue Amount | SumexactoverdueresidualsfromIN35population. | Countandamountuseidenticalinclusion; notwholefaceofpartiallypaidbill. |
| IN38 Cash Burn-labelled run rate | Preserveexpenditure-basedlegacyarithmeticas**expenditure run rate**, denominatorcompany-activeapproxmonthsverifiedagainstsourcehistory. Truecashburnwouldbesparateactualcashmetric. | FDfunding100notCurrentStatusexpense100; namecannotimplyactualcash. |
| IN39 Highest Category | Largestcategoryamongdeclarednon-salarydailyexpensepopulation, signedcorrectionsretained. | ₹100original−₹80correction=20, notlargest100afterdroppingcontra. |
| IN40 Category Count | Distinctcategoriesintheexactexpensepopulation;blankasuncategorised. | No expensesmissingfromamountbecausecategoryblank; countdistinct,notrows. |
| IN41 MoM Revenue-labelled change | Preservebilled-valuecurrentmonthvspreviousmonthcomparisonwithaccuratebasislabel; notgovtrevenuemeasure. | Prior100/current150→+50%;prior0/current150→non-comparable/newactivity,not0%normalgrowth. Partialmonthcomparisonexplicit. |

## 5. S10A: the crucial closing-balance bridge

The existing45-fieldreport'speriodtotalsandcumulativepositionsmustnotbeconflated. TheseequationsapplytothealreadylistedCRfields:

```
Period bill/payment difference = CR01 − CR03
Closing bill supplier liability
  = opening bill supplier liability
  + period invoice face
  − period supplier tax withholding
  − period allocated settlements
  ± supported liability adjustments
```

CR03allpaymentsmayincludeunallocatedadvances orothernativepurposes. Therefore itisnotnecessarilyequaltoallocatedsettlementsintheclosingequation.

### Example1: advance before the window

Januaryactualadvance200,unapplied200. Februarybill1000/withholding20/retention100; JanuaryadvanceappliedFebruary200; Februarynewcash300.

- FebruaryCR01=1000; Februarypaymentcash300; rawperioddifference700.
- Februarysupplierliability=1000−20−200−300=480.
- Retentionheld100; payable-now380.
- Difference700−480=220, exactly prior-periodadvanceapplication200+withholding20.
- Applyingadvance200createsnoFebruarybankoutflow200.

### Example2: closing balance already existed

Opening supplierliability500; periodnewbills1000; withholding20; actualallocatedsettlements300 → closing1180. Periodbill−payment700cannotbecalledclosing1180. Difference480=opening500−withholding20.

### Exact per-section identities

- CR10base+CR11labour+CR12transport+CR13other+CR14GST−CR15discount=CR16face, only ifcomponentdefinitionshavenotdouble-nettedline discount.
- CR16=CR01andCR17=CR02whentheysharethebillpopulation.
- SumallpartyCR20=CR01; sumallpartyCR21=CR03onlyifbothincludeexactlythesameeligiblepaymentfamily,withunlinked/unclassifiedcomponentexplicit.
- SumallsiteCR25=CR01; sumallsiteCR26=CR03withunallocatedpaymentcontext; hidingOfficecannotleavecompanytotalunchangedwhencalledfilteredtotal.
- MonthlyCR30/31/32sumtoCR01/03/05overidenticalwindow.
- CR39categorytotalssumCR41, andCR41=CR05. Missingcategorynotdropped.
- CR34/35cumulativefieldsrequireallhistorythroughcutoff; theymustnotreuseperiod-onlyCR01/03.
- CR43stockquantitymuststateonhandvsreceipt-derivedquantity. Avisible“source”fieldCR45doesnotmakeanincorrect“onhand”labelsafe.

**Top-N:** party/itemrankingtablesprovideall-filteredtotal,shownsubtotalandremainingamount. Theotheramountmustnotincludehidden-sitescope. Fullfilteredtotalsarenottruncatedtothefirst50rows.

## 6. Company Analysis cards: dependency and double-count barriers

| Card family | Exact required dependency | Barrier |
|---|---|---|
| Gross/netreceipt/deductions | Originalgovtcontractandsettlementclassification. | Laterrefundnotanothergrossreceipt; sourceexplicitearnedretentionnotdeferredagain. |
| Other Cost to Company | Sitesourcecostcomponents + separatelyidentifiedcompanyinterest/unallocatedsalary/recognisedFDloss ifapprovedcompletecostversion. | Neithercompany-onlycomponentnorallocatedsharecanappeartwice. |
| Total Expense | Externalbills+eligibleindependentcost+completeOtherCost. | “AllPayments”isnotthisoperand. Supplierpaymentsettlementnotexpenseagain. |
| FieldGross/NetProfit | Section3exactformulas,sourcecostversionnamed. | Interestalreadyinfieldgrossnotdeductedagaininitsnetbridge. |
| Dues byType/AllDues | Nativeobligationrelationshipswithnoentityaliasduplication. | Lenderdraw≠bill; staffadvance≠salarycost; negativeassetsnotcancelunrelateddebts. |
| ConcurrentSupplier | PositiveAdvance/negativeDue signpreservedwithexplicitdefinition `settlements−supplierentitlement`, openingandwithholdingbridge. | Legacy`paid−grossbilled`notmislabelledtruepositionwhenwithholdingexists. |
| ConcurrentParty/Site | Samecutoffandcontractasparent,filteredatoriginalallocation. | Sidepanelmaynotloadunfilteredcompanytotals. |
| LoanAggregate | Sourceprincipal+actualaccrual+poolsettlementidentities. | Currentactive-onlyloansnotallowedforhistoricalperiodcost. |
| AggregateAllExpense | ExactE01familycoverageandnonoverlap,includingnewlyapprovedFDloss/BGcost. | Ifoldversionomitsafamily,itcannotclaimcompleteall-expensewithoutanexplicitversion/basischange. |

## 7. Budget and manual amounts: reconciliation without overwriting the operator

Eachautomaticcategoryshowsitsactualbasis. Sourceactualandmanualplanningoverrideareseparatefacts.

```
Effective till-yesterday = override if explicitly present, otherwise auto
Effective today         = override if explicitly present, otherwise auto
Planning actual         = effective till-yesterday + effective today
Source actual           = auto till-yesterday + auto today
Override difference     = planning actual − source actual
Planning remaining      = budget − planning actual
```

An explicitmanualoverride0isreal0,not“missingoverride”. Unavailableautoactualisnot0. Amanualplanningamountmustnotcreatebank/cost/receivableentriesandmustnotbequietlyoverwrittenonreportread.

Sourcebasisbycategorystaysspecific: salarycash,noncashP2commission,DailyKharchrecords,siterowswithknownoverlap; P2AmountSenthasnoautomaticgross-deal substitution. ManualFD/interest/land/PC/agreementcategoriesarenotretroactivelyauto-filledbyguessingtheme.

## 8. Metric approval record must state the actual change

For any of the175reports orcustomfields, avalidproposal names:

1. Olddeclaredmeaning.
2. Applicablelatercustomsourcecontract.
3. Recommendednewmeaningorlabel, nottwoambiguousalternatives.
4. Exactsource/componentsremovedoradded.
5. Expectedexampledifferenceandwhatstaysunchanged.
6. Whetherthisissourceinterpretationcorrection, metricmeaningchange, orpresentationclarification.

“Makeallreportstotalsmatch”, “usecanonicalformula”, “fixP&L” and “improvereconciliation” alone arenotapprovedcalculationcontracts.

## 9. Fully specified site-to-company bridge

This expands the Event Book illustration, not a second set of inputs. Eligible independent cost N=0; all three sites are authorised and within the comparison population. Salary cash is A24/B16 while earned salary is A60/B40. Source contribution excludes internal management allocation; Current Status includes it with the protected sign convention.

| Measure | Site A | Site B | Office | Company |
|---|---:|---:|---:|---:|
| Govt recognised revenue | 900 | 0 | 0 | 900 |
| Recognised other income incl. FD interest | 0 | 0 | 52 | 52 |
| External bill cost | 200 | 0 | 0 | 200 |
| Cash-salary Part-B Other Cost | 84 | 16 | 20 | 120 |
| Earned-source Part-B Other Cost | 120 | 40 | 20 | 180 |
| Earned-source Part-B Total Expense | 320 | 40 | 20 | 380 |
| Internal management transfer net | 30 | −30 | 0 | 0 |
| Historical cash-salary Current Status | 646 | −46 | 32 | 632 |
| Proposed earned-source Current Status | 610 | −70 | 32 | 572 |
| Additional accrued interest outside Part-B | 0 | 0 | 8 | 8 |
| Additional FD loss outside Part-B | 0 | 0 | 1 | 1 |
| Complete recognised source cost | 320 | 40 | 29 | 389 |
| Source net contribution, no internal allocation | 580 | −40 | 23 | 563 |

SiteA Other Cost120=salary60+daily20+wallet10+permanent govt deductions30. Office Part-B20=P2commission15+BGcharge5. Company Other Cost for the **proposed complete** CA17/CA18 interpretation is189=180+interest8+FDloss1; external bills200 produce CA18=389. This is not CS05=180 or CS06=380. If the frozen Company Analysis version excludes FD loss, retain that named version and bridge its1 difference; do not pretend it is already the complete version.

SiteA source net580 versus Current Status610 differs by its transfercredit30; SiteB source net−40 versus status−70 differs by transferdebit30. Office source net23 versus status32 differs by excluded costs9. Internal amounts cancel only across the full paired company population; the9 remains a real component difference.

### Explicit contested-field decisions

| Stable IDs | Recommended decision | What remains protected |
|---|---|---|
| CS03, CS05, CS06, CS10, IN02, IN03, IN13 | Proposed named earned-source variant uses supported gross payroll at its original earning period; keep separately labelled cash-salary comparison | Transfer signs, non-bill Total Cost, Office scope and historical allocation; no silent retrofit of unsupported legacy payroll |
| CS07, CS08, CS09, CS12 | Keep original govt gross, original net cash, source-recognised other income and original/remaining retention separately | Collection of already-earned retention is not new revenue; later settlement does not become a new original gross receipt |
| IN01, IN05, IN10, IN27, IN38, IN41 | Preserve their documented management arithmetic; clarify gross-revenue, purchase-funding-gap, funding-coverage, two-component expense, expenditure-run-rate and billed-value-change bases | No replacement with statutory profit, legal receivables or generic cashburn |
| IN04, IN26, IN33 | Bill-only supplier liability, largest positive bill-supplier liability, and actual unapplied supplier advance respectively | Native staff/loan obligations remain distinct in complete liability reports; no automatic application of an advance |
| IN17, IN18, IN30 | All eligible operational challans; positive unbilled residual; fully converted cohort/all convertible cohort | Partial conversion and approval-pending are not interchangeable; no denominator excluding converted rows |
| CR09, CR22, CR36 | Preserve raw period/cumulative bill-payment differences with their labels and exact obligation bridges | Opening, withholding and prior-period advance applications cannot be hidden in a balancing number |
| CR43, CR45 | Recommend actual carrying-stock quantity with cutoff and coverage; retained receipt-derived version must say received quantity | No report-local stock adjustment or invented historical inventory |
| CA12, CA25 | Remain actual salary paid40 in the illustration | They do not change to earned100 merely because CA17 source-cost payroll uses100 |
| CA17, CA18, CA21, CA39 | Explicit complete-source recommendation includes source-supported interest and FD loss once; named older scope receives a bridge | No principal, deposits, advance disbursement or supplier payment becomes another expense |
| CA19, CA20 | Field Gross532 and effective-government-revenue denominator900 in the illustration | Office-cost exclusion and the existing revenue-scope asymmetry; accruedinterest8 is already deducted |
| CA21, CA22 | Complete net563 and recognised-total-revenue denominator952 in the illustration | Field Gross→net subtracts Office21 and adds otherincome52, not interest again |
| BU01–BU13 | Keep each row's source/manual basis and show source/planning/override separately | Cash salary, noncash commission, manual-only categories and overlapping site rows do not become one consolidated expense |

All other individual recommendations remain as stated in the180-entry register and the41 resolved Insights rows. This table resolves cross-document ambiguity; it does not merge their approval IDs.

## 10. Exact budget bucket dates and unknowns

For selected month M and the configured company business date Today, the automatic till-yesterday interval is `[month_start, min(month_end, Today−1day)]`; it is empty if the endpoint precedes the start. Automatic today includes only events dated Today when Today falls in M. Past-month actuals stop at month-end; future-month actuals are empty, not future forecast payments. A report with an expressly historical calculation date uses that declared cutoff, not silently the browser date.

Source actual=automatic till-yesterday+automatic today only when the category's automatic source is supported. For manual-only or unsupported categories, source actual and override difference stay **unavailable**, not numerical0; a complete manual planning amount can still be shown independently. An explicit manual0 replaces its bucket; an absent override does not. The planned remainder can be negative and means overbudget. No planning bucket creates an economic event.