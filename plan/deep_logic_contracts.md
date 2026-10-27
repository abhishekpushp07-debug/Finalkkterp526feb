# SitePe Report Logic — Event-Level Decision Book

**Planning revision: depth means a report's answer can be derived independently from business events, not from another dashboard's total.**
Illustrations below are mathematical examples only. No entries are being created, reports run, balances checked or source records changed.

**Phase 1 scope:** completed calculation specification and offline arithmetic review only. Recommendations remain individually scoped; neither this document nor the plan approval authorises application changes, financial source corrections or Phase 2 live checking.

## 1. What a report must prove

A report is not justified merely because it has a formula or agrees with another report. The following questions must have separate answers:

1. What changed in the business: entitlement, cash custody, liability maturity, physical stock, valuation, expense recognition, or only a verification state?
2. Which original event owns that change? Which records are only its display/accounting mirrors?
3. On which business date does that particular change become effective?
4. Which site owned it when it happened? Which account actually moved?
5. What should remain unchanged?
6. What are opening, movement and closing on each affected balance separately?
7. Why should this report equal another report—or why should it deliberately differ?

**A zero final balance is not sufficient proof.** P2 with ₹20,000 invented receipt and ₹15,000 invented payment has the same net cash as a real ₹5,000 receipt. Both close at +₹5,000; only the latter has the correct gross inflow, gross outflow, bank source, payment count and collection story.

Likewise, two reports reading the same wrong amount can agree perfectly. Expected values are therefore derived from the source event contract first. Report-to-report agreement is secondary.

## 2. Exact time and population contract

### 2.1 Four questions that must not share one unlabelled date filter

| View | Population | Example |
|---|---|---|
| Period activity | Events whose own effective date lies between selected start and end, inclusive. | February salary payments include payment of January salary. |
| Closing position | Valid opening plus every applicable event through cutoff. | February P2 pending includes an unpaid January deal. |
| Origin cohort | Documents originating in a selected period, with their later settlements measured through a separately stated cutoff. | January invoices and collections through March. |
| Current operational state | Present eligibility/status, explicitly labelled current. | Current unchecked backlog or active-site count. |

A receipt must not require both deal date and receipt date to be in February to appear in February cash. A January invoice fully paid in March remains unpaid in a January-as-of position. “Current paid amount” on the invoice is not January evidence.

### 2.2 One precise opening rule

For a balance measured at the start of interval `[A,B]`:

**Opening(A) = explicit source opening + signed effective movements strictly before A.**

**Closing(B) = Opening(A) + signed effective movements from A through B.**

Master opening is counted once. A generated opening line representing that same master opening is not another balance. If opening exists only company-wide and has no historical site allocation, it remains separately unallocated; selecting Site A cannot assign all of it to Site A.

### 2.3 Correction is not deletion of history

- January payment ₹200, reversed in February: January paid ₹200; February cash credit/refund ₹200 where reversal actually represents cash reversal; cumulative signed payment becomes zero.
- Merely correcting account attribution of the same receipt must not claim a new external receipt. It is a reclassification, with old and new account effects linked.
- A financial correction effective January restates January; its later recording date and reason remain visible. It must not be mixed with an “as originally recorded” claim.
- Changing checked status does not create, reverse or date-shift cash/cost. Changing business amount may require rechecking but still needs the proper financial effect.

### 2.4 Filters must not change what a number means

Bank account filter means the selected real account. Party filter means the source party relationship. Historical site filter means original source allocation, not current master assignment.

A source amount split between sites is filtered at the allocation share—not by selecting the full source because one allowed site appears somewhere on it. For a ₹100.01 salary with Site A ₹50 and Site B ₹50.01, a company-authorised actor selecting A sees ₹50, not ₹100.01. This selection does NOT relax record visibility: where the existing policy requires access to every allocation site, an actor authorised only for A cannot inspect that mixed A+B source or receive its hidden amount/count through a subtotal. Apply record eligibility first, then the selected allocation; never infer a hidden B amount by subtracting visible A from an exposed full source.

Company-wide physical bank balance cannot be split into trustworthy site bank balances without source-supported opening attribution. A site-only cash report therefore shows **site-attributed movements**, not a fabricated full bank balance. Permission restrictions apply to amounts, counts, denominators, rankings, history and exports alike.

## 3. Event ownership and deduplication: what counts once

| Business event | Financial owner | Other representations | Correct counting unit |
|---|---|---|---|
| One salary payout | Actual salary payout source | Main-payment entry, bank-book line, salary allocation rows | One cash payment; possibly several site shares summing to it. |
| One loan repayment | Loan repayment split | Main payment and schedule application | One cash debit; principal and interest are components, not two more payments. |
| One govt settlement | Source-linked settlement cash representation | Receivable event/history and original receipt detail | One bank credit; the receivable application is not another receipt. |
| One P2 collection | Actual deal receipt | Bank/cash effect and party statement line | One external collection; no gross-up to deal face value. |
| One stock inward | Actual physical receipt | Challan, linked bill, GRN view | One quantity inward; payable recognition may be a different event. |
| One wallet transfer | Dated custody transfer | Source debit and destination credit | One transfer volume, two account sides, zero external company movement. |
| One FD release | Dated gross principal release with interest/loss split | Bank movement and income/cost detail | One actual bank credit; original principal, interest and loss are components. |
| One expense | Its independently recognised cost source | Payment/bank/source history | One cost; payment settles or accompanies it without another cost. |

Deduplication needs the declared source relationship, not matching date+amount. Two genuine ₹500 payments on the same day remain two payments. One ₹500 source with two mirrors remains one payment. An unlinked suspected duplicate is a discrepancy, not silently dropped.

