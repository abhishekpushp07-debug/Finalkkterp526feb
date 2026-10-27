# Report Calculation Sheets — Individual Approval Register, Detailed Revision

This document replaces the earlier short catalogue rows as the calculation-level specification. The catalogue remains a navigation index, not evidence of logical completeness.

**Phase 1 deliverable — calculation planning only.** The 175 unique IDs below are individual proposed contracts, not 175 approved application changes. F07 Profitability Analysis completes the omitted existing catalogue entry; retired F08 remains excluded. No report has been run or live result certified during this document review.

## How to read a calculation sheet

Each row below fixes its **population and row meaning**, **returned quantities/formula**, **boundary behaviour**, and **proposed completion**. The worked source statements in the Event-Level Decision Book define the money/quantity consequences, including zero-effect events. No report may invent an adjustment to meet another report's number.

Common notation:

- **Window:** selected inclusive business-date interval.
- **Cutoff:** all valid opening and signed effective events through the stated date.
- **Face:** original bill grand total after valid face corrections; header components are already included.
- **Current due / held / tax:** separate balances defined in the retained-invoice contract, not three names for gross minus cash.
- **Cash:** unique actual movement events, with native source mirrors counted once.
- **Cost:** recognised, non-overlapping source costs, with loan principal/FD funding/advances/internal transfers excluded.
- **Complete filtered total:** all authorised eligible rows, not current page or topN.

Every sheet inherits these fixed rules: no hidden-site amount in total; opening once; original allocation; negative corrections retained; export uses the same population and formula; unknown is not0; a calculated percentage is recomputed from its numerator/denominator, not averaged from child percentages. Each report ID remains an independent approval decision.

## A. Quick reports — 26 sheets

| Report | Population, grain and exact returned quantities | Date/boundary and worked expectation | Proposed completion |
|---|---|---|---|
| **Q01 Supplier Due Summary** | One supplier×site obligation row. Columns: opening supplier liability; invoice face; withholding; allocated settlements; closing current due; held retention; total supplier liability; unapplied advance; optional signed net. Total supplier liability=current due+held, not face−all party cash. | Cutoff includes older bills and only settlements effective by cutoff. Retained-invoice example February: current0/held100/supplier100/tax20, not supplier120 or0. | Separate advance/tax/held/current detail; allocated payment list explains closing; inactive supplier with debt remains visible. |
| **Q02 Supplier Transactions** | One effective liability, allocation, release, remittance or reversal event; separate running supplier liability, held and tax columns. Invoice increases supplier G−W; allocation decreases P; release changes current/held only. | Opening strictly before start. January closing supplier780 carries into February; March release40 keeps total liability100 while current rises40. | Show noncash classification events without calling them payments; stable chronological running balances despite reverse display order. |
| **Q03 Supplier Item Spend** | One supplier×item×unit. Quantity=sum qualifying external purchase lines; base amount=sum line value after recorded line discounts; weighted unit rate=base/compatible qty. Header freight/tax/discount shown in separate reconciliation. | Bill-date window; genuine unbilled receipts shown outside purchase-cost subtotal. Material800/service100/headernet100 yields invoice1000, not inventory1000 by assumption. | Item subtotal plus separately allocated/unallocated header components equals bills; no double challan/bill purchase. |
| **Q04 Supplier Rate Compare** | One item×unit×rate-basis with supplier observations: min, max, latest, weighted average; latest by source business date, deterministic source tie. Rate comparison excludes incomparable tax/landed conventions. | A10units@100/B1unit@200 gives weighted rate1200/11, not150. A free valid zero-price purchase differs from missing rate. | Source bill/date/quantity visible; no “cheapest” conclusion across different units/specifications. |
| **Q05 Supplier Unchecked List** | One eligible source document, with type, latest checking state, original amount, revision and age since applicable review request. Document counts by type, amounts by meaning. | Current backlog or explicitly selected-created window; converted challan may remain history but is not another financial bill to count as spend. | Recheck reason/source link; no scalar expense sum adding challan+bill+payment for one journey. |
| **Q06 Site Money Snapshot** | One site with separate window bill cost, earned costs, cash paid, cash received, closing supplier/staff/loan liabilities and receivables. Cost and cash are adjacent, not summed. | Salary100.01 earnedJanuary/cash40 means cost100.01 and cash40; due60.01 carried. Site cash is attributed flow unless opening custody allocation exists. | Source family bridge and explicit “site movements” label; current assignment must not rewrite old site. |
| **Q07 Site Cost Split** | One site×exclusive cost component: external bills, independent non-supplier cost, daily, salary, wallet, P2Office, BG, govt permanent deductions, FDloss, interest. Total=sum included components once. | Recognition window per source. Fuel purchase1000/use500 produces purchase cost1000 and analytic use500, not total1500. | Component-source list and source-basis label; exclusions explain why salary payout/principal are not new cost. |
| **Q08 Site Material Summary** | Item×unit×site: opening qty/value; inward; received transfer; consumed; dispatched; returned; adjustments; closing. Current, transit and disputed are separate states. | Transfer example source50/destination15/transit5; company70remaining, consumption30. | Opening+signed movements=closing for qty and value; no incompatible-unit grand quantity. |
| **Q09 Site Due Snapshot** | Site×obligation family. Supplier current/held, employee entitlement due, loan principal/accrued due, earned client receivables and deferred claims are separate columns. | Cutoff and source allocation. Loan principal0/prepaid61.50 is asset61.50, not negative loan payable netted against another site's due. | Per-family subtotals and source detail; do not combine receivable/payable into one unexplained status. |
| **Q10 Site Unchecked Control** | Site×source type×checking state, distinct source count, value on that source's own financial basis, oldest request date. | All-time backlog vs window-created population explicit. Unchecked actualbankpayment still moves bank. | Every bucket opens its exact source queue; no mastersite change moves old review responsibility without declared policy. |
| **Q11 Party Summary** | One party relationship with supplier liability/advance, employee salary/advance, lender principal/interest/prepaid or P2pending as applicable. Same person can have several distinct relationships. | Cutoff; matched staff-master alias does not duplicate salary. Employee due20/advance30 gives net−10 but both gross balances remain visible. | Native-source positions, not universal bills−payments; direction “we owe/owed to us” explicit. |
| **Q12 Party Transactions** | One dated event across allowed native relationships, with cash and obligation effects in separate columns. Opening and running balance per relationship. | Salary recovery20 has no cash and cancels out of combined employee net; tax remittance is not supplier cash settlement. | Relationship grouping and source ownership; no false continuous running balance across unrelated loan and supplier obligations. |
| **Q13 Staff Salary & Advance** | Staff×site: earned gross, entitlement before recovery, recovery, salary payout, salary due, advance issue/refund, outstanding advance, combined net. Formula: due−advance=combined net. | Recovery reversal example due0→20, advance10→30, bank890 unchanged, net−10 unchanged. | Recovery and refund histories independently visible; no double recovery deduction or expense. |
| **Q14 Labour/Subcontract Summary** | Contractor×site: certified/source bill face, original cost, withholding, retention released/held, allocated cash, current due and advance. Independent cash-only work shown separately when source permits it. | Work completion evidence is not payment evidence. G1000/W20/R100 produces initial current880, not1000. | Separate measured work, bill, cash and residual; no implied attendance/productivity from rupees. |
| **Q15 Lender & Interest** | Loan/lender with opening principal, draws, principal repayment, closing principal, accrued, earned-covered, due-unpaid, accrued-not-due, prepaid and cash interest. | Loan example January accrued31/prepaid69, February accrued7.50/refund61.50; closed today retains past figures. | Principal and interest pools separated; contractual date conventions and refunds visible. |
| **Q16 Company Money Summary** | Company balance blocks: bank/cash custody, supplier/staff/loan obligations, recoverable assets, funded deposits, restricted collateral, guarantee exposure, window cost/revenue. | BG500+FD100 means exposure500 and asset100, not liquidmoney600. | No grand addition of unlike stock/flow/exposure numbers; every block has its own asof/window and source list. |
| **Q17 Simple Gross Profit** | Source recognised revenue less external billed cost, eligible independent cost and non-interest overhead on declared scope. Other income/loan interest excluded from this exact gross definition unless its separately approved variant says otherwise. | Company illustration: govt900−non-interest costs381=519. Net563 adds otherincome52 and subtracts interest8. | Named operands and Office policy; no automatic equality to field-gross or Current Status. |
| **Q18 Simple Net Profit** | Recognised govt revenue+recognised other income−all exclusive recognised costs including interest/FDloss. | Company illustration952−389=563; net cash738 differs by explicit175bridge, not a bug by itself. | Complete source-contribution bridge; no cash receipt from principal masquerades as revenue. |
| **Q19 Where Money Went** | Unique actual external cash payments by destination purpose: supplier settlement, salary, advance, principal, deposit, operating cost, charges. Internal custody transfers outside external-payment total. | FDfund100 is cash out100/investment, not expense100; walletfund1000 not another spend when wallet later spends200. | Cash purpose and cost classification separate; actual total matches cashflow debit sides. |
| **Q20 Cashflow Simple** | Per custody account and consolidated: opening, external in, external out, internal in/out, closing; net external=in−out. | Company illustration in966/out228/net738; internal transfer30 has cash0. | Eliminate paired internal transfers only at appropriate consolidated scope; no exclusion of genuine transfer fees. |
| **Q21 Detailed Company Analysis** | Individual Current Status/Company Analysis cards retain their declared formula contracts. Site totals plus explicit company-only components explain company total. | Illustration Current Status632 versus source net563; salary60/interest8/FDloss1 explain69. | Formula-by-formula approval; no scalar “all costs” patch that hides deliberate definitions. |
| **Q22 Payment Summary** | Actual outgoing cash register by native source; gross payments, actual refunds/reversals and net outflow separate. Allocation-only events excluded. | Supplier journey payments980 and taxremittance20 can be grouped separately while bankout1000. Recovery20 is not salarypayment20. | Native/mirror once; declared inclusion of tax/deposit/loan payments; count one business payment, not its splits. |
| **Q23 Payments by Bank** | Bank×channel×purpose: sum actual outgoing amounts and cash refunds; account is settlement identity, channel describes method. | UPI3000fromBankB belongs B and UPI; cash payment is outside bank subtotal. | Account-specific opening/debit/credit drilldown; no first-bank fallback. |
| **Q24 Payments by Party Type** | Actual outgoing source events grouped by declared party classification; unlinked recipient separate. Component allocations do not multiply payment amount. | Salary and loan mirrors cannot appear both under staff/lender and generalpayment. | Sum groups+unclassified=Q22same scope; historical classification changes identified. |
| **Q25 Due vs Paid** | Origin cohort and settlement cutoff separate. Original entitlement, opening residual, linked cash/advance applications, noncash changes, final residual. | January supplier bill1000, withholding20, settlement200 gives liability780—not800—and period payment200. | Choose bill/loan/staff/P2 family before formula; never compare currentperiodbills with all unlinked payments. |
| **Q26 Recent Payments** | Latest distinct actual payment events by business date with stable tie; source/count/amount within displayed subset. | Most recent10 of100payments must not claim company amount from10. | Show recent subset amount/count and full-filtered amount/count separately; source link identifies corrections. |

