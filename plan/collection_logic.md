# P2 Cash/UPI Collection — Expected Business and Report Contract

P2collection ka goal actual received money ko sahi deal, actual date, correct cash custody/bank account aur correct channel ke saath once record karna hai.
Ye manual bookkeeping acceptance contract hai; new payment gateway, real UPI payment initiation, QR collection service ya bank-feed integration proposal nahi.

**Phase 1 planning only:** all scenarios below are illustrative expected outcomes. No Cash/UPI save, account lookup, live report comparison or source correction is executed or certified by completing this document.

## 1. Fixed custom rule

**Detailed refinement:** the amount examples and field behaviours below are supplemented by sections9–12. A selected mode appearing on screen is not sufficient: saved source, cash custody, account movement, period position, statement and export must all describe the same actual receipt.

```
Gross deal value                     ₹20,000
Less: withheld commission            ₹15,000
Net receivable                         ₹5,000
```

Collection limit ₹5,000 net entitlement hai, ₹20,000 gross nahi. Commission source Office cost ₹15,000once; it does not manufacture an outgoing cash transaction. Original supporting documents pending ho sakte hain while legitimate declaration and actual collection save remain available.

Three independent concepts:

- **Deal/source meaning:** gross, terms, net entitlement and declared underlying commercial transaction.
- **Settlement:** actual money received or valid entitlement adjustment; pending amount.
- **Evidence/checking:** original supporting proof and verification state.

Financial closure≠source evidence verified. Unverified document≠cash never received.

## 2. Collection form and saved record decisions

| ID / Control or fact | Required behaviour | Report consequence |
|---|---|---|
| PC01 Deal choice | Correct company/authorised deal; party comes from that deal, not copied label alone. | Receipt register, party statement and supplier summary agree on party/source. |
| PC02 Receipt date | User-selected business date saved exactly; distinguish deal date from receipt date. | Monthly cash and collection register use receipt date. Old deal can be collected this month. |
| PC03 Amount | Positive money amount within current uncollected net entitlement, using source rounding. | Partial amount reduces pending exactly; final amount closes financial balance; no negative normal receipt used as undocumented correction. |
| PC04 Cash mode | Explicit actual cash, with source-linked company cash/custody owner. No bank credit. | Cash ledger/custody balance increases, bank unchanged, mode remains Cash after reopening and export. |
| PC05 Bank mode | Selected valid account mandatory; manual bank receipt needs recorded account identity. | Only selected bank credited; account name separate from channel/reference. |
| PC06 UPI mode | UPI preserved as channel; selected settlement bank mandatory. UPI is not automatically cash or a separate money store. | Bank credited, UPI breakdown increases; bank-register classification and UPI channel coexist. |
| PC07 Account choice | Correct selected account survives form interaction, saved record and reopening. No first-account fallback. | BankA/B totals and receipt report reflect exact selected account, not display-only choice. |
| PC08 Reference | Reference/UTR separately stored/displayed; it is not bank name or proof of bank reconciliation by itself. | Reference filter/detail and export consistent; duplicate-reference warning scoped to meaningful context. |
| PC09 Mode change before save | Stale incompatible state cleared/ignored. Cash selection cannot carry hidden bank credit; UPI cannot retain a cash financial target. | Result follows final explicit selection only. |
| PC10 Repeated save/retry | One accepted collection creates one receipt, one cash effect and one reduction of pending. | No doubledbankcredit after repeatedtap or delayedresponse. Ambiguousresult displays pending/knownoutcome, notinvitationtorebookblindly. |
| PC11 Evidence warning | Incompleteoriginalcommercialproof remains visible andnonblockingforlegitimatebookkeeping. | No blanketnewdeal/collectionblock; no fake“verified”badge afterpayment. |
| PC12 Financial guard | Duplicateeconomicreceipt andovercollection still prevented. Two concurrentpartialreceipts cannotexceednetentitlement. | Pending nevernegative because staleform amount; accountbalancescannotcreditrejectedreceipt. |