**Critical direction rule:** a payment to a party named “lender”, “staff” or “supplier” does not by itself establish cost classification. Purpose and source contract decide. Principal, advance and deposits do not become expense merely because the recipient is not classified as supplier.

## 4. Supplier/labour/subcontract bill — liability and settlement contract

### 4.1 Independent balances

For one invoice, through cutoff D:

- `G` = recognised gross invoice face after valid face-value corrections.
- `W` = explicit tax withheld from supplier entitlement.
- `R` = originally held retention, adjusted only through valid original-term corrections.
- `L(D)` = net retention amount released from hold through D.
- `P(D)` = actual cash/advance settlement allocated to this invoice through D, net of dated allocation reversals.
- `T(D)` = actual withholding tax remitted through D, net of valid remittance reversals.

```
Supplier total liability  = G − W − P
Retention still held     = R − L
Supplier payable now     = G − W − R + L − P
Tax liability            = W − T

Supplier total liability = Supplier payable now + Retention still held
Recognised invoice cost  = G                 [existing invoice-cost convention]
```

These are not alternative names for the same figure. A retention release moves liability from held to payable-now. It does not change total supplier liability, cost, stock or bank.

**Current payable capacity** must use only releases effective by the payment date. A March release cannot justify a January payment allocation. A source reduction must not leave already allocated money unsupported.

### 4.2 Advance is a separate position

```
Unapplied supplier advance
  = opening unapplied advance
  + actual advance payments
  − dated advance applications
  − actual advance refunds
  + valid application/refund reversals
```

An advance application reduces both unapplied advance and invoice residual. It has **zero new bank effect**. A single payment can split across several bills; allocated shares plus unallocated residual must equal that actual payment. A bill reference cannot silently degrade into an unallocated advance if allocation fails.

A supplier may simultaneously have an unapplied advance and a due invoice. The report exposes both and any agreed signed net; it must not claim the invoice is settled without an actual application.

### 4.3 Full dated example

Bank opening ₹10,000. January advance ₹200; January invoice G=₹1,000, W=₹20, R=₹100. February payments ₹300 and ₹380. March release/pay ₹40; April release/pay ₹60; remit tax ₹20.

| State after event | Bank | Unapplied advance | Supplier payable now | Retention held | Total supplier liability | Tax liability | Cumulative invoice cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| Opening | 10,000 | 0 | 0 | 0 | 0 | 0 | 0 |
| January advance 200 | 9,800 | 200 | 0 | 0 | 0 | 0 | 0 |
| Invoice entered, before advance application | 9,800 | 200 | 880 | 100 | 980 | 20 | 1,000 |
| Advance 200 applied | 9,800 | 0 | 680 | 100 | 780 | 20 | 1,000 |
| February pay 300 | 9,500 | 0 | 380 | 100 | 480 | 20 | 1,000 |
| February pay 380 | 9,120 | 0 | 0 | 100 | 100 | 20 | 1,000 |
| March retention release 40 only | 9,120 | 0 | 40 | 60 | 100 | 20 | 1,000 |
| March payment 40 | 9,080 | 0 | 0 | 60 | 60 | 20 | 1,000 |
| April retention release 60 only | 9,080 | 0 | 60 | 0 | 60 | 20 | 1,000 |
| April payment 60 | 9,020 | 0 | 0 | 0 | 0 | 20 | 1,000 |
| Actual tax remittance 20 | 9,000 | 0 | 0 | 0 | 0 | 0 | 1,000 |

### 4.4 Expected reports—not merely a final ₹1,000 tie

- January bill register: ₹1,000 face. January payment register: ₹200 cash. Period bill-minus-payment gap: ₹800.
- January true supplier liability: ₹780. Difference ₹20 is withholding, not missing payment.
- February opening supplier liability: ₹780; payments ₹680; closing liability ₹100, fully retained. Current-payable report shows ₹0, held-retention report ₹100.
- March release register: ₹40. Payment register: ₹40 only after payment. Expense register: **₹0 new invoice cost** for either release or payment.
- April tax remittance appears in bank outflow/tax settlement, not supplier payment allocation or another ₹20 expense.
- Final bank outflow ₹1,000 = supplier cash ₹980 + remitted tax ₹20. Supplier liability, retention and tax each zero; not just an aggregate zero produced by offsetting errors.

### 4.5 Aging belongs to obligation components

Immediate payable ages from its recorded contractual due date. Retention not yet released/contractually due is held, not ordinary overdue. Released retention becomes payable according to its release/contract terms. Missing terms remain undated maturity; no invented thirty-day period.

Paid invoices are not aged at full face. Partially paid invoices age only their eligible residual. The chart needs **not due**, **1–30**, **31–60**, **61–90**, **over90**, and **due date unavailable**, with mutually exclusive buckets. Exactly due today is due today, not one day overdue.

### 4.6 Proposed report additions

Payable-now/held/tax/advance columns, source-linked allocation detail, release-only history, original vs settlement dates and separate closure dimensions. No second expense entry, no new payment merely to clear a report difference, no reallocation of old advances without the source event.

## 5. Govt receipt — permanent deduction, recoverable deduction and retention

### 5.1 Default and explicit variants

The default custom rule is preserved: TDS/GST/other deductions are permanent cost, retention recognition deferred. A later source contract permits an **explicit recoverable classification** and **explicit earned-vs-deferred retention**. Reports must use that source choice; they must neither assume all tax is recoverable nor assume explicit recoverable tax is permanent expense.

For one original receipt:

- `G` = original gross.
- `DP` = deductions classified permanent expense.
- `DR` = deductions classified recoverable.
- `RE` = retention whose revenue was already earned/recognised.
- `RD` = retention whose revenue is deferred until qualifying settlement.

