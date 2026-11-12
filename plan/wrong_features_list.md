# Wrong / clutter features found (2026-11-12) — NOTHING removed yet, needs user approval

## A. Can create wrong money data (highest risk)
1. **Old salary entry screen** `/salary/old` (hidden URL, not in menu) + `POST /api/salary/entries` (`routers/salary.py`). Pays staff cash without a payroll slip, parallel to current Salary module. 0 records today.
2. **Old loan API** `POST /api/loans`, `/api/loans/{id}/interest-entries` (`routers/finance.py`, db.loans). Loans made here never appear in Loans page, lender ledger or reports. No screen uses it; old tests do. Caused the 2026-11-12 journey 404.
3. **Other Income delete** `DELETE /api/other-income/entries/{id}` physically deletes a money entry (no dated reversal). Known P0, assigned Batch 11 (D08).
4. **Seed Center** `/settings/seed-center` + `POST /api/seed/golden-v1/run`, flag `seed_center` ENABLED. Owner/admin can generate a full sample dataset (bills, payments, transfers) inside a live ERP.

## B. Developer tools inside the customer app (clutter)
5. **CI Pipeline** `/settings/ci-pipeline` + nightly regression job inside the live backend (`server.py` startup, 20:30 UTC). Earlier caused backend hang/502.

## C. Duplicate / overlapping screens (review before merging)
6. **Old reports page** `/reports/old` (hidden URL) — older registers duplicated in current report screens.
7. **Reports menu has 7 entries** (Reports Hub, Quick Reports, Full Reports (60), Expense, Inventory, Detailed, Site Transfer reports). The 175 reports live inside them, so merge only after their batches are verified.

## D. Small access / inactive items
8. Site picker shows names of sites a restricted user cannot open (data itself is blocked 403).
9. **Backup & Restore** menu visible while backups are inactive (storage not configured).

Rule: hide/remove only with user approval; keep history and existing records; no data deletion.
