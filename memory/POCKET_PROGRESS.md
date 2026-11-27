# 14-pocket plan (/app/plan/plan.md) — progress log (owner asleep: full authority, do not stop, small perfect pockets)

Owner instruction 2026-11-28: "Do not stop. Take all the decisions yourselves. Full authority. Small perfect pockets. Do not rush."
Still only for the owner: new cost, irreversible steps (photo delete switch stays OFF), Live deploy.

## How to work here (learned)
- Frontend is a static build: after UI edits `cd /app/frontend && yarn build && sudo supervisorctl restart frontend`.
- New interactive JSX (onClick/onChange...) needs a manifest entry: `node scripts/missing-control-policies.cjs <files> > m.jsonl && python3 scripts/fill-control-policies.py m.jsonl /tmp/rules_empty.json` (rules file = `[]`). Controls wrapped in `<ScopedControl policy=...>` need none.
- In-process tests: fixture `w` from `tests/test_cash_rules_lender_iter281.py` (WA2606 owner). Run from /app/backend: `python -m pytest tests/<file> -q -W ignore`. `tests/test_universal_report_iter261.py` runs from /app (`backend/tests/...`).
- Server "today" is IST. Between 18:30 and 24:00 UTC the UTC date is one day behind: never use `date.today()` in tests.
- Preview URL: read REACT_APP_BACKEND_URL from /app/frontend/.env. Login testids: login-company-code, login-phone, login-pin (PIN 4643), button "Sign In".
- Do NOT run tests/test_check_rules_api_iter278.py (mutates WA2606).
- Special Expense routes are policy action "view" => outside the save journal; they now call `reports_reread()` themselves.

## Done
- Pocket 1 Budget as-of past day + Month Excel/PDF — DONE, iteration_289 pass. Files: routers/budget.py (past_view_day, as_of), components/budget/BudgetAsOfBar.jsx, pages/BudgetPage.js. Tests: test_budget_as_of_iter287.py (9).
- Pocket 2 Hand spend on automatic heads — DONE, iteration_289 pass. Files: routers/budget.py (special_fields note rule, heads auto flag, reports_reread), universal_book/sources.py, SpecialExpensePanel.jsx. Tests: test_budget_special_auto_heads_iter288.py (4), test_budget_public_smoke_iter289.py (9).
  - Side fixes found by the checks: (a) Special Expense save did not refresh cached Company Insights for up to 3 min -> fixed; (b) Month tab did not re-read after a Special Expense save -> fixed; (c) Universal Book "Data checks" falsely said "Differs" for Total Expense when a company has a site-to-site transfer (FU1750 ₹4,800) -> check now nets the internal transfer and says why; no card number changed; (d) 3 old tests used the UTC date -> IST.
- Pocket 3 FD / BG "Abhi ka haal" — built + own tests pass (test_fd_bg_haal_iter290.py 15), screen checked; testing agent pending (run with Pocket 4). Files: backend/fd_bg_haal.py, routers/fd_bg.py (haal on list rows, watch in intent-summary), components/fdbg/Haal.jsx, BreakIntent.jsx (IntentBar haalPick/onHaal), FDPage.js, BGPage.js.

## Open findings (decide / fix in own small pocket)
- Budget "Salaries" row counts only slip salary (collection salary_payments). Salary typed on the old Salary Entry screen (/salary/old -> salary_entries + payments.payment_type=staff_salary) is NOT in it (WA2606: 3 x ₹10 on 2026-11-27). Fix would raise that row's automatic figure: show before/after.
- frontend/yarn.lock has old uncommitted churn (not from this work).

## Next
- Pocket 4 Current Status card: FD / BG info block (company + site), info only, no total touched.
- Then testing agent for Pockets 3+4, then Pockets 5-6 (Dues & Advance Book), 7-11 checks, 12-14 photos (delete switch OFF until owner).