```
Original net cash             = G − DP − DR − RE − RD
Original recognised revenue   = G − RD
Original deduction expense    = DP
Recoverable deduction balance = DR − valid collections − approved writeoffs
Earned-retention receivable   = RE − valid collections − approved writeoffs
Deferred-retention claim      = RD − valid collections − approved writeoffs
```

The deferred-retention claim is tracked as a pending source entitlement without pretending its revenue has already been recognised. A financial receivables screen must distinguish that contingent/deferred position from earned receivables.

### 5.2 Settlement-effect matrix

| Event | Cash | Recognised revenue | Expense | Source balance |
|---|---:|---:|---:|---|
| Collect recoverable deduction X | +X | 0 | 0 | Recoverable deduction −X |
| Collect already-earned retention X | +X | 0 | 0 | Earned-retention receivable −X |
| Collect deferred retention X | +X | +X | 0 | Deferred claim −X |
| Write off recoverable deduction X | 0 | 0 | +X | Recoverable deduction −X |
| Write off already-earned retention X | 0 | 0 | +X | Earned receivable −X |
| Write off deferred retention X | 0 | 0 | 0 | Deferred claim −X; no second loss on never-recognised revenue |
| Reverse one settlement | Exact dated opposite of that settlement | Reverse only that settlement's recognition | Reverse only its expense | Restore the corresponding source balance |

No report-only “tax credit utilised” event is invented. An actual tax offset requires its own authorised source liability/settlement; absent that, this scope covers recorded bank refund/collection and approved writeoff only.

### 5.3 Default example

G=₹1,000; DP=₹30; RD=₹100; no recoverable deduction or earned retention.

| Event | Cumulative cash received | Cumulative revenue | Cumulative expense | Deferred claim | Cumulative contribution |
|---|---:|---:|---:|---:|---:|
| Original | 870 | 900 | 30 | 100 | 870 |
| Retention collection 100 | 970 | 1,000 | 30 | 0 | 970 |

Using original net₹870 as revenue and subtracting₹30deduction again would falsely report₹840. Recognising₹1,000initially and another₹100on deferred retention collection would falsely report₹1,100revenue.

### 5.4 Explicit recoverable example

G=₹1,000; DP=₹10; DR=₹20; RD=₹100.

| Event | Cumulative cash | Cumulative revenue | Expense | Recoverable deduction | Deferred claim | Contribution |
|---|---:|---:|---:|---:|---:|---:|
| Original | 870 | 900 | 10 | 20 | 100 | 890 |
| Retention collection 100 | 970 | 1,000 | 10 | 20 | 0 | 990 |
| Actual tax refund 20 | 990 | 1,000 | 10 | 0 | 0 | 990 |

The ₹20profit-versus-cash difference before refund is a receivable, not an unexplained bank mismatch. Original gross stays₹1,000; bank collections become₹990, not₹1,990.

If the same₹100retention were explicitly **earned**, original revenue would be₹1,000 and original contribution₹990; later retention collection adds no revenue. This variant cannot use the default `gross−all retention` formula blindly.

### 5.5 Required report decomposition

Every receipt-analysis and tax/retention drilldown distinguishes:

1. Original gross and original deductions.
2. Permanent deduction expense.
3. Recoverable deduction opening/addition/collection/writeoff/closing.
4. Earned retention opening/addition/collection/writeoff/closing.
5. Deferred retention opening/addition/collection/writeoff/closing.
6. Original receipt cash vs later settlement cash.
7. Recognition originally earned vs recognition on deferred collection.

“Expected minus gross” remains a planning difference, not another automatic revenue or receivable. Gross mirrors generated for settlement presentation cannot be counted as another original contract receipt.

## 6. Salary and staff advance — two ledgers, not two expenses

### 6.1 Exact salary measures

- `GE` = earned gross from original slip earning components.
- `SD` = valid employee deductions other than advance recovery.
- `ENT = GE−SD` = employee entitlement **before advance recovery**.
- `REC` = net source-linked advance recovery through cutoff.
- `PAY` = actual salary cash paid through cutoff.
- `ADV` = actual advances issued minus cash refunds, with signed reversals.

```
Salary remaining payable = opening salary due + ENT − REC − PAY
Advance outstanding      = opening advance + ADV − REC
Combined staff net due   = Salary remaining payable − Advance outstanding
                        = opening net + ENT − PAY − ADV
```

The recovery cancels out of the combined staff ledger. This is why subtracting recovery from already-net salary and again as a combined-ledger payment is wrong.

Gross payroll cost remains GE. Employer CTC, if source-supported, is GE plus recorded employer contributions. Employee deductions are not another employer cost and advance recovery is not income.

### 6.2 Recovery-reversal example

Bank opening₹1,000; advance₹30; salary gross/entitlement₹100; recover₹20; payout₹80.

| State | Bank | Gross cost | Salary due | Advance outstanding | Combined staff net due |
|---|---:|---:|---:|---:|---:|
| Advance 30 | 970 | 0 | 0 | 30 | −30 |
| Salary 100 recognised | 970 | 100 | 100 | 30 | 70 |
| Recover 20 | 970 | 100 | 80 | 10 | 70 |
| Pay salary 80 | 890 | 100 | 0 | 10 | −10 |
| Reverse recovery 20 | 890 | 100 | 20 | 30 | −10 |
| Pay remaining salary 20 | 870 | 100 | 0 | 30 | −30 |
| Actual advance cash refund 30 | 900 | 100 | 0 | 0 | 0 |

Recovery reversal changes **two balances** but neither bank nor gross cost. Refund changes bank and advance, not salary cost. The combined ledger remains−₹10before and after recovery reversal; a report showing a new₹20company expense or bank movement is wrong even if salary due appears correct.

### 6.3 Site and period example

January earned₹100.01 allocated A₹50/B₹50.01; paid₹40January and₹60.01February. Payment-site shares must be taken from stored source allocation/application, not recomputed from today's staff percentages.