**Cash custody assumption:** cash must land in an existing explicit company cash/custody context. If that context cannot be identified, only the Cash submission gets a precise custody-source requirement; Bank/UPI and new deal entry remain usable. It is unacceptable to silently choose a bank, create a fictitious wallet, or save a cash receipt that no cash balance owns. Any missing cash-source selection experience is a narrowly scoped proposed addition requiring its individual decision.

## 3. Independent amount scenarios

Each scenario starts with its own explanatory ₹5,000 net entitlement. These are business examples, not an instruction to create transactions now.

| ID / Scenario | Expected deal result | Expected cash/bank result | Must not happen |
|---|---|---|---|
| CC01 All Cash₹5,000 | Received₹5,000,pending0,financiallyclosed. | Cashcustody+₹5,000; allbanksunchanged. | SavedmodeBank; fictional₹15,000commissioncashout. |
| CC02 All UPI₹5,000 toBankA | Received₹5,000,pending0. | BankA+₹5,000; UPIchannel₹5,000; cash0. | UPIreplacedwithBankasoriginalchannel, creditBankB, orcashwalletcredit. |
| CC03 All Bank₹5,000 toBankB | Received₹5,000,pending0. | BankB+₹5,000only; BankAunchanged. | Default-firstbank substituted. |
| CC04 Partial Cash₹2,000 | Received₹2,000,pending₹3,000,partiallysettled. | Cash+₹2,000only. | Dealclosedearly ormissing-paymentwarningforvalidremaining₹3,000. |
| CC05 Cash₹2,000 thenUPI₹3,000 toBankA | Twoactualreceipts,received₹5,000,pending0. | Cash+₹2,000,BankA+₹3,000; totalexternalinflow₹5,000. | BothreceiptsrelabelledBank; totalcash₹10,000byaddingmirror. |
| CC06 UPI₹2,000 toBankA thenBank₹3,000 toBankB | Received₹5,000,pending0. | A+₹2,000,B+₹3,000,channelUPI₹2,000/Bank₹3,000. | Secondreceiptcreditedtofirstbankorfirstchannel. |
| CC07 Cash selected, thenUPI+BankB before save | OneUPIreceiptonthefinalamount. | BankBcreditonly. | EarlierCashstateproducesanycashmovement. |
| CC08 UPI+BankA selected, thenCash before save | OneCashreceipt withvalidcustody. | Cashcreditonly; BankAunchanged. | Hiddenbank selection continuesfinancialeffect. |
| CC09 Reopen/switch deal andcollect | Currentdeal'spending/party/accountselectionvalidforcurrentreceipt. | Financialeffectonlycurrentdeal. | Priorform'sparty/deal/bank/modeleaksintonewsave. |
| CC10 Overcollection attempt₹5,001 | Notacceptedagainst₹5,000pending. | No receipt/cash/bank effect. | Saveextra₹1asaninventedadvancewithoutapprovedsourceworkflow. |
| CC11 Repeat same successful₹2,000save | Stillonereceiptandpending₹3,000. | Cash/bankincrease₹2,000only. | Retrycreatesanother₹2,000becauseUIresponsewaslate. |
| CC12 Two pending₹3,000 attempts against₹5,000 | Atmostvalidaggregate₹5,000; staleinvalidattemptclearlyrejected. | Onlyacceptedamountscreditaccounts. | Pending−₹1,000orunlinkedbankcredit. |

## 4. Date and period scenarios

