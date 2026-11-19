# SitePe — Deep Report Logic, Source Effects aur Cash/UPI Decision Plan

SitePe ki financial aur operational reports ke liye event-by-event business equations, source ownership, period balances aur custom-formula justifications ka detailed proposal.
Abhi deliverable sirf calculation-level planning hai: application coding, live report checking, financial entries, data cleanup aur source corrections is approval ka part nahi hain.

## Who it's for

- Owner/finance head: har reported rupee ka business meaning, source aur difference samajhne ke liye.
- Accounts/payroll team: cash, cost, due, advance, withholding, retention aur settlements ko independently reconcile karne ke liye.
- Site/store/equipment team: actual quantity, carrying value, transit, consumption, original site allocation aur future material need ko distinguish karne ke liye.
- Reviewer/checker: source correctness, report arithmetic, financial closure aur supporting-evidence completeness ko alag decisions rakhne ke liye.

## Core features and experience

### 1. Is revision mein “deep” ka exact meaning

Sirf “supplier dues check honge”, “bank totals match honge”, “salary reports reconcile honge” ya report names ki list enough nahi.

Is proposal mein har financial story ke liye ye fixed hai:

1. **Event hua kya:** cash move, liability create, liability release, advance application, expense recognition, valuation adjustment, physical movement, ya sirf review-state change?
2. **Har affected balance ka equation:** bank/cash, payable, held retention, tax liability, advance, prepaid interest, funded principal, stock quantity/value, income/cost.
3. **Zero-effect obligations:** release/recovery/lien/checking jaise events se kya bilkul nahi badalna chahiye.
4. **Date and scope:** period activity, historical cutoff, origin cohort aur current operational state ke separate meanings.
5. **Source ownership:** one actual event ke several screens/mirrors ko once kaise count maana jayega.
6. **Counterexample:** wrong logic se kaunsa believable-but-wrong result aayega, even when closing balance matches.
7. **Har report ki exact output quantities:** columns, grain, calculation, denominator, positive/negative meaning, unknown values and comparison boundaries.
8. **Preserve/correct/build recommendation:** approved custom formula aur stale shortcut mein clear difference; no blanket “canonicalise everything”.

### 2. Detailed calculation documents — proposal ke binding parts

| Document | User-deciding content |
|---|---|
| [Event-Level Decision Book](deep_logic_contracts.md) | Full retained-invoice, govt receipt, salary/advance, loan, FD/BG, stock/fuel/transfer, equipment, P2, Work Programme and Budget equations; dated before/after balance tables; whole-company profit/cash bridge. |
| [175 Report Calculation Sheets](deep_report_sheets.md) | Har existing named report ka row meaning, exact returned quantities, dates, boundary cases and specifically proposed completion. Earlier short catalogue rows ko ye calculation sheets supersede karti hain. |
| [Resolved Custom Formula Decisions](deep_custom_decisions.md) | Current Status ka proposed source-cost interpretation versus historical cash-salary comparison; Field Gross versus Source Gross; all41Insights recommendations; S10A period-vs-closing bridges; Company Analysis and budget dependencies. |
| [Cash/UPI Collection Contract](collection_logic.md) | Cash/Bank/UPI mode, actual receiving account/custody, January/February opening/closing, retry, corrections, refunds and per-report impacts, with account balances after every event. |
| [Custom Field Register](custom_report_logic.md) | Current Status fields,41Insights indicators,45Company Report fields, dynamic company cards, budget categories and embedded views as individual decision IDs. Revised recommendations above resolve its earlier conditional descriptions. |

No document is evidence that live data or application reports have already been checked. The numbers are explanatory business examples, not newly created transactions.

### 3. Approval model

**Har report ka alag decision** is preserved. A report may be approved to preserve its meaning, correct a specifically wrong source interpretation, or add a specifically missing decomposition. Another report does not inherit permission to change its meaning merely because it shares some inputs.

