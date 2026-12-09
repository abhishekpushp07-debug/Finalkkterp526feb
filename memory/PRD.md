# SitePe ERP — Product Requirements Document

## Original Problem Statement
Build a world-class construction ERP (SitePe) with comprehensive site, bill, challan, payment, expense, salary, inventory, loan, and reporting modules. Historical sessions reported extensive audit/test coverage; these claims are NOT current proof of complete business journeys or production capacity. The user explicitly rejected surface/random-data testing and requested complete connected entry journeys and millions of records/photos. Latest message restates **2,000 simultaneous users**: use this as the first measured capacity gate, retaining earlier **200,000+** as a later scale objective; neither is certified. User explicitly requests autonomous deep audit→plan→build, no questions or approval, features first then reports one-by-one. Source business contracts: `/app/plan/plan.md`; latest code-backed impact/risk/execution register: `/app/plan/CONNECTED_AUDIT_116.md`.

## Working method (owner 2026-12-03)
- Every agent on this project follows /app/memory/product/lean-context/SKILL.md (+ ctx.py helpers, EMERGENT_NOTES.md). Golden rules and testing rules stay first.

## Current state (2026-12-08)
- Programme "Kharcha ka Ek Niyam + Har Type ka Apna Hisaab" (`/app/plan/plan_kharcha_ek_niyam_2026-12-07.md`): Phase 1 (pockets 1-6), Phase 2 (2.1-2.8) and Phase 3 (Cumulative real kharcha) ALL DONE IN PREVIEW, NOT LIVE until the owner publishes. Last reports: iteration_437 (wallet kharch in Checking), iteration_438/439 (Cumulative).
- Master list of remaining work: `/app/plan/plan.md` (B1-B9 done; next = section E open items in order, D only on owner's decision, F only on request).
- Simplicity programme (owner 2026-12-08, rules in `/app/AGENTS.md`): biggest modules first, same behaviour proven by API/UI snapshots, a useless/duplicate feature is removed only after owner's yes. Done in Preview (iteration_440): R1 reports_simple.py 2511->1673, R2 dead modules (~3.4k backend lines + 5 frontend files), R3 CompanyReportPage.js 2536->1416. R4-R12 (iteration_441): debug panel, 5 dead dashboard endpoints, old salary API + 2 orphan pages, ~800 dead backend lines, ~309 unused imports removed. Owner made me CTO (decide myself); Insights v1 kept (site-inactive proof reads it).
- Golden rules: `/app/memory/GOLDEN_RULES.md`. Test logins: `/app/memory/test_credentials.md` (ST7301 writable, WA2606 for wallet).
- Rules that must never break: Pending + 2nd Opinion count, final Rejected counts nowhere; dues and advance never netted; Jama, Baaki and Cumulative are "sirf jaankari, jod mein nahi"; supplier expense = challan/bill, supplier payment is not expense; lender expense = byaaj diya only.

## Files
- History of every checkpoint (2026-11-19 → 2026-12-08): `/app/memory/PRD_CHECKPOINTS_2026-11_12.md`
- What was built, by date: `/app/memory/CHANGELOG.md`
- Backlog: `/app/memory/ROADMAP.md` and `/app/plan/plan.md`
- 2026-12-08 (later): speed pockets (report check, Checking indexes, Monday slow line), monthly-book night-job fix, /inventory/reports fix, Detailed Reports Excel/PDF. Preview only; last report iteration_444 (100%). Details: CHANGELOG.md, ROADMAP.md.

- 2026-12-08: Phase 1B done (bank visibility). Phase 1C (1C.1-1C.3) and 1D (1D.1-1D.4) implemented and self-verified; next 1E Tax Office. Aapke aane par: opening retention marked 'Already earned' counts as Due regardless of date; no Expected Gross box on new receipt form (unbilled gross = 0) — owner to confirm.
- 2026-12-09: Expected Gross box, Dashboard Retention Due card, Tax Office (/tax-office) and Tax Payment entry done in Preview. Open: tax payment counts as kharcha before Checking (owner plan said after Checking) — decide; tax period not yet shown in Checking/payment detail; GST monthly view (1E.5) and CA Tax Credit (1E.6) next.
- 2026-12-09 (b): Tax period visible, GST monthly ledger, CA Tax Credit (In Audit only), refund bank picker done in Preview. Open: tax payment kharcha before Checking (owner decide); Other Income bank list needs Bank Master view permission for non-owner makers.
- 2026-12-09 (c): Phase 1J, 1K, 1L, 1M, 1F, 1G (Inventory 2 decimals, calendar, multi-site) and 1H (Recent First on lists/ledgers/reports, per screen per device; balances/totals/exports unchanged) built in Preview with self-checks. Review iteration_5 (30 findings): fixed 4 — refund double save on 423 retry, Challans section tick no longer gives Deal/Subcontract rights (own tick only), opening b/f balances no longer show income/expense on Receipt Positions, ledger Excel/PDF keep original order with Recent First. Open (owner discuss): GST sheet/ledger handling of cancelled receipts across FY & CA share period, Tax Office tax_due visible to receipt-only staff, GST sheet export right, older (v1) receipts for RA GST/retention actions; rest smaller suggestions in /app/.emergent/testing/reports/iteration_5/run-report.json.
- 2026-12-10: Owner plan /app/plan/plan.md (CA Module), order GST -> Tally -> CA hisaab. GST G1-G4 and Tally T1-T6 done in Preview (settings + section switches, ledger milaan with Tally XML, register + numbered batches, sudhaar list with ulta + naya voucher, Day Book milaan, backup tick + preflight + Hinglish read-me). Review iteration_6: 4 fixed (batch scope for CA, correction scope, Created+Altered confirm, RA GST % re-applied on gross change). Next: CA hisaab A1-A5 (CA view only).
- 2026-12-09 (d): Scale plan Phase 1 (/app/plan/plan.md '10 lakh staff') done in Preview: safety net, whole-app audit, 200-company LOADTEST ladder (cleaned), 5 speed/fairness switches, refund retry + Tally batch all-or-nothing, CA H1/H2/A1/A2. Capacity: /app/memory/CAPACITY_2026-12.md. Open items: ROADMAP 'Open after Scale Phase 1'. Not live until the owner publishes.
- 2026-12-09 (e): 13-pocket pre-1-Jan plan (/app/plan/plan.md) pockets 1–13 built in Preview with self-checks (tests/loadtest/check_*.py). Review iteration_8: 4 fixed (167, 163, 165, 171); open: 156 Dashboard lock race, 147/161 old batch history state/details, 162 Salary TDS journal timing, 169 Milaan Tally total is 'all sections on', 168 site-restricted CA login on Milaan, 175 staged switches. Readiness: memory/JAN1_READINESS.md. Not live until the owner publishes.


## Status 2026-12-09
Phase 1 programme (plan/plan.md) pockets 1-6 built in Preview; see CHANGELOG 2026-12-09 for evidence and open review points (iteration_9). Production untouched; nothing published.

- 2026-12-10 plan (/app/plan/plan.md): save-after speed (PREWARM_V1 canary ST7301/WA2606, POSITIONS_FAST_V1) met targets in Preview; Salary TDS event rules, CA history labels, receipt part refunds / RA GST memory, Jama overdue polish done. Open: see ROADMAP "Next (iteration_10)".
