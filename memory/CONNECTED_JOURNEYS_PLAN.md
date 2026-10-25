# SitePe: connected journeys and measured capacity

## Mandate and boundaries (2026-10-24)
User: "Problem is you have not actually checked a proper.flow in deep..random.data entries do not give anything so clean all data and then use 12 person (different types) based data flow which is inter conncted so that reports and features can be checked. Use the detailed.complete journey of these 12 person of different types. Use logic..do not rush..plan in deep."
User approved resetting business data/masters in **all preview companies**, preserving existing company/user access. Internal staff + external counterparties; expand to 24 where logical. Additional target: millions of documents and 2,000 concurrent users. "Astra" means the AI coding model, not a database; no DB migration is authorized.

This is NOT certification by HTTP 200, a static audit score, or comparing two outputs that call the same calculation function. Earlier audit reports are historical evidence only. Current database inspection found populated preview data, not the empty database described in the handoff.

## Safety gates
1. Verify MONGO_URL points to the local preview database. Never use production URLs, credentials, or destructive public reset endpoints.
2. Create compressed full MongoDB backup, checksum, collection counts and indexes. Verify the archive can be read/restored into a temporary verification database, compare counts, then remove only that verification database.
3. Preserve companies, users, designations, permissions and owner access. Delete business records/masters only after successful backup verification. Preserve indexes and record before/after counts. Reset derived summaries/caches along with sources. Do not clear collections belonging to active system configuration without identifying them.
4. Existing company GC0001 hosts the reviewable journey; XX0000 supplies independent cross-company access probes. New staff are created via signup/approval APIs, not by writing users directly.
5. Business events go through real application APIs and actual role tokens. No direct DB edits to make an expected result pass, no disabled validation flags, no time-travel edits to bypass review timers.
6. Keep business journey data for user review. Scale data is explicitly synthetic, tagged, in a separate workload company and removed after measurement; it must never pollute the story's expected balances.

## Story and cast
Two sites: Riverside School (A), Canal Road (B), plus Head Office. Reporting period January–March 2026, with explicit month-end/date-boundary checks. Names below are labeled fictional test content, not real people. Existing owner identity remains unchanged; its story role is sponsor/owner.

| # | Person / role | Connected responsibility and evidence |
|---|---|---|
| 1 | Existing GC0001 owner / sponsor | Approves roles, budgets, site assignments; reviews consolidated position |
| 2 | Meera / accountant | Converts delivery to bill; allocates partial/final payments; performs month close |
| 3 | Iqbal / checker | Reviews actual documents, flags discrepancies, waits review timer, rechecks edits |
| 4 | Ravi / site-A supervisor | Receives cement/steel, records site expenses, requests transfer to B |
| 5 | Nisha / site-B supervisor | Receives transferred cement, logs consumption and road-work progress |
| 6 | Mohan / storekeeper | Inventory receipts, transfer, consumption, stock count and reconciliation |
| 7 | Kavita / cashier | Bank/cash payments, advances and site petty-cash movements |
| 8 | Dev / read-only auditor | Reports/export checks; denied create/edit/admin operations |
| 9 | Suresh / cement supplier | Advance → 100-bag challan → conversion → partial payment → remaining dues |
| 10 | Farida / steel supplier | Multiple deliveries/rates → bill correction → payment; weighted inventory cost |
| 11 | Karan / sand supplier | Unconverted delivery remains accrued; distinguish billed from unbilled cost |
| 12 | Harish / diesel supplier | Equipment fuel charge and payment; no duplicate expense/payment cost |
| 13 | Omar / transporter | Delivery freight: bill charge vs separate transporter charge, never both for same event |
| 14 | Rakesh / equipment lessor | Dated hire cost → bill → split settlement across months |
| 15 | Vikram / civil subcontractor | Stage completion → measured bill → retention/partial payment |
| 16 | Asha / electrical subcontractor | Site-A work bill; rejected/corrected entry and final payment |
| 17 | Salim / labour contractor | Site-B labour bill and cash settlement; labour vs salaried staff separation |
| 18 | Pooja / salaried engineer | Staff master → earnings/deductions → payroll slip → partial/final salary payment |
| 19 | Deepak / salaried driver | Advance/attendance/deduction case → payroll → staff ledger |
| 20 | Lata / lender | Loan receipt → dated interest → principal repayment; principal is not profit |
| 21 | Neel / bank representative | Bank account, FD lien/BG/charges; deposits are not operating expenses |
| 22 | Ananya / client representative | RA receipt gross, tax deductions, retention, actual cash receipt |
| 23 | Priya / P2 partner | Deal → receipt → attributable expense → partner settlement/margin |
| 24 | Bhavesh / scrap buyer | Other-income receipt attributable to a site; not negative purchase cost |

External people are counterparties, not invented app logins. Payroll staff and transaction parties must be linked where supported. Exactly one master per real story identity, with IDs recorded in the manifest. Each cast member must have actual connected transactions and assertions, not only a name in the database. If a module cannot represent the story, mark the gap; do not fake its completion.

## Execution phases and checkpoints
### A. Foundations
Owner login → preserved access proof → project/sites/banks/items/categories/types → seven limited internal staff approvals → role/site matrix. Owner/admin unrestricted within company; site staff explicitly scoped; outsider and read-only denial proofs.

### B. Procurement and materials
Supplier advance precedes receipt; supervisor records receipt; checker flags/reviews; accountant converts the SAME challan to bill; cashier pays partly. Inventory must not increase again on conversion. Unconverted delivery remains visible. Corrected quantities must reconcile both current stock and transaction ledger. Site transfer reduces A and increases B, never creates company revenue/cost by itself. Stock-count variance must remain auditable.