- January company cost₹100.01; January salary cash₹40; January closing salary due₹60.01.
- February opening due₹60.01; February new earned cost₹0; cash₹60.01; closing due₹0.
- Budget Salaries: January₹40/February₹60.01.
- Historical Site A earned cost stays₹50 after employee moves entirely toB.
- Full company distinct staffcount1, even though both sites contain a share.

### 6.4 CTC cannot be reconstructed from today's master

If January employer contributions were recorded₹8 and gross₹100, January CTC₹108. Changing the employee's current flag later does not make January CTC₹100 or₹115.25. If employer contribution evidence was never recorded and cannot be established from the frozen payroll contract, its value is unavailable—not invented using a convenient current percentage.

### 6.5 Proposed report work

Separate entitlement-before-recovery, recovery, net salary payable, salary cash, advance issue/refund, advance balance and CTC. Staff summary shows both positive dues and advances, then signed net as a third figure. It must not hide one person's debt using another person's advance.

### 6.6 Explicit third-party withholding is not extinguished salary cost

This separate illustration assumes the source explicitly identifies a remittable employee deduction of ₹10; no tax type, rate or statutory filing is inferred. Gross earned ₹100, employee entitlement ₹90, employer contribution ₹0 explicitly recorded, no advance recovery. Opening bank ₹1,000 and all liabilities zero.

| After dated example event | Bank | Employee payable | Withheld third-party liability | Gross payroll cost |
|---|---:|---:|---:|---:|
| January31 payroll recognition | 1,000 | 90 | 10 | 100 |
| February1 employee payout90 | 910 | 0 | 10 | 100 |
| February2 actual deduction remittance10 | 900 | 0 | 0 | 100 |

`Withheld liability = explicit opening + source-created withholding − actual remittances ± dated contras.` Payroll gross does not become ₹90 when the employee receives ₹90; remittance does not create another ₹10 payroll expense. Salary payout reporting shows ₹90; total cash outflow includes ₹90+₹10 in separately labelled purposes. A deduction without supported settlement classification is unresolved withholding detail, not guessed tax paid or a fabricated settled balance. If no native remittance evidence exists, show that limitation; this proposal creates no remittance workflow.

## 7. Loan — principal, earned interest, due interest and prepaid pools

### 7.1 Principal basis is explicit

- **Drawdown-based:** sanctioned limit is capacity, not debt or cash. Liability/cash start with actual drawdown.
- **Opening-balance-based:** original liability exists at start, with no invented bank receipt. Later drawdowns add only their actual cash/debt.

`Principal(D) = explicit opening liability + drawdowns through D − principal repayments through D + dated signed corrections.`

An original draw cannot be reversed if that would leave a negative principal prefix or invalidate later committed repayments. Reports show the existing valid history; they do not repair it by dropping the later repayment.

### 7.2 Interest balances are different

```
Net interest cash paid = earned interest covered + prepaid credit
Accrued interest      = earned interest covered + accrued unpaid
Due unpaid            = completed/due-period portion of accrued unpaid
```

Interest accrues over actual effective principal/rate segments using the agreed ACTUAL/365, ACTUAL/360 or30/360 convention and original period rounding. Current-period accrued interest can be unpaid but not yet due. Future scheduled interest is forecast, not today's expense.

Targeted future-period prepayment stays in that pool; it does not silently settle older unrelated due interest. Unrestricted money covers eligible earned periods oldest first. A refund draws only from genuinely refundable prepaid credit in its pool.

### 7.3 Exact declared example

Non-leap2029, ACTUAL/365. Draw₹1,000Jan1, rate36.5%=₹1/day. Interest prepay₹100Jan10, reversalJan11, replacementJan12. Rate becomes18.25%=₹0.50/day onFeb1. Principal repaymentFeb16 means zero principal from that date.

| Cutoff/event | Principal | Cumulative earned interest | Net interest cash paid | Earned covered | Prepaid | Accrued unpaid | Bank, opening10,000 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Jan31 | 1,000 | 31.00 | 100.00 | 31.00 | 69.00 | 0 | 10,900.00 |
| Feb16 after principal repayment | 0 | 38.50 | 100.00 | 38.50 | 61.50 | 0 | 9,900.00 |
| Feb17 refund61.50 | 0 | 38.50 | 38.50 | 38.50 | 0 | 0 | 9,961.50 |

January interest expense remains₹31after February rate change/refund/closure. February expense₹7.50. February refund₹61.50 is bank inflow and prepaid-asset reduction, not negative₹61.50interest expense. Closing loan removes no historical expense.

The same example at each earlier cash event, using end-of-business-day accrual and original period rounding:

| Date/event | Principal | Earned cumulative | Net interest cash | Earned covered | Prepaid | Accrued unpaid | Bank |
|---|---:|---:|---:|---:|---:|---:|---:|
| Before January1 draw | 0 | 0 | 0 | 0 | 0 | 0 | 10,000 |
| January1 draw1,000; one day earned | 1,000 | 1 | 0 | 0 | 0 | 1 | 11,000 |
| January10 interest prepayment100 | 1,000 | 10 | 100 | 10 | 90 | 0 | 10,900 |
| January11 actual reversal of that100 | 1,000 | 11 | 0 | 0 | 0 | 11 | 11,000 |
| January12 replacement interest payment100 | 1,000 | 12 | 100 | 12 | 88 | 0 | 10,900 |
| February1 effective lower rate; no cash event | 1,000 | 31.50 | 100 | 31.50 | 68.50 | 0 | 10,900 |

Accrual continuing from ₹10 to ₹11 on the reversal day is a day's earned interest, not a reversal-created expense. Rate change alone has zero cash/principal effect. These examples assume unrestricted interest payments; a targeted future-period pool would not cover current earned amounts automatically.