## B. Comprehensive finance — 11 sheets; retired F08 is not revived

| Report | Exact quantities and formula | Important boundary/example | Proposed completion |
|---|---|---|---|
| **F01 Financial Summary Dashboard** | Separate statement blocks: recognised R/C/profit; actual external cash; asof liabilities/assets; customstatus. Every child metric names its source basis and date population. | Illustration revenue952/cost389/profit563/cashnet738; neither number is forced equal. | Add explanatory bridges, not a single all-purpose “financial total”. |
| **F02 Bills Analysis** | Bill×type/site/party: face, base, charge/tax/discount components, due splits and source count. External vs internal bills separate. Meanface=sumface/counteligiblebills. | Partial payment changes due, not billedface/cost. Later retention release changes maturity, not billedvalue. | A billface decomposition plus settlement panel; grouping rows sum complete population. |
| **F03 Payments Analysis** | Unique actual payments by method/bank/purpose/date. Grosspaid, refund, netpaid, eventcount and amount-weighted allocation details separately. | One payment500allocated300/200 is cash500/count1, not cash1000/count2. | Keep split allocations in child rows; group denominators use business payment count. |
| **F04 Govt Receipts Analysis** | Originalgross, permanentdeduction, recoverablededuction, earned/deferredretention, originalnetcash, settlementcash, currentreceivables and recognisedrevenue. | Recoverableexample gross1000/cumulativecash990/revenue1000/expense10; settlement mirrors not newgross. | Original-vs-settlement columns and source classifications mandatory. |
| **F05 Expenses Analysis** | Exclusive recognisedcost by sourcefamily/site/date; total and signedcorrections; informationalcash component. | Loaninterestprepay100 with accrued31 means expense31, prepaid69, cash100. | Source recognised-cost view, no raw sum of every module's amount field. |
| **F06 Cash Flow Statement** | Opening liquidcustody+external operating/financing/investment flows+internal transfer bridge=closing. Purpose classification does not change actual total. | Loan draw1000 is financing inflow; FDrelease41 consists principal40+interest2−loss1, not profit41. | Gross flow and account rollforwards; unavailable opening precludes certifiedclosing. |
| **F07 Profitability Analysis** | One authorised site/project × recognition period, with govt recognised revenue RG, recognised other income OI, exclusive non-interest cost CN and accrued interest CI. Proposed source gross contribution=RG−CN; full net contribution=RG+OI−CN−CI. Gross margin=(RG−CN)/RG×100; net margin=net/(RG+OI)×100. Company-only/unallocated costs stay a separately authorised row, not arbitrarily spread across sites. | Company illustration: RG900, OI52, CN381, CI8; gross519/gross margin57.67%; net563/net margin59.14%. Recompute company margins from summed operands, never average site percentages. Zero/nonpositive revenue gives a non-comparable margin, with signed absolute contribution still shown. Missing cost leaves a known subtotal/incomplete result, not certified profit. | Preserve a separate profitability view; explicitly propose this source-contribution basis without renaming Field Gross532 or Current Status572 to it. Show their13/9 bridges, component source lists and original allocations; fund flows, loan principal, FD principal, transfer mirrors and supplier payments are not extra cost/revenue. Recognition-window totals include eligible sources now closed/inactive. |
| **F09 Tax Summary** | Separately: billed purchaseGST, supplierwithholdingcreated/remitted/outstanding, permanentclientdeductions, recoverableclientdeductions/refunds/writeoffs. | Supplier withholding20remit20 yields taxliability0, no newexpense; clientrecoverable20refund20 yields asset0, no newincome. | Opposite directions and source types never netted into a fake “tax due”; no statutoryfiling claim. |
| **F10 Bank Reconciliation** | Internal source grosscredits/debits vs accountbook grosscredits/debits, event-level matched/unmatched/duplicate/amountdifference; opening and closing delta separately. | P2wronggross20000/out15000 matchesnet5000 but fails correctgrossin5000/out0. | Match bysourceidentity/account/date, notnetalone. Externalstatementstate stays“not established” withoutstatement. |
| **F11 Outstanding Payables** | Cutoff suppliercurrent/held, employeepayable, loanprincipal/accrueddue, taxliability, supported otherobligations as separate families. | Supplierheld100/tax20 not currentcashpayable120. Prepaidloan20 is asset, not negativeotherloan debt. | Gross liabilities and maturity buckets; no inactive-master or currentclosed-status disappearance of past obligations. |
| **F12 Outstanding Receivables** | Earnedcustomer/source entitlement, recoverabledeductions, earnedretention, P2pending, advances/refundablebalances byfamily; deferredretentionclaim separately labelled. | Defaultdeferredretention100 not recognisedrevenue100; P2pending0 with evidencepending is not monetaryreceivable. | Separate earned, deferred, advance/refund positions; purchase-minus-govt-receipt gap excluded from legal/source entitlement totals. |

## C. Comprehensive inventory — 12 sheets

| Report | Exact quantities and formula | Boundary/example | Proposed completion |
|---|---|---|---|
| **I13 Stock Summary** | Item/unit/site/stage opening andclosing onhand; available, restricted/disputed andtransit separately; each with carryingvalue. | Transferexample companyonhand65/transit5/remaining70, not onhand70if5unreceived. | Do not use one“stock”label for available andownership-including-transit. |
| **I14 Stock Movement** | One dated physical/valuation event with signedqty, signedvalue, category andsource; running balances perposition. | Receipt10L1000,issue6L600,return1L100 → closing5L500. | Separate purevalueadjustments fromquantitymovement; fullopening/closing reconciliation. |
| **I15 GRN Register** | One actual inward with supplier,item/unit,receivedqty,receiptcarryingvalue,linkedchallan/bill andreceiptdate. | Convertedchallan has oneinward even ifbillcreatedlater. Service100onmixedbill addszeroquantity. | Partialreceipt andfinancialbillingstatus separate; no source-document multiplication ofstock. |
| **I16 Consumption Analysis** | Netissued−returned qty/value bysite/stage/vehicle/item; grossissues andreturns retained. | Fuel6issue−1return=5L/500; purchasecost1000unchanged. | Consumptionattribution labellednon-additive to purchasecost; no transferdispatch countedasuse. |
| **I17 Transfer Register** | Transferheader with ordered/dispatched/accepted/returned/resolved/unresolved lineqty/value andeventdates. | Dispatch20/accept15 leaves5transit; transfercreation20isnot20delivered. | Status derivedfromresidualstates, preservingpartials/history; itemunit conversion explicit. |
| **I18 Reorder Analysis** | Usablestock Q vsrecordedreorderthreshold M; gap=max(M−Q,0), excess separately. Openapprovedsupply onlyforecastifpresent. | Q20/M30→need10; missingM→unconfigured,notzero. | Source minimum/threshold evidence andmeaning; do notcreateprocurementautomatically. |
| **I19 ABC Analysis** | Rank positiveknowncarryingvalues; share=itemvalue/totaleligiblevalue; cumulativeABC80/15/5proposedbands with crossing-item rule inassumptions. | Unknownstockrateexcludedfromvalueddenominatorwithincompleteflag,notvalue0. | Completepopulationdenominator,stableties; labels“held-value ABC”,notmarginorcriticality. |
| **I20 Dead Stock** | Positiveusableqty, lastmeaningfulissue/use date and receiptage; no-use90daysproposedcriterion; quantity/value. | Anewreceipt yesterday with noissue isnewunused, not90daydeadstock. | Distinguish newunused/slow/nonmoving andfutureWPneed; no automaticwriteoff. |
| **I21 Rate Variance** | Comparablebase/landedrate observations: absolute=current−reference; relative=(current−reference)/reference. Qtyweight onlyforweightedview. | Rate100→110 gives+10/+10%; target10/actual12 has separateqtyeffect,notrate20%. | Preserve unit/specification/taxbasis; zero/missingreference separatelyhandled. |
| **I22 Supplier-wise Purchase** | Supplier×item externalbill-line qty/basevalue withheaderadjustmentbridge; financialbillface as separatetotal. | Material800+service100+netheader100=bill1000; stockcouldremain800. | Purchasepopulation,unbilledphysicalreceipts andreturns separated. |
| **I23 Site-wise Stock** | Site onhand/usable/transitownership qtybyunit andvalues; distinctitemcountandpositioncount. | Oneitemacrossthreesites=companydistinct1,not3; valuesadd,distinctcountsdo not. | Sumsitepositions+transitownerbasis=companyvaluation; hidden-sitecountnotdisclosed. |
| **I24 Expiry Tracking** | Actualbatch/itemexpirydate withremainingqty/value, daysremaining, expired/soon/later buckets. | Noexpirydate→coverageunknown,notunexpired; consumedbatchqty0notcurrentriskstock. | Existingrecordedexpiryonly; no inventedshelf-life ornewbatchcapturemodule. |