First independent arithmetic anchor (no opening balance):
- Cement: 100 bags × ₹400 = ₹40,000; freight ₹1,000; GST 18% on ₹41,000 = ₹7,380; gross ₹48,380.
- Payments: ₹10,000 advance + ₹20,000 linked payment; supplier net due ₹18,380. Distinguish party-level advance from bill-specific outstanding; document allocation semantics.
- Transfer 20 bags A→B; consume 30 at A and 5 at B: A=50, B=15, company=65. Conversion changes neither quantity nor physical value. Unit valuation follows the documented stock method, with separate material rate and landed-cost assertions.

### C. Services, payroll and petty cash
Civil/electrical/labour bills, fuel/hire/freight, salary accrual vs salary payment, advances vs expenses, wallet transfer vs actual spend. Test split payment, duplicate submission, correction, checking invalidation. Month January closed before February corrections so opening/running/closing balances can be checked.

### D. Funding, receipts and work economics
Gross RA ₹200,000 − TDS ₹4,000 − GST withholding ₹4,000 − retention ₹10,000 − other ₹2,000 = bank ₹180,000. Keep income/receivable/tax/retention classifications separate. Loan principal ₹100,000 − principal repayment ₹25,000 = ₹75,000 (interest calculated separately from dates and declared rate convention). FD/BG, P2 and scrap income connect to the same banks/sites.

### E. Three-way reconciliation
For each checkpoint compare (1) hand-authored Decimal expected journal, (2) persisted source documents and links, (3) detail/list/ledger/report/KPI/export outputs. Expected values MUST be fixed before reading actual outputs; never use application oracle/profit helpers as expected-value calculators. Changing a business expectation requires a documented specification reason, never to green a failed test.

Every assertion records scenario, actor, event date, source ID, endpoint, field, expected, actual, difference, pass/fail, and evidence reference. Include these reconciliation families:
- party opening + debit/credit movements = closing; advance vs payable;
- bank/cash opening + inflows − outflows = closing, without duplicate mirrored payments;
- salary earned − valid deductions − paid = dues, no double expense;
- loan principal vs interest; receivable vs received and deductions;
- inventory opening + receipts + transfers in − transfers out − consumption ± adjustment = closing;
- site totals sum to company with transfers eliminated; filters reconcile within their stated semantics;
- dashboard card → drilldown rows → report → export numbers agree;
- pagination same-date boundaries return every record exactly once; no silent limits;
- reports after edits/conversion/repeat requests reflect the current source data, not stale summaries.

### F. Capacity, separately from business correctness
Baseline hardware observed: preview app container 2 CPU quota, 8 GiB limit; available disk ~6.7 GiB. This cannot certify an unspecified production cluster. Record actual DB/server hardware, worker count, dataset byte size and indexes before claims.
- Prepare deterministic linked performance templates only after business paths pass. Target ≥2,000,000 business documents in a separate company, distributed over sites/dates/parties. Bulk insertion is acceptable ONLY here and is explicitly labeled synthetic; not evidence of business write correctness.
- Measure Mongo executionStats, returned/examined rows, sort/index use, payload bytes and API timings. Do not replace truncation with unbounded Python materialization. Pagination for lists, database aggregation for sums, bounded exports/background work for large reports.
- Ramp 10 → 50 → 100 → 250 → 500 → 1,000 → 2,000 virtual sessions, with realistic think times/read-write mix, plus a separately labeled burst test. Record achieved in-flight requests vs configured clients; 2,000 scheduled tasks is NOT proof of 2,000 concurrent active users.
- Distinct role/session identities for user-scale claims. Shared-token burst is only a transport stress probe. Capture p50/p95/p99, throughput, business correctness, errors/statuses, CPU/RSS/DB pool waits and health recovery. Controlled stop for sustained errors/resource pressure; never hammer production or third-party services.
- Proposed acceptance: 0 wrong amounts, 0 leaked records, 0 duplicate writes; target <1% unexpected request failures, p95 interactive reads <2s, writes <3s under stated workload. Report routes separately; never hide failed routes in averaged results. A short burst is not a soak. Sustained 2,000-user certification remains open unless genuinely measured.
- Cleanup ONLY tagged scale records; re-run business reconciliation afterward to prove no contamination.

## Deliverables
1. Backup/reset manifest and preserved owner proof.
2. Reviewable cast, story chronology, actual entity IDs and saved preview data.
3. Independent expected ledger, machine-readable actual-vs-expected evidence, role/site denial results.
4. Defect register with reproduction → minimal fix → targeted regression; no broad rewrite.
5. Capacity dataset manifest and truthful measurements/limits. No invented 100% or world-best claim.
6. Final status explicitly distinguishes passed, failed, blocked and not tested.

## Current state
Plan approved by user's direction; implementation/measurement in progress. Existing upload route writes private documents to pod-local disk; migration/configuration and tenant-authenticated retrieval must be verified. Missing timezone import in KPI drilldowns corrected. Five transaction list APIs now have bounded pages/stable BSON cursors, optional counts and site filters; runtime verification pending.

### Baseline qualification (important)
Iteration 89 is NOT full journey verification. Source inspection found all staff assigned Super Admin, actions executed by owner with actor names merely labeled, only 15 external parties (missing Neel), and payable "actual" computed from input constants rather than fetched report output. Negative edit mutated the anchor bill. The campaign repeatedly reset data during its own debugging. These are testing defects, not accepted proof. Historical destructive test is now disabled; legacy conftest auto-seeding is opt-in. Continue non-destructively, correct staff roles via APIs, restore the invalid bill via a documented valid edit, fetch actual report numbers, and add remaining dated journeys. Never repeat the misleading 92%/65% coverage percentages without defined denominators.