### 7.4 Aggregate trap

LoanA accrued-unpaid₹20; LoanB prepaid₹20. A company net ofzero does **not** mean no loan obligation and no asset. Report gross accrued-unpaid₹20 and gross prepaid₹20, with optional signed net0. The same applies to different targeted pools within one loan if not contractually transferable.

### 7.5 Closure and report completeness

Financially closed requires principal0, earned-unpaid0, prepaid0 and no unresolved later commitment. Forecast rows after valid closure do not become cost. As-of January includes the loan regardless of currentclosed status. A period override becomes effective no earlier than its declared period end; a later override must not rewrite an earlier cutoff silently.

## 8. FD and BG — gross principal release, cash, lien and exposure

### 8.1 Correct the previous draft's ambiguous “principal returned” term

Let `PR` mean **gross funded principal discharged** in the release, `INT` actual earned/received interest, and `LOSS` principal loss withheld from that release.

```
Actual release cash    = PR + INT − LOSS
Remaining principal    = previous funded principal − PR
Recognised income      = INT
Recognised loss expense = LOSS
```

Alternatively, net principal cash returned is `PR−LOSS`; then remaining principal is old principal minus net principal cash returned minus loss. **Never subtract LOSS again when PR already means gross principal discharged.**

### 8.2 Full partial-release/lien example

Bankopening₹1,000; fundFD₹100; actuallien₹60. Releasegrossprincipal₹40 withinterest₹2 andloss₹1.

| Event | Bank | Funded principal | Active lien | Free principal | Cumulative interest | Cumulative loss |
|---|---:|---:|---:|---:|---:|---:|
| Fund100 | 900 | 100 | 0 | 100 | 0 | 0 |
| Set lien60 | 900 | 100 | 60 | 40 | 0 | 0 |
| Release PR40/INT2/LOSS1 | 941 | 60 | 60 | 0 | 2 | 1 |
| Release lien60 | 941 | 60 | 0 | 60 | 2 | 1 |
| Release remainingPR60 | 1,001 | 0 | 0 | 0 | 2 | 1 |
| Reverse last PR60 release | 941 | 60 | 0 | 60 | 2 | 1 |
| Valid re-release60 | 1,001 | 0 | 0 | 0 | 2 | 1 |

If the firstPR40release were reversed, the dated opposite must restore principal40, remove interest2/loss1 and reverse cash41—not₹40or₹42. Lien coverage and subsequent commitments govern whether that correction is permitted.

Record-onlyFD₹100 changes none of bank, funded asset, income or principal loss. A register may show face₹100with explicitrecord-only status. It must not increase funded assets by₹100.

### 8.3 BG and collateral

BGface₹500 backed by fundedFD₹100 with lien₹60 means:

- Guarantee exposure₹500.
- Funded FDasset₹100, of which restricted₹60 and free₹40.
- Cash moved at BGissue/lien event₹0, excluding separately recorded bankcharges.

Adding₹500+₹100as “assets” or deducting₹500as expense is wrong. Several BGlinks to oneFD do not multiply theFDasset. Lien amount missing under legacy rule preserves the documented full-principal reservation; it is **not inferred as BGface/principal percentage**. New explicit lien changes have their own dates and reasons.

Expiry is not evidence of cash release. A BG can expire while lien release remains pending. A historically activeBG remains in an earlier exposure report after today's release.

## 9. Material, fuel and transfer — three different cost views

### 9.1 Distinguish procurement, carrying asset and used-cost attribution

For a mixed bill: stock material₹800, service₹100, freight₹40, tax₹90, discount₹30 gives face₹1,000 under the stated source calculation. The financial bill-cost convention recognises₹1,000. Inventory cost is **only the material/landed components actually allocated by the source rule**; if material receipt stores₹800, report stock₹800 and explain excluded₹200. Do not force stock to₹1,000 by spreading every headercharge without approval.

```
Closing stock value
  = opening carrying value
  + inward carrying value
  + carrying value of returns/received transfers
  − carrying value consumed/dispatched
  ± source valuation adjustments
```

Used-cost attribution does not create another company expense on top of purchase-recognition cost. A separate consumption-basis view is explicitly labelled and reconciled through stock, service and valuation differences.

### 9.2 Fuel example

Purchase10L@₹100=₹1,000; pay₹1,000. Issue6Lto vehicle/stage; return1Lagainst that issue.

| State | Stock litres | Stock value | Net vehicle usage litres | Vehicle used-cost attribution | Company purchase cost |
|---|---:|---:|---:|---:|---:|
| Receipt | 10 | 1,000 | 0 | 0 | 1,000 |
| Issue6 | 4 | 400 | 6 | 600 | 1,000 |
| Return1 | 5 | 500 | 5 | 500 | 1,000 |

Company cost is not₹1,500. Vehicle return uses the original issue carrying value/site/vehicle identity, not latest supplier rate or today's vehicle site. Odometer/hours support usage metrics only if actually recorded. A vehicle number on delivery challan is transport metadata, not fuel consumption.

### 9.3 Transfer quantity and value states

From100bags@₹10, consume30 and dispatch20; destination accepts15,5remain unresolved transit:

| Location/state | Quantity | Carrying value |
|---|---:|---:|
| Source onhand | 50 | 500 |
| Destination accepted onhand | 15 | 150 |
| In transit | 5 | 50 |
| Company remaining | 70 | 700 |
| Already consumed | 30 | 300 |

`Initial₹1,000 = company stock₹700 + consumption attribution₹300.` Internaltransfer doesnotcreateexternalrevenue orcompanypurchasecost. Source dispatch₹200 is not equal destinationreceipt₹150 until residual₹50is resolved; the₹50difference is transit, not necessarilymissingposting.