| ID / Scenario | Expected report logic |
|---|---|
| CD01 Deal31January,receipt1February | Januarydeal summary showsnetentitlement; Januaryclosingpending₹5,000. Februarycollectionregister/cash showsactualreceipt; FebruaryopeningpendingincludesJanuarydeal. |
| CD02 Cash₹2,000 on31January,UPI₹3,000 on1February | Januarycash₹2,000 andpending₹3,000; Februaryopening₹3,000,UPIcollection₹3,000,closing0. No₹5,000allinJanuarybecause dealdate. |
| CD03 User changes receiptdate before save | Savedbusinessdate andallperiodreports honour finalselecteddate,notbrowser/defaulttoday. |
| CD04 Earlier-periodreport aftertoday'sfinalcollection | Earlierasofreport remains earlierresidual; currentdealclosedstatuscannotrewritehistoricalpaidstatus. |
| CD05 Same-daymultiplepartialreceipts | Stablechronologicalsourceordering; runningpendingmonotonicaftervalidreceipts; same-dateeventsnotmergedaway. |
| CD06 Backdated authorised correction | Sourceeffectiveperiod governsrestatedreport; correctionhistoryandrestatedbasisvisible. No changingreportdatealone withoutcashledgeragreement. |
| CD07 Invalid date or receipt before source eligibility | Clearbusinessvalidationapplicableonlythatentry; no silentdatefix orblanketnewdealblock. Legitimatelegacydeclaredopening handledonlybyexistingapprovedsourcecontract. |

## 5. Corrections, cancellation and closure

### Cancellation before collection

No actualmoneyhasmoved. The valid sourcecancellation can remove/contra thenetentitlement andcommissioncost onitsauthoriseddate. Reports showoriginalandcontra/history, pending becomes0onlywithmatchingentitlementreduction. It doesnotcreatebankrefundforunreceivedmoney.

### Cancellation after partial/full collection

Collected money cannot vanish. Original cash/bank receipts remain in the historical register. Apply the deterministic precedence in section16: without an authorised source entitlement adjustment, cancellation cannot change any balance; a mere request creates no refund liability. Once a supported entitlement reduction exists, any resulting excess collection is separately reported as a refund obligation until an actual source-backed refund settles it. No negative gross deal or invented outgoing cash is substituted.

### Wrong mode/account, right received amount

Financialentitlementsettledamountshouldnotdoublewhileaccountattributioniscorrected. Approvedtraceable correction moves/reverses thecash effect fromwrongsource tocorrectsource withlinkedhistory. IfAwascredited₹3,000butactualreceiptwasUPItoB, resultA−₹3,000 correction,B+₹3,000 correction, dealnetcollectedunchanged₹3,000. NoadditionalP2collectioncommission.

### Wrong amount

Correction/reversal mustexplaincashdeltaandpendingdelta; received₹3,000correctedto₹2,500 meanscash−₹500andpending+₹500unless₹500wasactuallyrefundedonanotherdate. Report-onlynumbereditunacceptable.

### Closure meanings

| State | Meaning |
|---|---|
| Financially open | Validnetentitlementstilluncollected. |
| Partially settled | Someactualcollection, positivepending. |
| Financially closed | Netentitlementsettledthroughvalidreceipts/adjustments. |
| Refund/adjustment pending | Originalcollectionreal; subsequentobligationnotyetresolved. |
| Evidence pending | Originalsupportingcommercialproof incomplete; independentoffinancialstatus. |
| Recheck required | Changedcheckedrecordneedsreview; notsecondexpense/collection. |

No “universally complete” conclusion follows merelyfromfinanciallyclosed.

## 6. Report-impact contract for every accepted collection