- A shared source fact must remain mathematically consistent; that does not make every report's headline formula identical.
- Changing “Cash Paid” into “Earned Cost” is a meaning change, not a cosmetic fix.
- Making a source match its already-approved meaning—such as actual loan accrual instead of future projected interest—is not licence to change other custom equations.
- Financial source correction and report correction are separate decisions. No report-only balancing entry is allowed.
- Individual decisions are made in the planning proposal; no new in-app approval module is being proposed.

### 4. Authority rules: what is preserved, what is not blindly preserved

1. Latest explicit user rule and approved source-specific amendment take precedence.
2. P2 net settlement, retained-invoice liability split, earned/prepaid loan-interest contract, original salary allocations, explicit govt deduction/retention classification and funded FD release rules govern their facts.
3. Specific current Work Programme guide governs: **NO BOQ**, overlapping stages, independent stage-month plan and achieved quantities.
4. Custom Current Status transfer signs, non-bill Total Cost, Office treatment and management-ratio definitions are not replaced by generic accounting preferences.
5. A frozen definition does not make an old TODO, guessed source, current-master lookup or projected future amount a correct business fact.
6. Conversely, a new source contract does not authorise quietly changing a frozen metric's meaning. A changed interpretation is named, explained by an exact bridge and individually approved.
7. Standard tax assumptions cannot override the user's permanent-deduction default or a source's explicit recoverable/earned/deferred classification.

### 5. Important corrections to the earlier planning draft

#### 5.1 FD principal release needed an unambiguous definition

**Gross principal released** is not the same as **net principal cash returned**.

Funded principal100; gross release40; interest2; loss1:

```
Cash received        = 40 + 2 − 1 = 41
Principal remaining  = 100 − 40  = 60
Interest income      = 2
Principal loss cost  = 1
```

Remaining59 would subtract loss twice. Record-only100 adds no funded asset/cash. An active lien60 consumes the entire remaining60 and prevents treating it as freely withdrawable.

#### 5.2 Govt retention cannot use one formula for every source variant

Default: gross1000/permanent deductions30/deferred retention100 → cash870, recognised revenue900, expense30. Later deferred-retention collection100 adds cash100 and recognition100.

Explicitly earned retention100 is different: revenue was already earned at origin; collecting100 later creates no second revenue. Writing off deferred retention does not create a second loss on never-recognised revenue; writing off an earned receivable does affect cost/loss.

Recoverable tax20 is an asset until valid refund/writeoff, not permanent expense20. No invented tax-offset event substitutes for an actual source-supported settlement.

#### 5.3 Work Programme baseline and remaining procurement gap must both survive

Target480, executed100, currentstock200:

- Existing inventory-match baseline: `stock−target = −280`.
- Remaining need: `target−executed = 380`.
- Remaining procurement gap: `stock−remaining = −180`.
- Execution variance: `executed−target = −380`.

These answer different questions. Forcing all screens to show−180 would destroy the baseline and execution meanings.

#### 5.4 Cost and cash cannot hide behind the same salary label

Januarygross100.01, originalallocationA50/B50.01, Januarypaid40, Februarypaid60.01:

- Earned-cost report: January100.01, February0.
- Cash/budget salary report: January40, February60.01.
- Januaryclosing due60.01; Februaryopening60.01 and closing0.
- Today's staff reassignment does not alter any of those historical site amounts.

The proposed source-cost Current Status uses earned payroll for supported new sources; a retained cash-salary management comparison is explicitly named and bridged, not passed off as the same cost metric.

### 6. Example of the required depth: retained supplier invoice

For gross invoiceG, withholdingW, retentionR, allocated settlementP, retention releasedL and tax remittedT:

```
Supplier total liability = G − W − P
Retention still held    = R − L
Supplier payable now    = G − W − R + L − P
Tax liability           = W − T
Invoice cost            = G
```

**Supplier liability = payable-now + retention-held.** A release changes those two sub-balances, not bank, total supplier liability or expense.

ExampleG1000/W20/R100; advance200 applied; laterpayments300+380:

| Position | Payable now | Held retention | Supplier total | Tax due |
|---|---:|---:|---:|---:|
| After advance application | 680 | 100 | 780 | 20 |
| After later payments680 | 0 | 100 | 100 | 20 |
| Release40, before payment | 40 | 60 | 100 | 20 |
| Pay40 | 0 | 60 | 60 | 20 |
| Release/pay remaining60 and remit20 | 0 | 0 | 0 | 0 |

Full final bank outflow1000 = suppliercash980 + taxremittance20. Invoicecost1000once. Payment/release/remittance do not create another1000expense. January period bill-minus-cash800 and true supplier liability780 differ by withholding20; that is a justified difference, not an error to hide.

### 7. Example: a correct net number can still conceal a wrong journey

P2gross20,000−commission15,000=net5,000.

| Description | Gross cash inflow | Gross cash outflow | Net cash |
|---|---:|---:|---:|
| Wrong gross-up story | 20,000 | 15,000 | +5,000 |
| Correct actual collection | 5,000 | 0 | +5,000 |

Only comparing closing bank balance misses the entire error. Reports must also agree on actual source, gross inflow, gross outflow, receipt/payment counts, commission cost basis and account/custody identity.

Supporting commercial evidence may still be pending. That must not block legitimate deal/collection recording, nor be relabelled verified merely because cash was received.

### 8. Whole-company result: why three “totals” correctly differ

The detailed Event Book fixes every input in a small company illustration. Derived results are:

| Metric | Expected value | Meaning |
|---|---:|---|
| Net actual cash movement | 738 | Actualexternalreceipts966−actualexternalpayments228. |
| Current Status, historical cash-salary comparison | 632 | Custom Part-B structure with salarypaid40. |
| Current Status, proposed earned-source interpretation | 572 | Same structure with salaryearned100. |
| Full source net contribution | 563 | Recognisedrevenue952−complete sourcecost389. |

Exact bridges are required:

- 632−572 = unpaid earned salary60.
- 572−563 = accrued loaninterest8 + FDprincipal loss1 outside the fixed Part-B components.
- Cash738→contribution563 is decomposed into principal returned, P2collection recognition difference, unpaidbillcost, earned-but-unpaid salary, noncashcommission, interestaccrual and FDloss. No generic “other adjustment175”.

Custom Field Gross532 and source Gross Contribution519 also have an explicit13bridge: Officeoverhead21 excluded, companyinterest8 included. Subtracting thatinterest again when bridging Field Gross to Net Profit would be wrong.

The illustration demonstrates the declared source basis, not a claim that missing commercial revenue evidence can be invented. In particular, P2collection does not automatically create grossP2revenue.

### 9. What is specified for every report

The175Calculation Sheets define the following individually, not just through a generic promise:

- Row grain: bill, billline, settlement, party/site, staff/month/site, item/unit/position, instrument or stage/month.
- Financial/quantity fields returned and exact relationship between them.
- Window activity, closing cutoff, origin cohort or current-state population.
- Original opening and dated signed movements.
- Native event ownership versus mirror/allocation rows.
- Specific exclusions: principal, advances, transfers, repeated expense/receipt representations, forecast interest and unsupported rates.
- Gross balances before optional netting: payable and advance, accrued-unpaid and prepaid, exposure and funded assets.
- Source-specific cancellations, partials, returns, releases, refunds and reversals.
- Same-scope comparisons and deliberately different metrics.
- Proposed missing detail: not a new financial transaction.

Coverage remains existing Quick26, Comprehensive59, Detailed13, Expense9, Inventory10, P2-5, FD/BG6, Roznamcha5, Transfer10, WorkProgramme10, Salary7, CTC3, Legacy9 and Source3. **175entrypoints does not mean175new reports or175independent accounting systems.**

In addition, the custom register covers Current Status fields,41Insights indicators,45Company Report fields, dynamic company analysis, Budget and embedded dashboards/exports. Same-name metrics are not assumed to have the same meaning.