## D. Project/site reports — 12 sheets

| Report | Exact quantities and formula | Boundary/example | Proposed completion |
|---|---|---|---|
| **J25 Project Overview** | Project's contract/planvalue, recognisedcost/revenue, actualcash, outstanding andstageprogress separate; projectsite membershipbasis stated. | Contract10000/progress20% doesnotprove revenue2000withoutcertifiedrecognitionsource. | No singlefinancialcompletionratio substitutesforphysicalprogress. |
| **J26 Site Performance** | Separate actualprogress vsplan, costvsrecognisedincome, cashcoverage andobligationageing. | SiteAspendhighmaymeanstockpurchased,notworkdone. | Displayindependentdimensions andsourcecoverage; no inventedcombinedperformancegrade. |
| **J27 Cost Analysis** | Exclusivecostcomponent×project/site; allocatedsourceamounts plusunallocatedcontext. | SalaryA50/B50.01=sum100.01; currentassignmentB100%doesnotmoveold50. | Reconcileallocationtotals; costbasispercomponent fixed. |
| **J28 Progress Tracking** | Stagemonth incrementalplan/actual, cumulativeplan/actual,gappoints, status. Siteoverallusesexistingunweightedstageaverage. | Plan20+30=50; achieved10+35=45; gap−5points, not−5unitsor−5%relativebydefault. | No spend/billingproxy forphysicalprogress; NOBOQpreserved. |
| **J29 Resource Utilization** | Actualusedcapacity/recordedavailablecapacity perresource/period; separateamountcostandassignmentduration. | Used30h/available40h=75%; missingavailablehours→unavailable,not100%fromassignment. | Onlyexistingmeasureddata; no labourhoursinventedfromsalary. |
| **J30 Material vs Budget** | Targetqty/amount vsnetexecutedqty/amount andvariance; purchasecash separate. | Target10/1000,executed12/1320→qty+2/amount+320; stockpurchasescannotreplaceexecution. | Quantity/price decompositionwhencomparable; budgetoverridesnotnewconsumption. |
| **J31 Labour Analysis** | Sourceworkmeasure, billcost, salaryifexplicitlyinpopulation, actualcash,dues; output/inputproductivityonlywhenmeasured. | Contractorpaid300against1000billdoesnotmean30%workcompleted. | Cost/payment/workcolumns separate; staffingheadcountnotinferredfromrupees. |
| **J32 Equipment Utilization** | Assignmenthistory,actualusage,recordedcapacity,sourcecharges,fueluse. Utilisation=actualusage/compatiblecapacity. | Charge25A+30B stays55andoriginalsitesafterreassignment; nodocumentedhours=nohourutilisation. | Historicalcontext andnonblockingunassignedwarning; no inventeddepreciation. |
| **J33 Subcontractor Performance** | Certifiedwork, billedamount, paid,retained,currentdue, recordeddelay/qualityfacts. | Fullypaidunverifiedwork≠100%qualityorprogress. | Keepfinancial/operational/evidence ratingsindependent; no syntheticqualityscore. |
| **J34 Daily Progress** | Actualworkrecordedfortheday plusseparatematerialuse/cash/costseries ontheirproperdates. | Monthlypayrollcost100doesnotbecome₹100everydayor₹100onpayoutday. | Monthlyaccrualcontextnotinventeddailyallocation; operationaldateexplicit. |
| **J35 Weekly Summary** | Seven-dayactivity totals andweek-endpositions; cumulativeprogressatweekend. | Dailybankclosings10,20,30do notmeanweeklycash60; closingislastcutoff30. | Stocks/positionsasof,flowssummed;partialweeklabel. |
| **J36 Monthly Review** | Month'sactivity,opening/closingpositions,plan/actualgap andcomparablepriorperiod. | Januarysalarycost100.01/cash40;Februarycost0/cash60.01 arecorrect,notmismatch. | No averageofsitepercentages ascompanymargin; periodboundarybridge. |

## E. Parties — 12 sheets

| Report | Exact quantities and formula | Boundary/example | Proposed completion |
|---|---|---|---|
| **V37 Supplier Analysis** | Supplierfacepurchase,linkedcash,currentdue,held,tax,advance,receipt/billingcoverage andcomparablerates. | Supplierdue100heldafterFebruarynotunpaidcurrent100. | Financialvolume andoperationalreliability separate; source-derivedcomparisons. |
| **V38 Party Ledger** | Eachpartyrelationship'sopening,eventdebit/credit andclosing; cash vsnoncashsourceeffectvisible. | Employeerecoveryreversal20 leavescombinednet−10unchanged. | Nativeparty/salary/loan/P2events,notjustlegacybill/paymentlist. |
| **V39 Subcontractor Analysis** | Sourceworkbillliability/retention/tax/settlement bysite; costrecognisedonce. | Release40only changesheld/current,notexpense40. | Contractualcashcapacity andsourcecertificationstatus separate. |
| **V40 Labour Contractor Analysis** | Recordedlabourworkunits,independentbill/cost,allocatedcash,dues andadvance. | Sameinvoicepaidinthreeinstalmentsremainsonecost. | No attendance/payrollcoupling added; productivityonlysupportedmeasure. |
| **V41 Outstanding Summary** | Grossliabilitiesandgrossassetsbyrelationship, optionalnetthirdcolumn. | Supplierdue100/staffadvance100→liabilities100/assets100,not“nothingoutstanding”. | Directionandnativeoriginvisible; cutoffsconsistent. |
| **V42 Payment History** | Actualdatedcash/refundspluslinksandallocationamounts. Invoice-paymentpairageforallocatedamountonly. | Unappliedadvanceisnot“paidlate”againstfutureinvoice; onepaymenttwobillsnotdoublecash. | Separateamountweightedandunweightedtimingmetrics; no earliest-randombill matching. |
| **V43 Credit Analysis** | Recordedcreditlimit,eligibleexposure,availablelimit=limit−exposure,overdue andterms. | Unknownlimitcannotyield100%availablecreditor“lowrisk”. | Missingterms explicit; no inventedcreditscore orautomaticapproval. |
| **V44 New Parties** | Partycreationcohort; optionalfinancialactivityinexplicitwindow as context. | PartycreatedJanuaryfirstbillFebruarystillJanuarynewparty. | Mastercreation andtransactiondatesnotmerged; financialzerosnotfailure. |
| **V45 Inactive Parties** | Explicitinactiveflagand90dayno-activityproposedconditionasdistinctgroups; outstandingshown. | Inactivepartywithsupplierliability100remainsinpayables. | Inactivitynotdelete/filterfinancialhistory. |
| **V46 Rate Comparison** | Sameitem/unit/specification/sourcebasis acrossparties,qtyweightsandlatestsource. | Quote90vsactualinvoice100notcomparablepurchaseratewithoutlabel. | Sourcekindandvaliditydateexposed; no genericlowestamountsorting. |
| **V47 Compliance Status** | Applicablefields/documents, presence, recordedvalidationandexpiry; nofinancialsum. | GSTnumberpresent≠governmentverified. | Applicabledenominator; missing/notapplicable/pending/expired distinct. |
| **V48 Transaction Summary** | Party'sseparatebill,cash,advance,interest,expense,receiptflows andasofpositions. | Bill1000+payment700≠turnover1700. | Noallamountgrandtotalacrossbothsidesofsamejourney; choosemetricbeforegrouping. |

## F. Operations and controls — 12 sheets

