# Budget PATCH Unblock Plan — P01.2

## Verdict: NO BACKEND CHANGE REQUIRED

The budget endpoint is NOT blocked. Rows exist in DB (12 rows confirmed).

## Root Cause of Confusion
`GET /budget/monthly` response shows `rows: []` because the API filters out
rows where `budget_amount == 0` (see `budget.py` line 272-273).

This is **correct display behavior** — a zero-allocated budget row shouldn't
clutter the UI. But it caused false "rows=0 → 404" assumption in P01 runner.

## Correct Bootstrap Sequence (already in run_P01.py)

```
1. POST /api/budget/recalculate?month=YYYY-MM-01&site_id=<site_id>
   → Updates auto values for all rows. Ensures rows exist in DB.
   → Status: 200 {"success":true,"updated_rows":N}

2. Subprocess DB query (read-only):
   monthly_budgets.find_one({month: "YYYY-MM-01"})
   → Returns {"id": "...", "budget_amount": 0.0}
   → This is safe — MongoDB read, no write

3. PATCH /api/budget/monthly/{row_id}
   Body: {"budget_amount": original_amount + 1.0, "reason": "ci-probe"}
   → Status: 200 {"success":true, "updated_fields":["budget_amount"]}
   → Only planning data modified. Canonical tables untouched.

4. PATCH /api/budget/monthly/{row_id}  (REVERT)
   Body: {"budget_amount": original_amount, "reason": "ci-probe-revert"}
   → Status: 200 — Full rollback
```

## Why This Is Safe
- Only `budget_amount` field changed (planning layer, not accounting)
- Immediate revert — DB state identical before and after
- No bills/challans/payments/ledger/report endpoints touched
- Canonical integrity gate passes (44/44) after this sequence

## Option 2 (Backend Change) — NOT NEEDED
No backend change is required. The current flow works correctly.