### 10. Required handling of incomplete information

| Situation | Required report result |
|---|---|
| Knownzeroactivity | Zero, with valid scope/date. |
| Knowncost100 plus one unvalued material source | Knownsubtotal100, incomplete coverage; no fabricated amount or certifiedtotal100. |
| Unauthorisedsite/account | No amount/count/denominator leakage; restricted state where appropriate. |
| P2financiallysettled, originalproofmissing | Settled financial balance plus evidencepending. |
| Loanprincipal0, prepaid61.50 | Principalclosed but refundableasset61.50open; notallsettled. |
| Billcurrentdue0, retention100/tax20 | Immediatepayable0, retained100, tax20; journey notfullyclosed. |
| Transferaccepted15/20 | Accepted15, remainingtransit5; notmissingentirereceiptandnotfullydelivered20. |
| Manualbudgetoverride differsfromsource | Sourceactual, planningactual andoverridegap separately; no actualexpensecreated. |

Where evidence is unavailable, the plan fixes the behaviour as unavailable/limited. It does not leave an implicit choice to invent a financial fact later.

### 11. Cash/UPI exact expected experience

With Bank A opening ₹1,000, Bank B opening ₹2,000 and Cash opening ₹100:

1. Deal ₹20,000−₹15,000 creates net pending ₹5,000, no cash movement.
2. Cash collection ₹2,000 raises Cash to ₹2,100, leaves both banks unchanged, pending ₹3,000.
3. UPI collection ₹3,000 to Bank B raises B to ₹5,000, leaves A at ₹1,000 and Cash at ₹2,100, pending zero.
4. Repeating the same successful save does not change any amount or event count.
5. January31/February1 split preserves January pending ₹3,000 and February opening ₹3,000.
6. Changing mode before save uses the final mode/account only; reopened source, detail and export show the persisted facts.
7. Wrong account attribution, actual bank transfer, amount correction and actual refund are four different business events with different report effects.

This is manual recording of already received money. No new payment gateway or UPI initiation service is proposed.

### 12. What would be built later, only if individually approved

- Correct source-based period and as-of calculations where a report contradicts its approved contract.
- Missing current/held/tax/advance/prepaid/recognition splits and complete source detail.
- Formula/component and legitimate-difference explanations attached to the existing report experience.
- Correct matching filters and full-versus-subset totals across headline, drilldown and export.
- Narrowly missing Cash/UPI account/custody binding or persistence behaviour, without blocking unrelated work.

No blanket rewrite, invented invoice, new tax rule, replacement accounting convention, backdated cash, forced master allocation, new BOQ/depreciation/attendance system or universal “complete” certificate.

## User flow

### Planning decision

1. Select the report/field by its stable ID and business name.
2. Read its exact calculation sheet and the relevant event balance table.
3. See what should remain unchanged and what specifically needs different meaning/source/detail.
4. See the expected numerical result and bridge to related reports.
5. Decide that report's preserve/correct/addition scope independently.

### Later approved report experience

1. Open an authorised report with clear period/cutoff and source basis.
2. Read headline amounts with gross balances, not misleading net-only summaries.
3. Open component detail, then original source/event/correction history.
4. See justified timing/classification differences separately from unresolved inconsistencies.
5. Export the same population, basis, scope and precision—full filtered result or current page explicitly named.

## UI/UX feel

- Existing SitePe financial and operational layout is retained; this is not a cosmetic redesign.
- Money, quantity, percentage points, ratios, counts, exposure and forecasts use distinct labels and units.
- Bank account, payment channel and reference remain separate visible facts.
- Each report exposes a concise calculation/basis and source breakdown without asking operators for duplicate reconciliation entries.
- Mobile keeps amount, date, source and actions readable; wide financial tables do not hide critical balances.
- Current Status and custom indices do not visually masquerade as physical cash or statutory profit.
- Explained difference, missing data, restricted data, review pending and actual inconsistency have distinct states.