| Report | Exact quantities and formula | Boundary/example | Proposed completion |
|---|---|---|---|
| **O49 Challan Register** | Alloperationalchallandocuments withreceiptlines,conversionlinks,unbilledresidual andstatus; totalfinancialprovisionalvalue separate. | Convertedchallan stillhistory,notextraexpensebesidebill. | Partialconversionquantity/valueandlastactiondate; nohiddenconvertedhistory. |
| **O50 Checking Status** | Distinctbusinesssourcecountbylatestreviewstate; amountonthatrecordbasis,notall-documentsmixedcash. | Editingcheckedamountcreatesrecheckrequirement,notnewcostornewsourcecount. | Currentbacklogvswindowactivityseparate; mirroredpaymentsnotdoublequeueitems. |
| **O51 Approval Workflow** | Requested/approved/rejected/recalled steps, owner,requesttime,elapsedpendingtime; latestactiveworkflowstate. | Afinanciallyposteduncheckedrecordnotautomaticallyunapprovedproposal. | Defineapplicableworkflowfromsource,notinferredfromblankcheckedflag. |
| **O52 Audit Trail** | Recordedactionswithactor/actiontime/effectivedate,source,before-after,reason. Historicaldeletedtrials remainhistoryonly. | Reversedpaymenthasoriginalandcontra; auditrowdoesnotaddanotherbankmovement. | Actionchronologyandbusinesschronologyseparate. |
| **O53 User Activity** | Distinctmeaningfulactionsperactor/actiontype/time; systemactionsseparate. | One savewithseveralauditeffectrowsnotseveralhumanbusinessactions. | No productivity/attendance inference fromclickcount; authorisedscopeonly. |
| **O54 Data Quality** | Pereligiblebusinesssource:missingmandatoryfacts,brokenlink,invalidamount/date,unknownclassification,unvaluedposition; severityandaffectedknownamount. | Known100+unknownquantityvalue→knownsubtotal100/incomplete,notcomplete100. | No fabricatedmissingamount; denominatorandcoverageexplicit. |
| **O55 Document Aging** | Daysfromcorrectbusinessmilestone:due/request/dispatch/unbilledreceipt; residualquantity/valuewhereapplicable. | Dispatch20/receipt15 agesremaining5,not20. | Milestone-specificqueues; creationdatefallbacknotmasqueradedascontractualoverdue. |
| **O56 Exception Report** | Missingapplicableeffect,duplicateeconomicidentity,inconsistentamount/date/account,unresolvedevidence,restricted/notapplicable. | Unpaidbillnotmissingpayment; banknetright/P2grosswrongstillinconsistent. | Explainexpectedvsactualeffectwithoutaskingduplicateoperatorentry. |
| **O57 Compliance Checklist** | Applicablecontrolitemswithrecordedevidence,state,owner andexpiry. Completion=passedapplicable/eligibleapplicable, pendingseparate. | Notapplicableitemnotcountedaspass; no universalstatutorycertificate. | Percontrolproofrequirement andcoverage ratherthangenericgreenbadge. |
| **O58 KPI Dashboard** | EachKPIhasfixedpopulation,numerator,denominator,basis andscope. Headline/detailexactlysharethem. | Top10subtotalcannotbecompanytotal; ratiofromamounttotalsnotmeanofpercentages. | Usecustommetricdecisionregister; no newunexplainedoverallscore. |
| **O59 Challan-Bill Mismatch** | Linkedlinequantity/value comparison:received,billed,residual; authorisedcharges/ratechangesseparate. | Received10,billed6→residual4; chargedfreightdifferenceisnotautomaticallymissingquantity. | Actualsourceallocationnotmatchingpartyname/date; legitimate directbillwithoutchallannotflaggedunlessworkflowrequires. |
| **O60 Operations Summary** | Uniqueorigindocumentsbyfamily,workflowbacklogandseparatebusinessflows. | Onechallan→onebill→twopayments meansfourdocumentsbutoneprocurementcost. | Countsandamountslabelledbygrain; nojourneyamountsummedfourtimes. |

## G. Detailed transaction reports — 13 sheets

| Report | Required record and component detail | Exact relationship and completion |
|---|---|---|
| **D01 Bills** | Headeridentity/date/type/site/party; everylineqty/unit/rate/base; discount/tax/charges; face; withholding/retention; allocatedsettlement; sourceconversion andcorrections. | Componentsreconcileface; suppliercurrent+held=G−W−P; detail andregistersamefilteredpopulation. |
| **D02 Payments** | Originalnativepaymentidentity,date,party/purpose,actualmode/account/custody,grossamount,refund/contra,eachallocationandunallocatedresidual. | Cashamount=allocations+unallocatedforapplicablepayment; parentnotduplicatedbychildren. |
| **D03 Govt Receipts** | Originalgrossandclassificationofeverydeduction; earned/deferredretention; originalcash; allsettlements/writeoffs/reversals; balancesbykind. | Separateoriginalreceiptfacefromsettlementcash; explicitrecognitionmatrixinEventBooksection5. |
| **D04 Challans** | Originalreceivedlines/date/party/site,physicalreceiptlinks,partialconversionandunbilledbalance,checking/audithistory. | Conversioncreatesfinancialbillnotsecondinward; sourceamountdifferencesneedcomponentbridge. |
| **D05 Other Expenses** | Oneexclusivecosteventwithrecognitiondate/sourcefamily/amount/site; nativecashreferenceonlyifactual; allocationandcorrectiondetails. | CompletecostpopulationmatchesE01underidenticalscope; filterscanchoosefamilieswithoutclaimingallcost. |
| **D06 Roznamcha/Wallet** | Expenseidentity,date,walletcustodian,costsite,beneficiary,category,amount,correction andsourcecashlink. | Walletfundingexcluded; sameexpensecostsiteandcustodyownerarenotnecessarilythesameperson/site. |
| **D07 Salary Payments** | Payoutdate,slipmonth,staff,actualpaid,mode/account,storedsiteallocationandrelatedrecoverycontext. | Payout40January+60.01Februaryis100.01cash; recovery20notthirdcashpayment. |
| **D08 Other Income** | Sourcekind,recognitiondate,recognizedamount,actualcashdate/account/taxdeduction ifrecorded,FDinterestlink andcontras. | FDPR40/INT2/LOSS1isotherincome2,notbankcredit41. |
| **D09 Site Transfers** | Orderline anddateddispatch,acceptance,return,dispute,resolution; source/destination/stage;qty/unit/carryingvalueperstep. | Dispatch20=accepted15+transit5untilresolved; valueconservationindependentofheaderstatus. |
| **D10 P2 Deals** | Gross,commissionterms/amount,netentitlement,datedactualreceiptswithchannel/account,pending,cancellationcontras,evidencestatus. | G20,000/C15,000/N5,000;receipts5,000,pending0,commissioncostonce. |
| **D11 Loans** | Terms/principalbasis; dateddrawsandrepayments; ratechanges; interestsegments/periods; targeted/unrestrictedcashpools;prepaid/refunds;closure. | Bothinterestidentitiesandprincipalrollforwardmusthold; futurescheduleexcludedfromearnedcost. |
| **D12 FD/BG** | Separateinstrumentsections: fundedvsrecordonly;grossprincipalrelease/interest/loss;current/historicalliens;BGface/release/expiry;charges. | Cash=PR+INT−LOSS; principalremaining=openingfunded−PR; guaranteeexposure notsummedintoFDasset. |
| **D13 Inventory Transactions** | Eachsignedquantity/valueevent,item/unit/site/stage,sourceidentity,originalissue/returnlink; purevaluationadjustmentdistinguished. | Opening+events=closing; originalcarryingvaluereturn,no latest-rate overwrite. |

## H. Expense reports — 9 sheets

| Report | Exact equation/population | Boundary and proposed completion |
|---|---|---|
| **E01 Total Expense Summary** | Sumofexclusivecostfamilies:externalbill+eligibleindependentcost+daily+earnedpayroll+wallet+P2+BG+permanentgovtdeductions+FDloss+accruedinterest, subjecttoexplicitapprovedscope. | Companyexample389. Supplierpayment150andFDprincipal40arenotadditionalcost. Showunknownfamilycoverageaslimitation,notzero. |
| **E02 Site-wise Comparison** | E01amountsbyoriginalcostsite; explicitunallocatedcompanyamountseparate. | SalaryA60/B40notreallocatedbycurrentmaster. Sumsite+unallocated=E01scope; no hiddenamountleaks. |
| **E03 Category Breakdown** | Map eachE01eventonce intoexclusivecategory; signedcorrectionstotheoriginalcategoryunlesssourcecorrectionchangesit. | Categorymissing→uncategorised,notdropped. Bill'sheadercomponentsnotaddedagainbesidefullbillcategory. |
| **E04 Monthly Trend** | E01sourcecosts groupedbyrecognitionmonth; sourceperiodsalary/interest preserved. | Januaryinterest31/February7.50despitecash100January/refund61.50February. Completewindowmonths addtoE01. |
| **E05 Cash vs Accrual Split** | Cashoutforselectedeconomicfamilies,recognisedcost,anditemisedbridge:opening/closingdues,advances,prepaid,principal/deposit,noncashdeduction. | Netcash738→profit563companybridge; no single“adjustment175”. Thisisnotcash+accrualtwoadditivecosts. |
| **E06 Top Expenses** | RankuniqueeconomiccosteventswithinE01bydeclaredsignedamount; topN,remainingandfulltotal separately. | Payrollsourceanditsmainpaymentcannotoccupytworankingpositions; negativecontrasnotdeletedtomakechartpositive. |
| **E07 Party-wise Expense** | E01costsbytruecostcounterparty; payrollstaff/nativeP2relationshipandunlinkedorganisationcostseparate. | Walletcustodianholdingcashisnotautomaticallyvendor. Allgroups+unlinked=E01. |
| **E08 Verification Status** | SameE01costpopulationpartitionedbylatestapplicablecheckingstate; sourcecountandcostamountseparate. | Allstatesincludingunchecked sumE01; recheck doesnotdeletecost; non-reviewableeffectshowsnotapplicable. |
| **E09 Daily Report** | Dailyrecognisablecosteventsbytheirsourceeffectivedate; monthlyperiodcostspresentedasperiodeventswithbasis,notinventeduniformdailyspend. | Salary100monthlycannotbe100everydayoronlycash40onpayoutday. Day/windowtotalreconcilesperiodcostevents. |