| Report / Experience | Expected change |
|---|---|
| Deal detail | Receivedtotal +acceptedamount; pending −acceptedamount; mode/account/custody/date visible onthatreceipt. |
| P2deal summary | Collection-throughcutoffchanges; gross/commission/netoriginalentitlement unchanged. |
| P2pending report | Sameamountreductionasofcutoff; olderdealnotdroppedfromopening. |
| P2receipts register | Onedatedreceipt withactualCash/UPI/Bankchannel andaccount/custody. |
| P2party statement | Chronologicalrunningnetpending changesonce; sumacrossdealsmatchespartyposition. |
| P2commission cost | No extra commissionbecause instalmentcollected. Original₹15,000costnotrebookedperreceipt. |
| Bankbook | Creditonlyactualselectedbank;Cashreceiptzero bankeffect. |
| Cash/custody ledger | Cashreceiptonly;Bank/UPInocashcredit. |
| Consolidatedcashflow | Externalreceipt countedonce; custodytransferlaternotanotherexternalcollection. |
| Companyreceivable view | P2componentreduces; unrelatedgovtretention/supplierduesunchanged. |
| Profit /otherincome /Current Status | No automaticgrossP2revenue orcommissioncashspendinvented. Onlyalreadyapprovedsourceincome/costrecognitioneffects, withfrozenmanagementformula respected. |
| Budget P2commission | Remainscommission-sourcebasis, not collectionamount. |
| Budget P2AmountSent | No automaticoutgoingamountfromincomingcollectionororiginalgrossdeal. |
| Effects & History | Actualreceipt/cashsource link andchanges; pendingdue notmissingpayment,unknowncommercialproof stillpending. |
| Export | Exactmode,account,custody,date,reference,amount andsamefiltersasreport. |

## 7. Previously stored Bank receipts are not proof of UPI acceptance

The preserved₹2,000+₹3,000journey isrecordedasBank initsacceptedsourceevidence. It canjustifybanksettlement arithmetic, nota claimthatCashandUPImodepersistencealreadywork. No historicreceiptis relabelledUPIjustto makecoverageappearcomplete.

The proposed result must separatelyestablishCashcustodybehaviour,UPIchannel+bankidentity,multiplebanks,mixedmodes,dateboundariesandmode-change-before-save. Untilthen thosebehavioursarenotcertifiedbytheBank-onlyjourney.

## 8. Approval boundaries

- PC/CC/CDitems defineindividuallyreviewablebusinessoutcomes; no livecheckorrunoccursintheplanningphase.
- Requiredcustody/accountsourcebinding mayneedanarrow UI/reportaddition later; no unrelatedpaymentintegration.
- Ordinarydeal/collectionentry remainsavailable; documentproofpendingdoesnotjustifyglobalblock.
- Source-backedcancellation/refund/correction cannotbe inventedfroma report-only request.
- Samecompany/sitepermission andnon-leakingreport/exportrules apply throughout.

## 9. Exact account balances, not only received/pending totals

Explanatory opening balances: BankA₹1,000, BankB₹2,000, company cash custody₹100. These are not new app records. Deal net entitlement₹5,000 from gross₹20,000−commission₹15,000.

| After event | BankA | BankB | Cash custody | Total liquid custody | P2received | P2pending | Office commission cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| Deal saved; no collection | 1,000 | 2,000 | 100 | 3,100 | 0 | 5,000 | 15,000 |
| Cash₹2,000 saved on31January | 1,000 | 2,000 | 2,100 | 5,100 | 2,000 | 3,000 | 15,000 |
| UPI₹3,000 toBankB saved on1February | 1,000 | 5,000 | 2,100 | 8,100 | 5,000 | 0 | 15,000 |
| Repeat of same successful save | 1,000 | 5,000 | 2,100 | 8,100 | 5,000 | 0 | 15,000 |

Required independent identities:

- Increase in liquid custody=₹5,000, not₹20,000.
- Actual external receipt volume=₹5,000; actual external payment volume created by these collections=₹0.
- Receipt count=2, not number of mirrors or number of save attempts.
- Januarycollection₹2,000; Februarycollection₹3,000; Januarypending₹3,000evenwhenviewedafterFebruary.
- UPIchannel total₹3,000; BankBcredit₹3,000; these are two dimensions of the same receipt and must not be added to make₹6,000.
- Officecommission remains₹15,000; no commission rebooking per instalment.

