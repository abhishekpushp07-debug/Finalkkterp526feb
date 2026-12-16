# Backdate window (Owner 2026-12-16, "72 ghante") — Phase 1 build notes

Rule: a one-day entry may carry today or the 3 days before it (India time, day turns at midnight). Owner + Super Admin: any day.
Server: `backend/entry_window.py` (ENTRY_DATES = the covered save routes and their day field), called from
`business_commands/service.py:command_handler` (new entry: before the lock; edit: after the save ran, inside the journal, so a refused
edit rolls back). Phone saves go through the same website routes (owner_app/create.py -> reader.write) so they are covered too.
`GET /api/auth/entry-window` -> {today, earliest (None = any day), days, unlimited} for the forms.
Website: `<Input type="date" entry ...>` (components/ui/input.jsx -> ui/entry-date.jsx) = min day + Aaj/Kal/Parson/3 din pehle chips + hint.
Wallet: `backend/wallet_payee.py` adds `payee` (read-only lookups) to /api/roznamcha/ledger rows; `components/wallet/PayeeNarration.jsx`.

## Exception list: date-bearing saves deliberately NOT in the window (not an entry's day, keep their own rules)
Opening / setup: bank account opening_balance_date; wallet opening_date; opening-balances effective_date (+ its settlements date);
salary staff joining_date; equipment assignment_date; site retention_due_date; projects start / expected end; work-programme site start,
manual-executed as_of_date.
Terms / agreements: FD start / maturity / break-intent; BG issue / expiry / break-intent; loans start / end, loan rate-change date,
loan schedule effective_date; kiraya + fee agreements start / end / close; subcontract (theka) start, line from_date, reprice from_date.
Months / due dates: budget month; salary auto-make / payroll-run month; salary bank-file month + value_date; outstanding receivable due_date;
payment expected_return_date; supplier-settlement payment allocations allocation_date.
Switches: labour direct-bill `on`, site-photos switch `on`.
Future days: unchanged everywhere (each form keeps its own "not after today" or allowed-future rule).

## Wallet reports
Website Wallet ledger: name (bold) above narration (small); only one -> that one; same text -> once. No export exists on this page.
Cash Day Book already shows "Kisko / Kisse" and "Kis kaam ke liye" as two columns on screen and in its Excel / PDF: left unchanged.
Wallet balances / transfers summary are totals per wallet (no per-line narration): unchanged.