If the5bags return, source becomes55/destination15/transit0,company70unchanged. If approvedloss5, companyonhand65/value650 and recordedloss50; loss recognition must obey the costbasis so it is not charged twice after purchase-based expense.

### 9.4 Corrections with downstream effects

Correcting receipt quantity/rate after consumption is not just editing today's stock balance. It must preserve supported consumption/return values and prevent impossible negative historical availability. A report may show a dated valuation adjustment if the source supports one; it cannot independently recalculate every old issue at the new price. Existing constraints on backdating physical/fuel events are not removed by this plan.

### 9.5 Stage and unit conservation

Sum of stage-attributed plus explicitly unassigned stock equals the site's stock; never show the whole site's stock in every stage subtotal. One metrictonne may convert to1,000kg only where that itemunitconversion is defined. Bags require actual recorded bagweight, not a universal assumption. No grand quantity adds100kg+50L+20hours.

## 10. Equipment assignment and analytical cost

Charge₹25 at SiteA, later assignment toB, later charge₹30 atB → historicalcostA₹25/B₹30/company₹55. Same-dayreassignment must not reclassify the earliercharge. If no assignment evidence exists for an otherwise valid source expense, its explicitly authorised costsite remains; the record may carry a nonblocking context warning.

Rates and assignment dates alone do not prove billablehours, utilisation, mileage, depreciation, ownerliability orrentdue. Equipment report can show actualcost/fuelusage and assignmenttimeline; utilisation must be unavailable without both used and availablecapacity measures onthe sameperiod.

## 11. P2 — net entitlement and actual mode/account

### 11.1 Money graph

```
Gross declared deal G            20,000
Withheld Office commission C     15,000
Net collectible entitlement N     5,000

Pending(D) = original net entitlement
             + approved entitlement adjustments
             − effective actual collections through D
             − separately authorised entitlement extinguishments
```

Gisnotactualcashsent; Ciscostonitsdeclaredsourcebasis,notacashpayment; Nisthecollectionlimit. A report cannot independently recogniseGasincome merely toexplainC. Recognitionoftheunderlyingcommercialtransaction requires its ownactualsourcecontract. Financialbookkeeping canremainoperationalwhilethatproofispending.

### 11.2 Mixedmode period story

January31dealG20,000/C15,000/N5,000. Cashcollection₹2,000Jan31; UPIcollection₹3,000Feb1 toBankB.

| Measure | January | February | Cumulative |
|---|---:|---:|---:|
| New net entitlement | 5,000 | 0 | 5,000 |
| Actual Cash receipts | 2,000 | 0 | 2,000 |
| Actual UPI receipts toB | 0 | 3,000 | 3,000 |
| Opening pending | 0 | 3,000 | — |
| Closing pending | 3,000 | 0 | 0 |
| Office commission cost on origin date | 15,000 | 0 | 15,000 |

AllCompanybankAunchanged; BankB+3,000; Cashcustody+2,000. DealclosingstatusnowcannotmakeJanuarypending0. FebruaryreceiptappearseventhoughthedealisnotcreatedinFebruary.

### 11.3 Cancellation and correction boundaries

- Cancellation withno actualcollection can contra supportedentitlement/commission events according to existing sourcecontract; no bankrefund invented.
- Aftercollection, cashhistory remains. Cancellation alone cannot returnmoneyorzero paidcash. Source-supportedrefund/reversal or a precise limitation is required.
- No automatic proportionalcommissionrefund is inferred frompartialcollection. The commercialterm adjustment must be explicit.
- Wrong mode/account requires linkedattributioncorrection; total externalcollection remainsunchanged. Aphysicalrefund is different and changesactualcash.
- P2amount receivedreducespending exactlyonce even ifits banklineandhistoryarealsodisplayed.
- Supportingdocumentspending mustnot blockordinarydeal/collection saving. Actualbank/custodybinding, duplicate andovercollection controls remain.