## 10. Source identity versus UI state

| Stage | Financial meaning |
|---|---|
| Form opened | No receipt, no bank/cash movement, no pending reduction. |
| Cash selected | Still no financial movement; incompatible bank state cannot determine later cash posting. |
| Changed toUPI/BankB | Still no movement; final intended channel/account clearly shown. |
| Accepted save | Exactly one receipt, one net entitlement application and one actual account/custody effect. |
| Response delayed or interrupted | Outcome is unknown to the screen, not permission to create another financial receipt. Reopen/retrieve identifies the existing accepted receipt or absence. |
| Save rejected | No receipt, cash movement or pending reduction; no partial financial success disguised as a complete failure. |
| Reopened detail/export | Shows the persisted source mode/account/date, not a default recomputed from the current form. |

The amount field, amount sent, receipt amount, commission and net pending cannot share a fallback value. “Bank” as settlement category and “UPI” as payment channel both need preservation: saving a UPIreceipt under a bank account does not justify changing its visible channel toBank.

Cash must be represented in the app's actual company cash/custody source. A namedwallet is used only if that was the actual receivingcustody; no arbitrary wallet is created. A missing cash-source experience is a narrowly scoped source-binding requirement—not a reason to disable Bank/UPI or all new deals.

## 11. Correction distinctions that reports must not collapse

### 11.1 Wrong account recorded, same actual collection

Suppose the ₹3,000UPI collection actually reachedBankB but was attributed toBankA. Correcting the attribution must restore Ato₹1,000 and Bto₹5,000 while keeping company liquid custody₹8,100, P2received₹5,000, pending0 and receipt economic count2.

- The source correction links original wrong attribution and correct attribution.
- Account-level bookkeeping adjustment is shown as reclassification, not an additional₹3,000external collection plus a fictitious₹3,000refund.
- This differs from a **real later bank transfer** A→B: that transfer is an actual internal movement; the original receipt account must still reflect where money originally arrived.
- Same-amount opposite postings without linked purpose are insufficient evidence that a correction is right.

### 11.2 Receipt amount was overstated

If actualUPI was₹2,500ratherthan₹3,000, the valid correction reduces BankBcredit by₹500 and P2received from₹5,000to₹4,500; pending rises₹500 because the originalnetentitlement remains₹5,000. Commission unchanged. The correction's effective date determines restated period figures; recorded history remains.

### 11.3 Actual cash returned after a valid receipt

Actualrefund₹500 has its own bank/cash date and source. Its effect on receivable depends on the authorised business reason:

- **Reversal of collection, entitlement unchanged:** netcollected−₹500, pending+₹500.
- **Commercial entitlement reduced by₹500 with matchingrefund:** entitlement−₹500andnetcollected−₹500; pendingmaystay0.
- **Deal cancelled after collection:** collectedcash remainshistorical; refundobligation is a liability until actualrefund. It must not be presented as freshamountreceivablefromtheparty.

This plan does not invent automatic cancellation terms, proportional commission refunds or a new refund service. Section16 fixes which evidence takes precedence: keep the existing balances when no authorised adjustment exists; recognise a refund obligation only from a supported entitlement reduction; recognise actual outgoing cash only from an actual refund source. An unsupported request remains an unresolved request, not an invented liability or zeroed collection.

### 11.4 Wrong date

Receipt date correction shifts its period cash and collection placement coherently. Changing only the receipt table date while bankbook remains ontheolddate is an unresolvedinconsistency. Dealdate remainsunchanged. Historicalstatement identifies whether it is source-restated or asoriginallyrecorded.

## 12. Permissions and evidence outcomes