## I. Inventory specialists — 10 sheets

| Report | Exact equation/population | Boundary and proposed completion |
|---|---|---|
| **N01 Stock Valuation** | Item/unit/positionquantity×sourcecarryingrateorrecordedcarryingvalue; available/transit/disputedseparate; knownvaluetotalandunvaluedcoverage. | Remaining70bagsvalue700=source500+destination150+transit50. Latestpurchaseratedoesnotrevalueoldstock. |
| **N02 Stock Movement** | Signedphysical/valuationeventregisterwithrunningqty/value. | SameI14/D13population; returnslinkoriginalissuesratherthannewpurchase. |
| **N03 Low Stock Alert** | Configuredpredicatebelowmin/reorderthreshold onusableqty; deficit,thresholdandsource displayed. | Qtyequalsminisnot“belowmin”; specialist≤reorderfiltermaydifferbutmustnameit. Missingthresholdnotpass. |
| **N04 Item-wise Summary** | Sumcompatiblepositionsperitem; quantity/valueandsourceunit; weightedcarryingrate=totalvalue/qtywhereqtyvalid. | Oneitem30@10+10@20→qty40/value500/avgrate12.5,not15. |
| **N05 Site-wise Distribution** | Sitevalues/compatibleqtygrouping, distinctitems andpositions. | Distinctitemcountnonadditiveacrosssites; transitownershipexplicit. |
| **N06 Rate History** | Chronologicalactualpurchase/valuationobservationswithratebasis,supplier,quantity,unit,businessdate. | Aforecast/masterrateisnotactualpurchase; same-daytiehasstablesourceidentity. |
| **N07 Supplier Purchase** | Externalbill-linepurchase bysupplier/item plusheaderbridge,returns/credits andunbilledinwardseparate. | Oneinwardwithchallan+billisnotdoublepurchase. SameasI22onidenticaldefinition. |
| **N08 Consumption Analysis** | Grossissue−return bystage/vehicle/item, compatibleqtyandoriginalcarryingvalue. | Fuel6L−1L=5L/500; costattributionnotsecondcompanyexpense. |
| **N09 Dead Stock** | Existingpositiveonhandnoqualifyinguse90days, age/lastreceipt/futuretarget context. | Newstocknouse1day≠dead90daystock; approvedlossnotautomaticallytriggered. |
| **N10 Transfer Summary** | Order/dispatched/accepted/returned/lost/unresolved bytransferlineandunit;valuefromsamecarryingbasis. | Dispatch20/accept15/transit5doesnotshow“fullyreceived20”. |

## J. P2 — 5 sheets

| Report | Exact equation/population | Boundary and proposed completion |
|---|---|---|
| **P01 Deal Summary** | Dealorigincohort:sumgross,sumcommission,sumnet; collections-throughcutoff andperiodcollections separately;netpending. | January20,000/15,000/5,000;Janreceived2,000/pending3,000;Febreceived3,000despitenonewdeal. | 
| **P02 Pending/Outstanding** | All eligible entitlements originated by cutoff plus supported adjustments minus net actual collections; age and maturity separate. A supported entitlement reduction below money retained creates a separately reported refund obligation, not a negative receivable. Unsupported cancellation requests change no amount. | February opening3,000, collection3,000, closing0. Evidence pending cannot restore monetary pending5,000 or create false missing payment. Collection contract section16 governs refund precedence; unexplained overcollection stays an inconsistency. |
| **P03 Receipts Register** | Actualreceiptdate,amount,mode,settlementbank/cashcustody,party/deal,reference,reversal/reclassificationlinks. | Cash2,000+UPI3,000toB; grossin5,000,bankB3,000,cash2,000. Filterbyreceiptdate,nottwodatesintersection. |
| **P04 Commission Cost** | DatedOfficecommissionoriginandvalidcontras;commissionterms,amount,grossbasis andnoncashstatus. | Instalments2,000/3,000do notcreatecommissiontwice. No auto-proratedcommissionrefundoncancellationwithoutcontract. |
| **P05 Party Statement** | Opening position; all party deal entitlement/adjustment/actual receipt/refund events in one chronological sequence; running signed position with collectible and source-backed refund-obligation columns separately. | Same-day different deals must be interleaved by event order, not one complete deal at a time. Closing positions match P02 at the same cutoff; a refund obligation on one deal cannot hide another deal's receivable. |

## K. FD/BG — 6 sheets

| Report | Exact equation/population | Boundary and proposed completion |
|---|---|---|
| **G01 FD Summary** | Cutofffundedprincipalremaining,record-onlyface,separateactiveinstrumentcount,restricted/freeprincipal andrealisedinterest/loss. | Fund100/releasePR40→remaining60,not59;recordonly100adds0fundedasset. |
| **G02 FD Maturity Calendar** | Recordedcontractmaturity,daysrelativecutoff,remainingfundedprincipal,expectedinterestlabelledforecast,actualrelease separate. | Overduematuritydoesnotimplyfundsreturned; partialprincipal60notoriginal100incashforecast. |
| **G03 FD Ledger In/Out** | Eachfunding/grossprincipalrelease/interest/loss/reversal;principalrollforwardandactualcashcolumns. | PR40/INT2/LOSS1 givescash41/principal−40. Reverseeventcash−41/principal+40/income−2/loss−1. |
| **G04 BG Summary** | Face/exposureoutstanding,issue/expiry/release/encashstateasof;chargesandlienseparate. | BG500/FD100/lien60 isexposure500,asset100,restricted60; notexpense600. |
| **G05 BG Charges Register** | Chargebase+GST+other=total;chargecostdate,actualpaiddate/account andcorrection. | Charge10withlinkedexpensemirrorstillcost10; unpaidchargeifsourceallowsdoesnotcreatebankdebit. |
| **G06 FD Linked to BG** | UniqueFDfundedprincipal withlinkedBGobligations anddatedlienallocations;remainingfreeprincipal. | OneFD100linkedtwicecannotbeasset200. Sumreserved≤remainingfunded; legacyfull-principalruleexplicitifamountmissing. |

## L. Wallet/Roznamcha — 5 sheets

| Report | Exact equation/population | Boundary and proposed completion |
|---|---|---|
| **Z01 Wallet Balances** | Opening+receivedfunding/transfers/refunds−outgoingtransfers−actualwalletspend;percustodianandcutoff. | Fund1000/spend200→balance800; totalcompanycashunchangedonfunding,−200onexpense. |
| **Z02 Transfers Summary** | Onecustodytransferidentity/from/to/amount/date/state;sourceanddestinationlinesaschildren. | Transfer1000volume1000,not2000; inflow/outflowcancelonlyatcompanyscope,notindividualwallet. |
| **Z03 Site Cash Spent** | Actualwalletexpensesbyoriginalcostsite/date,category,amount;fundingexcluded. | CustodianfromBspending50forA→Acost50/Bcustodydebit50,notBcost50. |
| **Z04 Staff Cash Spent** | Sameexpensepopulationbyresponsiblecustodian; cashreceived/unspent/cashexpense separately. | Staffheld800isnotnecessarilysalaryadvance800. Sumcustodianexpense=samescopeZ03. |
| **Z05 Pending Unchecked** | Wallet-expensesourcereviewqueue,count,amount,age,lateststate. | Uncheckedspent200stillreduceswalletandcosts200; checkingdoesnotcreateanotherexpense. |

## M. Transfers — 10 sheets

| Report | Exact equation/population | Boundary and proposed completion |
|---|---|---|
| **T01 Transfer Summary** | Transfercountandseparatecompatibleordered/dispatched/accepted/returned/resolved/unresolvedqty/value. | Cannotshowtotalqtyacrossbagsandlitres; ordered20notactualaccepted20. |
| **T02 In Transit** | Dispatch−accepted−returned−source-approvedotherresolution bycutoff, residualagefromdispatch. | 20−15=5; oldertransferstillincludeduntil5resolved. |
| **T03 By Source Site** | Actualdispatchandreturn movementsbyorigin,netcarryingvalueremoved;siteinternalcreditonitsseparatedeclaredrecognitionbasis. | Return5afterdispatch20leavesnetdispatch15; notnegativepurchaseincome. |
| **T04 By Destination Site** | Actualacceptedquantity/value andpendingexpectedquantity,notfullorderavailability. | Accepted15available15;transit5excludedfromusableonhand. |
| **T05 Item-wise Transfers** | Compatibleitem/unit netmovement acrossroutes,oneeconomictransfercountandcarryingvalue. | SameitemA→BthenB→Cistworeallegs,notdedupedbyamount/date; pairedsidesofonelegnotdoublevolume. |
| **T06 Transfer Register** | Fullordered/dispatch/accept/return/dispute/resolve chronologyandresidualperline. | Partialacceptedkeepsjourneyopenwhenresidualexists; no blanketcompletedfromonereceipt. |
| **T07 Value Impact** | Sendingmanagementcredit/receivingmanagementdebit plustransit-timingbridge; externalcompanyprofit0. | SiteA+30/B−30; company0. Missingotherauthorisedsideisdifference; restrictedotherstateisnotmissingposting. |
| **T08 Warehouse Movement** | Routeleg,warehouseposition,physicaleventdate,qty/unit/value,origin/destination. | Samegoodsintransithubnotanotherexternalsupplierpurchase. |
| **T09 Delayed Receipts** | Outstandingresidual only,agefromdispatch,promiseddatecomparisonifrecorded; elsedeclared7dayoperationalthreshold. | Accepted15/20meansonly5aged; duedatewithoutrecordnotinventedcontractbreach. |
| **T10 Exceptions** | Actualimpossibleorunsupportedstates:overreceipt,unknownsource,item/unitmismatch,unresolvedresolution,invalidsame-sitephysicalroute. | Legitimatefreeitemzerovalueorvalidstagetransferneedscontext,notautomatic“fraud”. No reportauto-adjustment. |

