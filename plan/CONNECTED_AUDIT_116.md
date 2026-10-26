# SitePe: connected-business and capacity investigation / execution contract

## Latest instruction and acceptance boundary
User explicitly requests autonomous deep audit → plan → execution, no questions/approval,
complete coherent entry journeys rather than unrelated/random demo entries, reports last.
Latest message names **2,000 active users**; use that as the first measured capacity gate,
retaining the earlier 200,000+ requirement as a later scale objective. Neither is certified.
This is a code-backed BUSINESS/architecture investigation, not a claimed formal security audit.
No production data reset, configuration change, unauthorized spending or auth replacement.

## What the actual code proves (2026-10-26 baseline)

| Evidence | Finding / severity | Consequence and required resolution |
|---|---|---|
| `business_commands/service.py:82`, `guard_company_access` | Company-wide serialized writes; concurrent reads/writes can receive423 | Compensation is a safety bridge on standalone Mongo, NOT 2k/200k scalability. Preserve safety; replica-set native transactions/resource-level conflict design must precede throughput certification. Never remove locks to make a benchmark look fast. |
| `business_commands/context.py` | Only named router families wrapped | New multi-write financial paths must join the wrapper before claims of connected saves. Inspect every mutation, not just POST form endpoints. |
| `routers/finance.py:102-123` | Advance is just a stored row; no bank effect. Settlement is an increment with no source/recovery and accepts excess | P0: native and Payments entry must create the SAME source-linked advance and one cash movement; settlement must identify refund or salary recovery, guard amount/date and preserve history. |
| `routers/salary_v2.py:306-307` | Advance Recovery is arbitrary numeric deduction, not linked to an advance | P0: reserve/allocate actual dated advances; recovery changes the advance balance, not cash or salary cost twice. |
| `routers/salary_v2.py:393-434` | Editing paid slip can produce negative balance, no before-image/reason/rechecking; cost follows net | P0: component validation, paid/recovered constraints, immutable original allocation, correction reason/revision, explicit salary cost vs payable vs cash. |
| `routers/transactions.py:1140-1178`, `ledger_periods.py` | Staff ledger uses legacy nonexistent V2 fields; generic cash entries do not include salary accrual | P0: staff source reconciliation and correct period opening; don't copy a zero-result query into a new report. |
| `supplier_settlement.py:70` | Retained bills intentionally rejected by allocation | Existing FAIL-CLOSED boundary, not supported retention journey. Need gross cost / deduction liability / retained liability / net due / release contract before enabling. |
| `routers/roznamcha.py:156-167,189,280,285` | Unbounded history fetched on every movement; admin can overdraw; nonexistent site may become Unknown | P0: actual references, site access, period-aware funds, paired transfers, aggregate totals, same safe command. No admin bypass of money conservation. |
| `routers/fd_bg.py:120-157`, `bank_ledger.py:58-69` | FD close writes status+fd_income, no bank credit source; bank query only funding debit | P0: principal return + interest cash at close, exactly once; preserve asset vs expense distinction, active lien guard and closure consistency. |
| `routers/p2.py:219-233,255` | Cancel after receipts deletes expense, preserves unexplained cash; admin can overreceive | P0: no unlinked cancellation; retain original source/contra, exact balances, dated receipt validation, journal writes. |
| `routers/transactions.py:827-846` | Govt receipt expected-minus-net conflates deductions/retention/uncollected | Must state entitlement/net cash/deductions/retention separately; redesign source workflow before receivable report redesign. |
| `report_logic_canonical/oracle.py:233-288,335-360` | Non-supplier cash still treated as cost; salary cost based on payments | Documented name 'canonical' does not make semantics canonical. Build business cost definitions from originating documents; old report formulas not acceptance oracle. |
| `routers/outstanding.py` | Broad master/data reads, scope/period/opening gaps | Full report redesign deferred, but do not call this universal/correct or use it as independent truth. |
| `routers/uploads.py:40,97`; storage configuration | Full-file memory/proxy10MB, durable provider inactive | Millions-of-photos/fast upload/download NOT proven; no invented storage success. Private object storage + thumbnailing/bounded streaming needs supported runtime configuration. |

## Entry-impact register (all20 surfaces, not20 duplicate postings)

For EACH family use this key: S1source+revision, S2links, S3checking/audit,
S4party balance, S5due, S6allocation, S7advance, S8bank, S9cash/wallet,
S10qty/location, S11value/transit, S12site, S13project/stage cost,
S14tax/deduction/retention, S15budget, S16income/cost/profit,
S17period opening/movement/closing, S18dashboard/drilldown,
S19reports/exports, S20private attachments/access.