- UserallowedforBankAonly cannot creditBankBthrougha hidden/staleformvalue. A permissiondenial leaves allbalancesunchanged.
- DealbelongingtoOfficecannotbe exposedwithwholedealamountstoanunrelatedsite-onlyuser merelybecause a receiptappearsinagenericreport.
- Company-level owner can viewthe full custody bridge. A site-only user gets only authorised source amounts; a generic bank selector cannot revealhiddencompanybalances.
- Evidencependingdoesnotmean missingcash. An unsupportedcommercialsource remainslabelledpendingevenafter the₹5,000hasbeenfullyreceived.
- Cash/UPI coverage is not certified by the existingBank-only savedjourney. Thisdocument specifies the expected outcomes without claiming the live flows have been exercised.

## 13. Paise-level commission and collection limits

Percentage commission is calculated on the saved contractual base using the existing financial rounding convention, not rounded to whole rupees for the form. Net entitlement is gross minus that saved commission; receipt limits use the same exact money value shown in the detail and report.

Example: gross₹10,001, commission2.75% gives unrounded₹275.0275 and two-decimal commission₹275.03; net collectible₹9,725.97. A display rounding commission to₹275 and permitting₹9,726 would allow₹0.03overcollection.

- Partial₹1,000.01 followed by₹8,725.96 exactly settles₹9,725.97.
- If₹0.01remains, the financial state remains partially settled unless an explicit authorised adjustment exists. A display rounded to whole rupees cannot silently close it.
- Total receipt allocation equals actual account/custody movement to source precision; no arbitrary tolerance writes off a remaining amount.
- Changing commission terms after receipts must not retrospectively make existing cash invalid or fabricate a refund. Any allowed contractual adjustment needs its own dated source effect and report explanation.

## 14. Exact January/February opening and closing statements

These derive only from the section9 example; assume no other movements, no internal transfers and no other deals. Each account equation is `opening + actual inflow − actual outflow = closing`.

| Period / store | Opening | Actual external in | Actual external out | Closing |
|---|---:|---:|---:|---:|
| January / Bank A | 1,000 | 0 | 0 | 1,000 |
| January / Bank B | 2,000 | 0 | 0 | 2,000 |
| January / cash custody | 100 | 2,000 | 0 | 2,100 |
| January / consolidated | 3,100 | 2,000 | 0 | 5,100 |
| February / Bank A | 1,000 | 0 | 0 | 1,000 |
| February / Bank B | 2,000 | 3,000 | 0 | 5,000 |
| February / cash custody | 2,100 | 0 | 0 | 2,100 |
| February / consolidated | 5,100 | 3,000 | 0 | 8,100 |

| Period | Opening pending | New net entitlement | Collections | Entitlement adjustments | Closing pending | Economic receipt count |
|---|---:|---:|---:|---:|---:|---:|
| January | 0 | 5,000 | 2,000 | 0 | 3,000 | 1 |
| February | 3,000 | 0 | 3,000 | 0 | 0 | 1 |

The repeated successful save contributes0 to February inflow and0 to receipt count. A January cohort report may show cumulative receipts5,000 **through February1**, but must still label January period receipts2,000; those two columns cannot share an unlabelled “received” heading.

## 15. Same closing cash can conceal four different corrections

Each branch below is independent; do not apply one branch after another. Unless a row explicitly states a wrong recorded account, the baseline is BankA1,000 / BankB5,000 / Cash2,100, net entitlement5,000, collected5,000 and pending0.