## Implementation phases

### Phase 1 — MVP now: calculation-level planning only

Complete the event equations, numerical balance histories, 175 report calculation sheets, custom-field recommendations and Cash/UPI outcomes in this proposal. No application building or live report checking occurs in this phase. The revised documents replace the earlier catalogue-level descriptions as the governing plan.

### Phase 2 — separately approved, report-wise reconciliation review

Use individually approved contracts to distinguish correct source amounts, wrong source interpretation, wrong date/scope, missing detail, legitimate basis difference and unsupported fact. Financial reconciliation and original-evidence verification remain separate. This phase does not automatically authorise financial source changes.

### Phase 3 — only individually approved corrections and missing behaviour

Implement accepted report corrections and Cash/UPI behaviour. Changes to a custom metric's meaning remain explicit and version/basis-labelled where required. Source correction receives its own scope; a report discrepancy does not authorise invented entries or data deletion.

## Assumptions

1. **No coding and no live report checking now.** Detailed proposal approval is not blanket permission to change all report formulas.
2. All named existing reports, custom KPIs, ledgers, detail views, exports and Budget are included; no new financial products or services are inferred.
3. Latest source-specific rules outrank older generic examples/TODOs. User-defined management formulas remain separately protected.
4. The recommended source-cost Current Status uses earned new-payroll cost; retaining the cash-salary historical interpretation is an explicitly labelled comparison, not silent parity. This specific meaning decision is separately approvable.
5. Source-recognised govt income uses earned/deferred classification; default permanent deductions remain cost. No guessed tax jurisdiction, rate or refund entitlement.
6. Cash has an actual existing company custody context; a named wallet is used only when it actually received the money. Missing Cash source binding is narrow, not a global P2 block.
7. Company/site permissions, historical allocations, genuine opening balances and source history remain protected. No inferred site allocation for unallocated opening.
8. Source currency, configured business dates/FY and recorded precision remain authoritative; rupee examples are illustrative only. Cross-currency amounts are not added without source conversion.
9. Percentages with zero denominator are non-comparable by default; frozen zero-display contracts retain a no-observations explanation rather than claim performance.
10. Proposed operational parameters where no stronger configured rule exists: ageing1–30/31–60/61–90/over90days; inactivity/deadstock90days; delayedtransfer7days. Actual contractual due dates take precedence.
11. Proposed held-value ABC bands80/15/5 rank known positive carrying values from largest to smallest. An item whose preceding cumulative share is below80% belongs to A, below95% to B, otherwise C. Unknown/negative positions are separately identified, not silently valued at zero.
12. Work Programme30/60/90day forecast uses declared calendar-day proportion of monthly plan when a finer plan is absent. No invented actual progress, stock reservation or BOQ.
13. Bank reconciliation means internal actual-source-to-book reconciliation unless real external statement evidence exists. No bank feed or payment gateway integration assumed.
14. Cash/UPI coverage is not certified by the existing Bank-only saved journey. This proposal states expected outcomes, not claimed live verification.
15. Revised calculation documents govern where earlier planning wording was ambiguous, especially gross FD principal release, earned/deferred retention and cash-versus-earned payroll. Earlier IDs remain for individual decisions.
16. No new deletion, source certification, capacity claim, storage/backups activation, statutory filing, auth change or adjacent module is part of this proposal.

## Phase 1 delivery record — calculation documents only

The [completion and offline-validation record](phase1_completion.md) records the delivered scope and corrections to the draft. All175 calculation sheets and their175 individual date/population entries are present, along with180 custom field/view decisions and41 resolved Insights recommendations. F07 Profitability Analysis was the missing existing catalogue sheet; no new application report was created. The revised Cash/UPI contract specifies deterministic cancellation/refund precedence without proposing a new refund service.

Document arithmetic/count/link validation is complete. No live report checking, application coding, source correction or financial entry occurred. Phase2 and Phase3 remain separately scoped as described above; this delivery does not approve every metric change for implementation.