For cancellation/refund precedence, [Cash/UPI Contract section16](collection_logic.md#16-deterministic-cancellationrefund-precedence) governs: an unsupported cancellation request changes no entitlement, cash or liability. A valid source-backed entitlement reduction can create a separately reported refund obligation; actual refunds settle it on their own dates. Negative signed entitlement-minus-net-collections is not hidden or always treated as fresh receivable. An unexplained overcollection is an inconsistency, not automatically a legitimate refund obligation.

## 12. Work Programme — baseline, remaining need and confidence

### 12.1 Preserve two different inventory questions

Dedicated inventory-match customrule is **stock−target quantity**. Keep it as baselinecoverage. Procurement remainingneed is a differentderivedview:

```
Remaining need = max(target quantity − executed quantity, 0)
Remaining shortage = max(remaining need − usable stock, 0)
Excess usable stock = max(usable stock − remaining need, 0)
```

Target480,executed100,stock200:

- Baselineinventorymatch=200−480=−280.
- Remainingneed=380; remainingprocurementshortage=180.
- Executedvariance=100−480=−380.

Allthree arevalidanswers todifferentquestions. Makingeveryreportshow−180would destroytwocustommeanings. Thisplan doesnot silentlyreplaceinventorymatch withremainingneed.

### 12.2 Stage percentages are incremental monthly progress

Stageplanmonthly20%,30%,50% means cumulative20%,50%,100%. Achieved10%,35%,20% means cumulative10%,45%,65%. Endmonth2gap45−50=−5percentagepoints; not−10percentunless explicitly reporting relativegap `(45−50)/50`.

Two parallelstages at60%and20% are40%complete onthe existingunweightedequal-stagebasis—not80%. Ifresource/contractweightedcompletion is desired,itneedsrecordedweights andaseparateapproval; noBOQisintroduced.

### 12.3 Quantity variance vs price variance

Target10units/₹1,000; executed12units/₹1,320:

- Quantityvariance+2units; amountvariance+₹320.
- Targetunitrate₹100; actualunitrate₹110.
- On this comparableunitbasis: quantityeffect=(12−10)×100=₹200; priceeffect=12×(110−100)=₹120; total₹320.

This decomposition is unavailable when targetqty0, units differ, oramounts includeincomparablecharges. An incomplete executedamount is not₹0underbudget. Manualexecuted totals need declaredasofdateandcoverage; manual andautomatic consumption for thesameworkarenotaddedtwice.

### 12.4 Shared stock and forecasts

Threestages eachneed80bagsofthesameitem; siteusable100bags → combinedneed240,shortage140. Eachstage cannotclaim100available. Without recordedreservations show sharedstock pool andjointshortage; noinventedallocationpriority.

Monthlyplan canproduce30/60/90dayforecasts onlywithanexplicitdistribution assumption. Proposeddefault: calendar-dayproportionwithinapartiallyoverlappedmonth; figureslabelledforecast, notactualconsumption. An unexpiredfuturetransferorunplacedpurchase isnotonhandstock. Openpurchaseordersmayonlybesupplyforecast ifsourceexists andconfidence islabelled.

## 13. Budget — control amounts do not override actual books

Budgetrows need fourvisiblevalues: plannedbudget, source-derivedactual, effectiveplanningactual(aftermanualoverride), andvariancebetweenoverrideandsource.

Example: source₹100till-yesterday,override₹120,today₹10:

- Sourceactual₹110.
- Effectiveplanningactual₹130.
- Overrideadjustment+₹20.
- Budget₹150 → planningremaining₹20; source-basedremaining₹40.

The₹20override is **not** bankexpense, invoicecost ornewjournalentry. Aclearplanningoverride isallowedwithoutforcingfinancialreportstomatch₹130.

DailyKharch₹50alsoappearinginSiteArow₹50isoneunderlyingexpense. Grandrawplanningrows₹100mustnotbeadvertisedasconsolidatedcompanycost₹100. Whereoverlapcannotberesolved intoexclusivegroups,thegrandrow islabelledplanningallocationtotal, notcashspent.

P2commission budgetactualisnoncashcost; Salariesactualiscashpaid; FD/BG/interestmanualcategoriesretain theirdeclaredplanningbasis. Auniversal“allbudgetactualsarecash”formula isincorrect.

## 14. One company illustration: explain every headline difference

This deliberatelysmallcomparisonusesSiteA,SiteB andOffice. Itisnotnewcompanydata.

### Inputs

- SiteAgovtgross1,000,defaultdeferredretention100,permanentdeductions30 → netbank870,recognisedrevenue900.
- SiteAexternalbillcost200; suppliercash150.
- Earnedsalary100 allocatedA60/B40; actualsalarycash40 allocatedA24/B16.
- SiteAdailyexpense20 andwallet-fundedexpense10; OfficeBGcost5.
- Officeotherincome50,actualcash50.
- OfficeP2withheldcommission15; actualnetP2collection5. NoadditionalP2grossrevenueissupportedbythisexample.
- CompanyOfficeinterestaccrued8; actualinterestcash3.
- FDgrossprincipalrelease40,interest2,loss1 → actualbankcredit41; originalFDfundingisopeninginvestment,notperiodexpense.
- Internaltransfermanagementcredit30atA,debit30atB; noexternalcash.

**Boundary facts for this illustration:** all listed activity belongs to one illustrative window and currency. The ₹200 bill has no withholding/retention/advance application; ₹150 is actual allocated cash, leaving supplier liability ₹50. Payroll has no employee deductions/recoveries, leaving salary due ₹60. Daily20, wallet10 and BG5 are actually paid in this window; wallet funding is an opening/internal custody fact, not a second payment. Interest8 is a supplied source-supported period accrual and3 its actual cash settlement, leaving accrued-unpaid5; no unsupported principal/rate is inferred. The FD has opening funded principal40 and no obstructing lien, fully discharged by its gross40 release. P2 has an explicitly declared net entitlement5 and commission15; collection5 settles that entitlement but does not establish gross commercial revenue. These assumptions are what make966/228/738 derivable, not facts inferred from live records.

### Derived headline outputs

**Recognised revenue:** govt900 + otherincome50 + FDinterest2 =952.

**Source cost:** bills200 + salary100 + daily20 + wallet10 + BG5 + govtpermanentdeductions30 + P2commission15 + interest8 + FDloss1 =389.

**Source net contribution:**952−389=563.

**Actualexternalreceipts:** govt870 + otherincome50 + P2collection5 + FDreleasecash41 =966.

**Actualexternalpayments:** supplier150 + salary40 + daily20 + wallet10 + BG5 + interest3 =228.

**Net cash movement:**966−228=738.

### Exact cash-to-contribution bridge

| Bridge from net cash movement | Adjustment |
|---|---:|
| Net cash movement | 738 |
| Remove FDprincipal returned from cash receipts | −40 |
| Restore FDloss withheld from cash release before separately recognising loss expense | +1 |
| Remove P2collection not independently recognised as revenue in this example | −5 |
| Recognise billcost not yet paid:200−150 | −50 |
| Recognise salarycost not yet paid:100−40 | −60 |
| Include permanentgovtdeduction within cash-to-gross recognition bridge | 0 net: revenue+30,expense−30 |
| Recognise noncashP2commission | −15 |
| Recognise interestaccruednotpaid:8−3 | −5 |
| Recognise FDprincipal loss | −1 |
| Source net contribution | **563** |

Eachbridge line hasa businessowner. A residual “otheradjustment175” isnotacceptable even though738−563=175.

### Current Status on a cash-salary legacy interpretation

For thisexplicitcomparison, PartBOtherCostincludesdaily,wallet,cashsalary,P2,BG,govtdeductions; itexcludescompany-onlyinterest/FDloss.

- SiteA: effectivegovtrevenue900 + transfercredit30 − bill200 − (daily20+wallet10+salarycash24+govtdeductions30) =646.
- SiteB: transferdebit−30 − salarycash16 =−46.
- Office: otherincome52 − BG5 − P2commission15 =32.
- SumCurrentStatus=632.

`632 − source net contribution563 =69 = unpaid earned salary60 + accrued interest8 + FDloss1.`

IfapprovedCurrentStatususesnewearnedpayrollcostinstead, statusbecomes572; remainingdifference9=interest8+FDloss1. **Bothversionsneedexactlabels.** Itisnotacceptabletokeeparbitrarycashsalarywhileclaimingsource-costparity,ortochangethesalarybasiswithoutthereportdecision.

### Insights gross-revenue trap

Insights frozen gross revenue is 1,000+52=1,052. Cash-salary Part-B expense is 320: bills200 + cash salary40 + daily20 + wallet10 + BG5 + P2commission15 + govt deductions30. Therefore `1,052−320=732`, while Current Status is632. The exact difference is deferred retention100, not an unexplained rounding or missing payment.

**Required identity:** `Insights Net Position = Insights Gross Revenue − PartB Expense − Deferred Retention + Transfer Net`, on thissameversionandpopulation. A dashboardclaimthatNetPositionalways=Revenue−Expensewouldoverstate100.

## 15. Completeness and unavailable amounts

A totalwithoneknownsource₹100andoneunvaluedreceiptis **known subtotal₹100, incomplete**, notcertifiedtotal₹100andnotblanketerrorhidingtheknownsource. Noestimatedmissingamountisinvented. Numberofunvalueditems isvisibleonlyifauthorised.

Financialreconciliation, supportingdocumentverification andoperationalcompletion areindependentaxes. Examples:

- Billpaidbuttaxremittancepending: supplierclosed, taxopen, journey notfullyclosed.
- P2pending0butoriginalsupportingdocumentmissing: financiallysettled, sourceevidencepending.
- Transferaccepted15/20: receivedpartcorrect, transit5open; notmissingentirereceipt.
- Loanprincipal0/prepaid61.50: debtprincipalclosed, refundableassetopen; notallsettled.
- FDprincipal0butinterestcashunlinked: assetcloseddoesnotprovebank/incomecorrect.

## 16. Exact proposed decisions, not generic promises

1. Allpositionreports gainexplicitopening/movement/closingandcorrectasofpopulation; perioddiffscreenskeeptheirdeclaredmeaningwithbridge.
2. Cashreports ownactualmovements, costreportsownrecognition, analyticalusedcostremainsnon-additive.
3. Retention/tax/advance/principal/prepaid/lien getseparatebalanceswhereapplicable, notsingle“pending”.
4. No balancingentryorautomaticreclassificationiscreated merelybecauseareportdifferenceexists.
5. Stablecustomformulasarepreserved; latestapprovedsource-contractmeaningssupersedestaleTODO/implementationnotes. Specificnumericchangesarerecommendedindividually, nothiddenbehindversioningorautomaticmigration.
6. Reportrows, cards, detailandexportsusetheexactsamepopulationandbusinessbasis; incompleteandreducedscopearestated.
7. Sourcecounts, grossinflow/outflow, netmovementandendingbalancesmustallbeexplainable. Correctnetaloneisnotaccepted.

## 17. Zero-effect and precision checkpoints

| Event | Must change | Must not change merely from this event |
|---|---|---|
| Supplier retention release | Held decreases; payable-now increases equally | Total supplier liability, invoice cost, bank, stock |
| Supplier advance application | Advance asset and allocated invoice liability decrease equally | Cash, original invoice face/cost |
| Supplier withholding remittance | Cash and tax liability decrease | Supplier allocation, original invoice cost |
| Payroll advance recovery / its reversal | Salary payable and advance asset together | Gross earned cost, cash, combined staff net |
| Loan limit recorded / rate amended | Capacity or prospective earned-interest segments respectively | Invented drawdown, principal repayment, bank cash |
| FD lien placed or released | Restricted/free portions | Total funded principal, cash, income, BG exposure |
| Record-only FD registered | Documentary face/count on that stated basis | Funded asset, cash, earned income |
| BG issue without separately charged fee | Guarantee exposure, source-supported lien if recorded | Guarantee-face cash debit or expense |
| Internal stock transfer | Custody/state/site allocation on each event's basis | External purchases/revenue, consumption quantity |
| Existing purchased fuel consumed | Onhand reduces; usage attribution increases | Second purchase-based company expense |
| P2 instalment collected | Actual custody and net pending | Deal gross, original commission, automatic gross revenue |
| Work Programme plan or manual execution note | Its planning/operational comparison | ERP stock, bank, payable or earned revenue |
| Budget override / checking-state change | Planning number / review state | Actual cash, cost recognition, source economic count |

Money calculations preserve recorded source precision and rounding; display rounding does not settle residual paise. Aggregate recorded child shares; do not re-round percentages independently and lose a paisa. Cross-currency or incompatible-unit sums remain separate without source conversion. Stock-flow comparisons require the same date, currency, valuation basis and ownership boundary. A zero denominator has no performance percentage; a negative denominator is explicitly non-comparable for proposed profitability/utilisation ratios, not silently clipped to zero. Frozen indicators retain their separately declared behaviour with the no-observations/basis explanation.

## 18. Calculation evidence is not business evidence

The dated tables and counterexamples establish expected outputs under their stated assumptions only. Formula consistency, report-to-source reconciliation, operational closure and original supporting-proof verification are four separate conclusions. No number in this book is a database fixture, live report observation or instruction to post a balancing entry.