| Family / authoritative records | Must change | Must NOT change | Correction / acceptance |
|---|---|---|---|
| Receipt/challan→bill | S1-7,10-18; liability only invoice, stock only physical event | Conversion must not re-receive qty/value; allocation no cash | Existing Phase1 evidence retained, not whole ERP proof |
| Supplier/labour/subcontractor advance→bill→settlement | Cost on bill; cash on payment; retention separate payable; allocation source IDs | Payment not new expense; withholding not lower gross work cost | Explicit release/adjustment, no settlement beyond due |
| Transfer→partial receipt/dispute/return | S1-3,10-13,17-19; source+transit+destination conservation | No external payable, income or company purchase | Existing Phase1 verified scope |
| Consumption/return | Qty/value and attributed usage cost, original movement link | Return not new purchase; no duplicate bill+consumption cost | Original carrying rate/stage, no impossible quantity |
| Staff advance→payroll→recovery→payout/refund | Advance asset, gross/accrued salary, deduction liabilities, net payable; cash only actual payout/refund | Recovery no new cash; advance not expense; paid salary not second cost | Linked source IDs, effective month, exact settlement and refunds |
| Loan disburse→interest→repayment | Principal liability, accrued interest, actual cash; unapplied credit separate | Principal not income/expense; paid interest not duplicate accrued cost | Native source links implemented; historical-period credit allocation next |
| Govt receipt/P2 | Entitlement, withheld tax/retention/commission, net receivable, actual cash | Gross and net not interchangeable; commission allocation no extra cash | Cancellation after cash requires reversal, never erase source |
| FD/security/BG | Funding reduces bank/increases asset; close reverses principal plus interest cash; lien restricts release | Record-only security/lien not funded spend; principal not profit | Exact close-date cash, active guarantee validation |
| Wallet funding/transfer/expense/return | Cash conservation; expense once when spent, not on custody transfer | Own transfer not profit/cost; refund not negative duplicate expense | Paired IDs, valuedated funds, aggregate+stable pagination |
| Vehicle/fuel | Assignment dated site; fuel/usage qty, actual cost via original stock/expense | Fuel issue not extra purchase/expense | Audit existing entry source then connect use/cost |

All apply S1-3/S12/S17 and accessible drilldown S18-20. S19 new catalogue work
waits until originating family correct. S20 activation remains externally blocked;
never infer missing photos were saved. A surface marked no effect requires the
reason in the family row above, not a fabricated zero posting.

## Execution order / current bounded work packages
1. Staff advance→payroll recovery→payout/refund, corrections, period balances;
   implement shared source service, usable existing UI, scoped indexes and list
   responses; complete one independent-money story with actual source IDs.
2. FD/security/BG funding→lien→release→closure; explicit bank effect and coherent
   story with exact dates/cost/cash/asset assertions. Then wallet cash family.
3. Labour/subcontractor retained settlement, receipts/deductions and remaining
   loan/vehicle lifecycle (not cosmetic UI work).
4. Report contracts one at a time ONLY after3: purpose, scope, amount definitions,
   opening/movement/closing, source link, checked policy, paginated detail and
   exact export totals. Existing critical balances must be corrected with source work.
5. Scale gates: per-endpoint projected fields/cursor/index+explain, bounded queries
   and payloads, cost of one save, genuine concurrency/conflicts/recovery, measured
   warm/cold p50/p95/p99 and error/payload/resource stats. Next authorized test gate
   2000 mixed active users then greater capacity; no repeated gateway-challenged ramp.

## Coherent evidence standard
- No customer/JO2026 financial writes or historical snapshot changes. New diagnostics
  in existing preview test company only, single named story manifest, each source
  ID saved immediately; explicit WRITE_SETUP=1 once, readonly reruns thereafter.
- Before write: independent expected cash, debt, advance, stock, cost and period
  figures, with each event linked to previous. No random-data count as coverage.
- Check money before and after each state transition and at story close; repeat
  intent, invalid references/date, insufficient balance, correction/recheck,
  cross-company/site denial and fault compensation (MOCKED faults labelled).
- No baseline expectation edits to fit app result. Amendments require documented
  business reason and immutable old evidence. No404/405 accepted as source proof.
- Exact desktop1920x800/mobile390x844 actual form flow; no sideways overflow.

## Honest status
Work packages1 and2 and core cash conservation are now implemented and tested
in their documented scope (see PRD iterations116–119,58pass9intentional skips).
Actual native staff UI and cash transfer/return UI completed closed stories at
desktop1920x800/mobile390x844. P2 only gained defensive source-preservation guards;
its legacy purpose/source model requires lawful reconciliation before expansion.
This is NOT all20 surfaces for every feature, full Phase2/3, or capacity certification.
Reports remain after remaining originating-family work; PRD lists exact next tasks.