## N. Work Programme — 10 sheets

| Report | Exact fields and formula | Boundary and proposed completion |
|---|---|---|
| **WPS1 Stock vs Planned Requirement** | Item/unit:planned,target,executed,remaining=max(target−executed,0),usableonhand,remaininggap=onhand−remaining; baselineonhand−targetseparate. | Target480/executed100/stock200→remaining380/gap−180; dedicatedinventorymatchbaseline−280notwrong. |
| **WPS2 Next30/60/90Day Need** | Plannedneedwithinactualcalendarwindow fromstage-monthtargets,declaredpro-ratapartialmonth;currentusable+sourcedforecastseparate;netshort. | 30/60/90windowscumulative,notadditivetripleorders. Unapprovedfuturetransitnotonhand. |
| **WPS3 Stage Availability Risk** | Perstageitemremainingneed,recordedreservedshareifany,sharedpoolcontext,shortage;criticalcount andtopshortitems. | Threestagesneed80each/sharedstock100→jointshort140; cannotallocate100toeach. HIGHgap>20%ofneed,MEDIUMpositivegap,LOWnone proposed. |
| **WPS4 Monthly Movement vs Plan** | Targetconsumptionqty/valueformonth vsnetactualconsumptionfromlinkedstageitems;varianceactual−target. | Purchaseinward100/consume20meansactualconsumption20,not100. Returnreducestheproperperiod'snetuse. |
| **WPS5 Excess/Dead Stock vs Plan** | Futureunfinishedneed vsusableonhand;excess=max(onhand−futureunfinishedneed,0);blockedvalueatexistingcarryingbasis;nonmovingagecontext. | Stock200/remaining380→excess0,not“dead200”becauseunusedtoday. |
| **WPT1 Planned vs Achieved** | Incrementalmonthlyandcumulativeplanned/achieved,gappercentagepoints;existingunweightedoverallstageaverage. | Endmonth2plan50/achieved45→gap−5points. Parallelstage60/20→overall40,not80. |
| **WPT2 Slippage & Critical Stages** | Cumulativegap,remainingplan,nextmonthtargetandrecordeddependencies;criticalityonlysupportedbyactualdependencies. | Negativegapnotautomaticallyprojectcriticalpath. Deadline/warningsshowdeclaredbasis. |
| **WPM1 Target vs Executed** | Stageitemtargetqty/amt,executedqty/amt,variances,separateqty/amountstatuses; manual/auto provenance. | Target10/1000,executed12/1320→+2/+320; price/qtyeffect200+120whencomparable. |
| **WPM2 Material-by-Stage Pivot** | Item/unitrows,uniquestagecolumns,netexecutedqty andvalues,unassignedsourcecolumn;totalsacrosscompleteallowedstages. | Same-namedstagesnotmerged; manualsnapshotandcoveredsourcedconsumptionnotdoubleexecution. |
| **WPM3 Monthly Trend vs Target** | Stage/itemmonthlytarget vsactualnetexecution;completeperiodtotalsandcumulativepositionseparate. | Missingexecutionamountnotzero-underbudget; forecasttargetmaybedistributedbutactualworknotinvented. |

## O. Salary — 7 sheets

| Report | Exact fields and formula | Boundary and proposed completion |
|---|---|---|
| **S01 Salary Register** | Staff×slipmonth:earnedcomponents,gross,employeedeductions,entitlementbeforeadvance,recovery,netpayable,payoutthroughcutoff,residual. | Netpayablealreadyincludesrecovery; don'tsubtractitagaininremainingdue. Attendanceindependent. |
| **S02 Site-wise Salary Cost** | Originalslipgrossallocatedbyimmutablehistoricalsiteamounts;reversals/adjustmentswithdate;cash/CTCseparate. |100.01=A50+B50.01exact; staffreassignmentdoesnotmovepastcost. |
| **S03 Staff Salary Ledger** | Openingentitlement+newENT−recoveries−salarycash=closingdue;advanceledgerseparate; combined=due−advance. | Recoveryreverse20createsdue20/advance30,combined−10,bank890unchanged. |
| **S04 Payment Status** | Eligible netentitlementandsettledamountasofcutoff; unpaid/partial/paid;grossadvanceseparate. | Januarygross100.01/cash40→partialdue60.01eveniftodaypaid; noncashrecoveryshownaspartofsettlementdefinition. |
| **S05 Components Breakdown** | Sumearningcomponents=gross; gross−employeenonadvance deductions=ENT; ENT−recovery=netcashentitlement; employercontributionsseparate. | EmployerCTC108ongross100doesnotmeanemployeegets108; recovery20notincome20. |
| **S06 Designation Summary** | Slip-recordeddesignation/historicalsite withgross,ENT,CTC,actualcashdistinct;uniqueheadcount. | TodaypromotiondoesnotrewriteJanuarygroupingunlessexplicitcurrentdesignationviewselected. |
| **S07 Total Salary Report** | Grosssourcecost,employeeentitlement,actualpayout,recovery,salarydue,advance,combinednet andCTC bystaff/site. | Sumstaffduepositiveandsumadvancepositivebothvisiblebeforeoptionalnet; staff/partyaliasdeduped. |

## P. Employer CTC — 3 sheets

| Report | Exact fields and formula | Boundary and proposed completion |
|---|---|---|
| **CTC01 Site-wise CTC** | Historicalgrosssiteallocation+source-supportedemployercontributionallocation; subtotalgross/contributions/CTC. | SourceCTC108 withA60%/B40% usesstoredroundedshares; currentflagcannotremoveJanuarycontribution8. |
| **CTC02 Month-wise CTC** | SameCTCdefinitionbyearningmonth;sourceversion/ratebasisandunknowncontributioncoveragevisible. | SalarypaidnextmonthdoesnotmoveCTC. KnownpartialgrosswithoutcontributionproofisnotcompleteCTC. |
| **CTC03 Period-wise CTC** | Sumeligibleearningmonths;by-site/bystaffbreakdownsandfullfilteredCTCtotal; no cross-familyduplication. | Samecutoff/scope totalsreconcileCTC01/02; oneallowedsitegetsitsallocationonly. |

## Q. Legacy reports — 9 independently approved interfaces

| Report | Required exact contract; what cannot differ | Proposed completion |
|---|---|---|
| **L01 Dues Summary** | SameasQ01:opening/current/held/tax/advancecutoffbalances. Januarysupplier780notperiodgap800. | Preserveentrypoint;showtrueobligationlabelsorclearlynamehistoricalperioddifference,neverclaimboth. |
| **L02 Site-wise P&L** | SameapprovedsourceprofitbasisasQ17/Q18withoriginalsiteallocation; internalcompanytransfersneutral. | Scope/basisbridgeiflegacyOfficevariantdiffers; no doublebill+supplierpaymentcost. |
| **L03 Bill Register** | SameD01/F02externalfacepopulation,dates,componentsandcheckingeligibility. | Fullfilteredtotal/exportnotcurrentpage; internaltransferseparate. |
| **L04 Payment Register** | Uniqueactualpaymentswithdeclarednativecoverage; actualdate/mode/account andgrossrefund/net. | SameQ22ifall-nativeclaimed; narrowerlegacy-onlyscopeexplicitlylabelled,notpretendedfullbankoutflow. |
| **L05 Expense Register** | Daily-expense-only ifthatisthedeclaredlegacymeaning; otherwisefullE01requirescompleteexclusivefamilies. | Accuratepopulationlabelandbridge; no hiddenexpansionoromission. |
| **L06 Party Outstanding** | SameV41nativepositionsandcutoff; balancesdon'tdisappearbecauseentityinactive. | Relationship-specificdirection andadvance/dueseparation. |
| **L07 Bank Book** | SameR02actualaccountcashsources,opening,grosscredits/debits,closing; full-bankpermission. | Sameclosingaloneinsufficient; grossflow/sourceidentitymustagree. |
| **L08 Checking Summary** | SameO50businesssourcesandlatestreviewstates,age/windowlabels. | No ignoreddate/sitefilters, no “unchecked=financiallyabsent”. |
| **L09 Challan Register** | SameO49operationalhistorywithconversionstatusandunbilledresidual; onephysicalreceipt. | No financialdoublingfromconvertedhistory; rawdocumentcountdifferentfromcostcount. |

## R. Source reports — 3 sheets

| Report | Required exact contract | Proposed completion |
|---|---|---|
| **R01 Loan Interest** | Perloanandperiod:opening/closingprincipal,accrued,earnedcovered,due-unpaid,not-yet-due,prepaid,targetedpools,netcashinterest/refunds. Bothinterestidentitieshold. | January31/February7.50sourcecostsurvivesclosure;futureinterestnotcost;completefilteredtotalsindependentofrowlimit. |
| **R02 Bank Book** | Peractualaccount:openingstrictlybeforestart,uniquegrosscredits/debits,internalclassification,closing. Allnativeactualsourcesincluded,mirrorsdeduped. | Correcteventownershipandgrossflow,notjustclosing. Siteattributedmovementnotfullphysicalbankbalance. |
| **R03 Site Purchase/Usage Cost** | Sourcepurchase-recognitioncost,materialreceiptcarryingvalue,closingstock,netconsumption/fuelallocationandnonstock/headerbridge. | Purchase1000/use500/stock500 reconcilespurchasevsanalyticuse; no totalcost1500. Unsupportedlandedallocationsremainexplainednotinvented. |