| Branch and after-event state | Bank A | Bank B | Cash | Liquid total | Net entitlement | Net collected | Pending | External receipt / refund volume |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Attribution branch: wrong recorded account before correction | 4,000 | 2,000 | 2,100 | 8,100 | 5,000 | 5,000 | 0 | 5,000 / 0; account attribution wrong |
| Attribution corrected to actual original Bank B | 1,000 | 5,000 | 2,100 | 8,100 | 5,000 | 5,000 | 0 | 5,000 / 0; correction is not new cash |
| Real-transfer branch: actual original receipt to A, before transfer | 4,000 | 2,000 | 2,100 | 8,100 | 5,000 | 5,000 | 0 | 5,000 / 0; original A attribution correct |
| Actual later internal transfer A→B3,000 | 1,000 | 5,000 | 2,100 | 8,100 | 5,000 | 5,000 | 0 | 5,000 / 0; internal sides3,000 each separately |
| Amount correction: actual UPI was2,500, not3,000 | 1,000 | 4,500 | 2,100 | 7,600 | 5,000 | 4,500 | 500 | Corrected actual receipts4,500 / refunds0 |
| Actual refund500 from B, original entitlement unchanged | 1,000 | 4,500 | 2,100 | 7,600 | 5,000 | 4,500 | 500 | Original receipts5,000 / actual refund500 |
| Entitlement reduction500 and actual refund500 from B | 1,000 | 4,500 | 2,100 | 7,600 | 4,500 | 4,500 | 0 | Original receipts5,000 / actual refund500 |

All branches retain the two original economic receipt identities; an amount correction changes the supported amount of one identity, not the number of receipts. A refund is a separate outgoing event, a real transfer a separate internal event, and attribution correction an auditable reclassification. Before any allowed entitlement reduction is matched by its actual refund, the excess collected amount is a refund obligation, not a negative receivable hidden by clamping pending to0. Commission stays15,000 in these examples unless a separately supported term adjustment exists. Original proof can remain pending in every branch.

Missing native support for any branch means **explicitly unavailable / correction pending** in a later review. This planning table does not approve building a refund service or altering historical sources.

## 16. Deterministic cancellation/refund precedence

Use this order for report interpretation; it does not add a source action:

1. Identify valid original entitlement, accepted cash receipts and existing dated source corrections. A cancellation request, missing proof or unchecked flag is not itself a financial event.
2. Without an authorised entitlement-reduction source, retain original entitlement/collections/pending; state **cancellation unavailable / request unresolved**. Do not manufacture refund liability or receipt reversal. This is the default for an unsupported collected-deal cancellation.
3. If an authorised dated commercial adjustment reduces entitlement, report the new entitlement and any excess received as **refund obligation**, with zero bank effect at this stage. If the native source cannot express this fact, it remains unavailable for recording; the report cannot create it.
4. Only actual source-linked refunds change cash and net retained collections on their own effective date. Their effect is matched to the preceding supported reason: unchanged entitlement reopens receivable; reduced entitlement settles a refund obligation.
5. Commission adjustments require their own supported commercial term; never infer proportional refunds. Evidence and checking remain independent throughout.

For valid source-supported events, define `N = effective net entitlement`, `S = actual receipts − actual refunds`, and `X = N − S`. Collectible pending is X when X≥0. When a supported reduction makes X<0, show collectible pending0 and refund obligation−X **separately**. An unexplained S>N after a normal save is an inconsistency, not automatically an approved refund obligation; it must not be concealed by clamping X to0.

| Source facts in order | N | S | Collectible pending | Refund obligation | Cash effect of this step | Report state |
|---|---:|---:|---:|---:|---:|---|
| Original net5,000, actual collection2,000 | 5,000 | 2,000 | 3,000 | 0 | +2,000 | Partially collected |
| Cancellation requested, no authorised source change | 5,000 | 2,000 | 3,000 | 0 | 0 | Same financial position; request unresolved |
| Separately supported full entitlement cancellation effective | 0 | 2,000 | 0 | 2,000 | 0 | Cancelled entitlement; refund outstanding |
| Actual partial refund500 against that obligation | 0 | 1,500 | 0 | 1,500 | −500 | Refund partly settled |
| Actual remaining refund1,500 | 0 | 0 | 0 | 0 | −1,500 | Financially settled; original receipt/refunds retained |

The last three rows are conditional illustrations of **existing valid source support**, not assertions that a cancellation/refund feature exists or is approved to build. Original gross and commission history remain visible. Supporting commercial evidence can still be pending after all financial balances reach zero.