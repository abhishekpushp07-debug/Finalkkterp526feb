# SitePe: Roadmap / prioritised backlog

Updated 2026-11-19. Owner language: Hinglish. Owner does not test himself: reviewer + testing agent after every step.

## NOW: Phase 1 (owner: "far more important"). PLAN ONLY so far, no code written
Full plan, findings and owner decisions: `/app/plan/PHASE1_MASTERS_REPORTS_PLAN.md`. Wait for the owner's "start" before coding.

- P0 Part A: Item identity chain. Item Categories -> Units (ask categories while adding a unit) -> Items (inside a category, no unit) -> Supplier (many categories) -> challan/bill shows only that supplier's items and that category's units. One item-category database everywhere.
- P0 Part A3: Stock by unit family. Owner chose "Jahan pakka hisaab ho wahi jodo" (kg/quintal/tonne add up; pieces/bags stay separate).
- P1 Part B: Excel/PDF export + date options on every report, KPI popup and Company Insights (KPI #38 Aggregate Expense confirmed missing both).
- P1 Part C: Drill-down popups much bigger, larger text, wide easy scrolling.
- Parked Part D: "PC": site-wise, for individuals. Owner will explain. Ask before designing.

Live diagnosis done (2026-11-19): unit `KG` and category `IRON` WERE saved on live (company EG9032); they looked missing because live caches master lists for 60 seconds. Item save fails with 400 (hard-coded form lists vs master names). No stuck lock. Live build does not yet contain the site-inactive feature. Empty duplicate company KK5528 exists on live: ask owner which one he uses.

## NEXT: Phase 2 (owner moved it here on 2026-11-19)
- P0: Site-inactive pre-image proof falsely passes (compares two 423 Locked replies). Do not rely on it until fixed.
- P1: Legacy `PATCH /api/sites/{id}/status` must return 410 for any payload.
- P1: Regression test of "Inactive sites" segments in remaining site-wise reports.
- P1: 7-day photo deletion for inactive sites with Restore; 120-day photo archive shelf.
- P2: Morning Control Email 7 AM IST; Approve/Check from report with 30-second timer; Inactive Parties threshold 1800 days.

## LATER: saved on owner's instruction ("memory me save kr lo", 2026-11-19). Not planned or designed yet
Employee tracking ("proper deep tracking"):
1. Kaun employee ne kya check kiya: per-employee record of every checking action.
2. Checking mein P2 bhi poora jaye: P2 entries must go through Checking fully (today Checking covers challans, bills, payments and Roznamcha).
3. Har employee roz website par kitni der raha, aur kis screen par kitni der.
4. Red alert when an employee's total time in a day is under 7 hours.
Ask the owner for details (who sees it, idle-time rule, working days) before designing.

## Standing notes
- Nothing is deployed to live unless the owner asks.
- 2000-user capacity not certified. Attachment storage / off-server backups status as recorded in PRD.md.