## Completion boundary for all175 sheets

These are business calculation specifications, not results of live report checking. Individual approval may preserve a sheet, approve its explicit completion, or defer it. A deferred report is not implicitly implemented through a shared calculation change. Where another source contract is required to create a missing fact, the report stays explicitly limited; no synthetic transaction is introduced to make the calculation look complete.

## Individual date/population and recommendation index

This completes, rather than replaces, each calculation row above. **W** = inclusive business-date window; **C** = closing cutoff with opening strictly before W; **K** = origin cohort W and separately labelled settlement cutoff C; **N** = current operational state; **A** = recorded action-time window; **F** = forward planning window. Where a row has two clocks, its two blocks remain separately labelled; do not intersect both dates and silently lose older obligations.

Recommendations: **P** preserve the declared business question/arithmetic; **S** use its source-specific facts instead of an incompatible shortcut; **D** add the exact decomposition/coverage described in its sheet; **M** explicitly propose a different meaning or source coverage, separately named and individually decidable. S is a proposed contract, NOT an assertion that a live defect was found. None is permission to implement Phase 2/3 automatically. A shared fact may be reused, but another report's M decision is never inherited.

| ID | Exact population / effective date | Recommendation |
|---|---|---|
| Q01 | C: bill origins, withholding and allocated settlements through cutoff; W movements with opening | P/S/D |
| Q02 | W: invoice/allocation/release/remittance effective dates, C running positions | P/S/D |
| Q03 | W: external bill line purchase date; unbilled receipt date in separate block | P/S/D |
| Q04 | W: comparable purchase observations; latest means latest within W | P/S/D |
| Q05 | N: latest applicable review state; optional W source-created cohort explicitly labelled | P/D |
| Q06 | W: each cost/cash source's own date; C: liabilities/assets in separate blocks | P/S/D |
| Q07 | W: original cost recognition date/earning period; source cost allocations | P/S/D |
| Q08 | C and W: stock opening, physical/value events and closing | P/S/D |
| Q09 | C: native obligations/receivables and original site allocations | P/S/D |
| Q10 | N: review queue; W-created subset only as explicitly selected cohort | P/D |
| Q11 | C: party relationship positions, without unrelated cross-party netting | P/S/D |
| Q12 | W: native effective events plus opening for each relationship | P/S/D |
| Q13 | W: earnings, payouts and recovery dates separately; C: salary/advance positions | P/S/D |
| Q14 | W: work certification, bill and payment dates separately; C: retained/current balances | P/S/D |
| Q15 | W: accrual segments and actual cash dates; C: principal and interest pools | P/S/D |
| Q16 | C: balance/exposure blocks; W: cost, revenue and cash blocks | P/S/D |
| Q17 | W: source revenue/cost recognition; separate source gross basis | P/S/D |
| Q18 | W: source revenue and complete cost recognition | P/S/D |
| Q19 | W: actual external cash debit/refund effective date | P/S/D |
| Q20 | W: actual custody movements; C: opening/closing by account | P/S/D |
| Q21 | Each CS/CA field's stated W/C/N basis; no universal date reinterpretation | P/D; M only per CS/CA field |
| Q22 | W: actual outgoing economic cash events, separate refund dates | P/S/D |
| Q23 | W: same Q22 events restricted by actual bank and channel | P/S/D |
| Q24 | W: same Q22 events grouped by stated party-type classification | P/S/D |
| Q25 | K: selected source-origin cohort; C: linked settlements through cutoff | P/S/D |
| Q26 | Latest actual payment business dates within explicitly selected W, stable source tie | P/D |
| F01 | Separately labelled W activity / C position / custom formula blocks | P/S/D |
| F02 | W: bill origin/face corrections; C: settlements as separate columns | P/S/D |
| F03 | W: actual payment and refund dates; allocation dates shown independently | P/S/D |
| F04 | W: original receipt and later settlement events separately; C: claims by class | P/S/D |
| F05 | W: original source recognition date/period, not universal payment date | P/S/D |
| F06 | W: actual account cash events; C: opening/closing liquid custody | P/S/D |
| F07 | W: recognised revenue and cost by site/project; complete source-contribution variant named | P/S/D; M for any existing incompatible profit basis |
| F09 | W: each tax creation/remittance/refund/writeoff date; C: gross liabilities/assets | P/S/D |
| F10 | W: actual source and book effective dates; C: account opening/closing | P/S/D |
| F11 | C: all native liabilities originated by cutoff, regardless of current master status | P/S/D |
| F12 | C: supported claims originated by cutoff with dated settlements, split earned/deferred | P/S/D |
| I13 | C: onhand/usable/disputed/transit states on the stated ownership basis | P/S/D |
| I14 | W: signed physical/valuation dates with preceding opening | P/S/D |
| I15 | W: actual inward date; later bill date a separate linked fact | P/S/D |
| I16 | W: issue and original-issue-linked return effective dates | P/S/D |
| I17 | W: transfer event activity; C: ordered/dispatched/accepted/residual blocks | P/S/D |
| I18 | C: usable quantity against recorded applicable threshold; F supply separate | P/S/D |
| I19 | C: complete authorised known positive carrying values for held-value ranking | P/D; M if switching from another ABC basis |
| I20 | C: positive onhand and last qualifying usage/receipt through cutoff | P/S/D |
| I21 | W: comparable observed rates and explicitly identified reference dates | P/S/D |
| I22 | W: external billed purchase dates; unbilled inwards on separate receipt dates | P/S/D |
| I23 | C: original site positions and explicit transit ownership | P/S/D |
| I24 | C: remaining recorded batches; expiry relative to C, not current wall clock | P/S/D |
| J25 | W: financial activity; C: balances/progress; contract plan separately stated | P/S/D |
| J26 | W: cost/cash and plan activity; C: progress and obligations | P/D |
| J27 | W: cost recognition date, original project/site ownership | P/S/D |
| J28 | Stage-month increments and cumulative progress through selected month | P/S/D |
| J29 | W: measured used and available capacity over identical resource/time scope | P/S/D |
| J30 | W: target and executed work on the same declared plan months, cash separate | P/S/D |
| J31 | W: source work, cost and cash dates separately; C: due | P/S/D |
| J32 | W: recorded usage and charge events with effective assignment context | P/S/D |
| J33 | K: contracted/certified work cohort; dated quality facts and C settlements | P/S/D |
| J34 | Selected business day: recorded work and separate financial events | P/S/D |
| J35 | Selected seven-day W: flows; end-of-week C: positions/progress | P/S/D |
| J36 | Selected calendar month W; opening and month-end C; prior-period comparison labelled | P/S/D |
| V37 | W: purchases/cash/rates; C: supplier liability/advance separately | P/S/D |
| V38 | W: relationship-specific dated events with true preceding opening | P/S/D |
| V39 | W: work/bill/release/payment activity; C: retained/current/tax | P/S/D |
| V40 | W: labour-work/cost/payment activity; C: due and advance | P/S/D |
| V41 | C: gross assets and obligations by native relationship | P/S/D |
| V42 | W: actual payment events; original linked bill date for matched lag only | P/S/D |
| V43 | C: recorded credit terms/limit and eligible exposure on same scope | P/S/D |
| V44 | A: party creation window; W transaction activity is a separate context block | P/D |
| V45 | N inactive flag versus C days since last qualifying transaction, shown separately | P/D |
| V46 | W: comparable rate observations and declared quote/purchase validity dates | P/S/D |
| V47 | C: recorded applicable evidence/expiry; unavailable historic state not fabricated | P/D |
| V48 | W: separate native activity totals; C: relationship balances | P/S/D |
| O49 | K: challan origins in W; C: conversion and unbilled residual, receipt history retained | P/S/D |
| O50 | N: latest review backlog; A: review activity is a separate series | P/D |
| O51 | N: active workflow and elapsed request age; A: step history | P/D |
| O52 | A: recorded actions; effective business date is a second field, not filter substitution | P/D |
| O53 | A: meaningful actor actions, not generated economic mirror counts | P/D |
| O54 | C/N: eligible source population at explicit snapshot; historical quality only with evidence | P/D |
| O55 | C: residual age from recorded applicable due/request/dispatch/inward milestone | P/S/D |
| O56 | C: source/effect comparison; historical assertions only on supported dated snapshots | P/S/D |
| O57 | C/N: applicable controls and recorded evidence expiry as of declared snapshot | P/D |
| O58 | Each named KPI retains its own explicit W/C/N/A population | P/D; M only per underlying field |
| O59 | K: linked challan cohort; C: received/billed/residual line positions | P/S/D |
| O60 | W: document/activity counts; N: current backlog separately | P/D |
| D01 | W: bill origins; C: settlement panel; original/correction dates retained | P/S/D |
| D02 | W: actual payment/refund dates with dated allocation children | P/S/D |
| D03 | K: original govt receipts; C: settlements and claims; W activity independently available | P/S/D |
| D04 | K: challan origins; C: physical receipts/conversion/unbilled residual | P/S/D |
| D05 | W: exclusive cost recognition events/earning periods | P/S/D |
| D06 | W: actual wallet expense effective dates, excluding funding | P/S/D |
| D07 | W: actual payout dates; earning month is separate source context | P/S/D |
| D08 | W: income recognition date; actual receipt date a separate column | P/S/D |
| D09 | W: transfer event chronology plus C residual, not header date for every event | P/S/D |
| D10 | K: deal origins; C collections/entitlement; W receipt activity separately | P/S/D |
| D11 | C: terms and pools; W: actual draw/payment/rate/accrual/refund movements | P/S/D |
| D12 | C: instruments/liens/exposure; W: actual funding/release/charges | P/S/D |
| D13 | W: physical/value event dates with opening and C closing | P/S/D |
| E01 | W: each recognised cost family's effective date/period | P/S/D; M if existing narrower coverage is expanded |
| E02 | W: E01 cost events filtered at original authorised site share | P/S/D |
| E03 | W: E01 events grouped once by category, including uncategorised | P/S/D |
| E04 | W: E01 recognition months, full selected month population | P/S/D |
| E05 | W: cash and cost on their own dates; opening/closing balance changes bridge them | P/S/D |
| E06 | W: E01 eligible events ranked within full authorised population | P/D |
| E07 | W: E01 cost events grouped by true counterparty | P/S/D |
| E08 | W: E01 costs partitioned by N latest applicable review state, labelled current review | P/D |
| E09 | Business day W: recognised daily or period-event cost; no invented daily proration | P/S/D |
| N01 | C: recorded carrying positions with separate onhand/transit/unknown coverage | P/S/D |
| N02 | W: same physical/value event dates as I14 with opening | P/S/D |
| N03 | C: usable position versus configured threshold applicable at C | P/S/D |
| N04 | C: compatible item positions and their actual carrying values | P/S/D |
| N05 | C: site distribution with explicit transit ownership | P/S/D |
| N06 | W: purchase/value observations on business date, not latest master rate | P/S/D |
| N07 | W: billed external purchases; physical unbilled dates separately | P/S/D |
| N08 | W: net issue/return dates and original carrying values | P/S/D |
| N09 | C: positive onhand with qualifying last use/receipt and declared90-day rule | P/S/D |
| N10 | W: transfer activity; C: lifecycle quantities and unresolved residual | P/S/D |
| P01 | K: deal-origin window; C: collections; W receipt activity separately | P/S/D |
| P02 | C: every eligible entitlement through cutoff, not only deals inside W | P/S/D |
| P03 | W: actual receipt/refund/correction effective dates, independent of deal origin window | P/S/D |
| P04 | W: commission original and contra recognition dates, not collection dates | P/S/D |
| P05 | W: chronological party events with opening; C: net pending | P/S/D |
| G01 | C: remaining funded principal and documentary instrument state | P/S/D |
| G02 | F: recorded contractual maturity dates; C: remaining funded principal; forecast separate | P/S/D |
| G03 | W: actual funding/release/contra dates with opening and C funded balance | P/S/D |
| G04 | C: guarantee exposure using dated issue/reduction/release, not today's status alone | P/S/D |
| G05 | W: source charge recognition date; actual payment date separately | P/S/D |
| G06 | C: unique funded FD and effective lien allocations, all same cutoff | P/S/D |
| Z01 | C: actual custody opening and signed movements through cutoff | P/S/D |
| Z02 | W: actual transfer date with two account-side children | P/S/D |
| Z03 | W: actual wallet expense date and original cost-site attribution | P/S/D |
| Z04 | W: same Z03 events grouped by custodian, not salary month | P/S/D |
| Z05 | N: latest wallet expense review state with original spend dates | P/D |
| T01 | W: actual lifecycle activity; C: ordered/dispatched/received/residual quantities | P/S/D |
| T02 | C: cumulative dispatched less accepted/returned/resolved quantities | P/S/D |
| T03 | W: origin dispatch/return dates; management allocation dates separately | P/S/D |
| T04 | W: destination acceptance dates; C: expected unresolved receipts separately | P/S/D |
| T05 | W: each actual transfer leg's physical dates, no paired-side volume doubling | P/S/D |
| T06 | W: lifecycle event chronology plus opening residual and C closing | P/S/D |
| T07 | W: source-recorded management posting date; physical transit bridge independently dated | P/S/D |
| T08 | W: actual warehouse route-leg movement dates with C positions | P/S/D |
| T09 | C: unreceived residual, aged from dispatch or explicit promised date | P/S/D |
| T10 | C: applicable lifecycle/source exceptions; review snapshot explicitly dated | P/S/D |
| WPS1 | C: current plan/execution snapshot and usable stock; same plan horizon stated | P/S/D |
| WPS2 | F: cumulative30/60/90 calendar-day horizons from stated start; C usable stock separate | P/D |
| WPS3 | C: remaining stage need and shared stock; F: unfinished target horizon | P/D |
| WPS4 | W: same stage-month target and actual net usage dates | P/S/D |
| WPS5 | C: usable onhand; F: unfinished planned need and last-use context | P/D |
| WPT1 | Selected stage-month increments and cumulative totals through selected month | P/S/D |
| WPT2 | Cumulative plan/achieved through selected month; future targets/dependencies separately | P/D |
| WPM1 | Same stage/item target horizon and declared execution as-of snapshot | P/S/D |
| WPM2 | W: compatible execution events; manual coverage/as-of boundaries explicit | P/S/D |
| WPM3 | W: monthly target and actual execution; cumulative figures separately labelled | P/S/D |
| S01 | K: earning-month slips; C: payout/recovery/residual columns | P/S/D |
| S02 | W: original earning months and dated earning adjustments, original allocations | P/S/D |
| S03 | W: dated entitlement/recovery/payout/advance events with opening; C: two balances | P/S/D |
| S04 | C: earnings/recoveries/payments valid through cutoff; now-paid status not historical proof | P/S/D |
| S05 | K: earning-period components; C: effective recovery/correction columns | P/S/D |
| S06 | K: earning period, slip-recorded designation/site, C: payout context | P/S/D |
| S07 | W: source cost and payout separately; C: gross salary/advance balances | P/S/D |
| CTC01 | W: original earning periods and contribution allocation evidence | P/S/D |
| CTC02 | Earning calendar months, not payout months or current master flags | P/S/D |
| CTC03 | W: eligible earning months and dated contribution adjustments | P/S/D |
| L01 | C true supplier positions; any retained W raw difference explicitly separated | P/S/D; M if replacing raw-difference headline |
| L02 | W: individually approved source-profit recognition basis; Office variant bridge | P/S/D; M for any changed legacy profit basis |
| L03 | W: same external bill dates as D01/F02; C settlement context | P/S/D |
| L04 | W: actual payments within explicitly retained legacy coverage | P/S/D; M for expanding native coverage |
| L05 | W: daily expense date for retained daily-only register | P/S/D; M for full E01 expansion |
| L06 | C: native party assets/obligations and dated settlements | P/S/D |
| L07 | W: actual account cash; C: opening/closing, full-bank authority | P/S/D |
| L08 | N: current checking state; A: action history separately | P/D |
| L09 | K: challan origins; C: conversion and unbilled residual | P/S/D |
| R01 | W: actual period accrual/cash; C: principal and interest-pool positions | P/S/D |
| R02 | W: actual bank source events; C: opening and closing | P/S/D |
| R03 | W: purchase/usage/valuation events; C: carrying stock, original site | P/S/D |

### Boundary values for classification and forecasts

- **Ageing:** today is due-today, not one day overdue. Future due dates are not-due; ages1/30/31/60/61/90/91 belong to1–30/1–30/31–60/31–60/61–90/61–90/>90 respectively. Unknown due date remains unknown. Held supplier retention is not an ordinary overdue payable without release/contract terms.
- **Held-value ABC:** known positive values80,15,5 produce A,B,C because their *preceding* cumulative shares are0%,80%,95%. Values81,14,5 likewise give A,B,C; the item crossing80% is wholly A, not split into two fake items. Negative/unknown carrying values have separate coverage rows and do not reduce the positive-value denominator. Stable ties use item identity; all-zero known values have no value-share ranking.
- **Forecast calendar proration:** for a window January20–February18 in a non-leap illustrative year and monthly plans310January/280February, the30-day requirement is310×12/31 + 280×18/28 =300 units. January and February plans here are independent recorded monthly quantities; stage progress percentages do not manufacture them. The60/90-day results are cumulative windows, not extra orders added to the30-day result. Missing later plans limit coverage rather than imply zero need.
- **WPS3 risk:** where an existing configuration does not override the proposed threshold, high means known shortage/known remaining need>20%; exactly20% positive is medium; zero shortage is low only with complete need and stock evidence. Shared stock is not allocated to every stage; joint shortage remains the trustworthy total when reservations are absent.
- **Historical configuration:** if original threshold, designation, reservation, assignment or applicable evidence state is not recoverable for C, label current-context comparison or historical value unavailable. Do not call a current-master lookup a verified historical reconstruction.
- **Transfer management timing:** only a source-supported management allocation effective date determines TS/TR. Physical dispatch and acceptance use their own dates. If that allocation date/value is unavailable, the custom transfer component is unresolved; no invented paired financial event is introduced to force company0.
- **Currency and ratios:** money is per source currency; quantities per compatible unit; percentages are recomputed from their stated complete operands. A denominator referring to inaccessible records is never exposed. A partial-scope ratio is labelled as that scope, not whole-company performance.