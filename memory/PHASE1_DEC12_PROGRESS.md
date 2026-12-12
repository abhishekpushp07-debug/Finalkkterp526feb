# Phase 1 (plan 12 Dec 2026) progress — for the next session

- A (salary safety, recovery, joining date, small salary fixes, picker rights): done; checks `tests/owner_app_v4/check_dec12_a1.py`, `a3`, `a5` (BAD 0).
- B (phone pipeline review points): done 12 Dec; check `tests/owner_app_v4/check_dec12_b.py` (BAD 0) + `check_dec12_b_refused.py` (PASS).
  - Checking: card + detail `can_decide` = website rule (maker-checker, 2nd opinion, final Rejected); `/entries/{module}/{id}` without Checking right = own page, `read_only`; no own page (other_income, salary_payments) = 403.
  - R-BUG-308 kept website parity (open 403 for a person without workflow.checking.create; verify works the same as website).
  - Photos: Checking right alone = every photo only via the Checking door while unchecked/flagged; PDFs counted apart from 10 (`pdfs`); upload session stores `phone`; refused file erased (`drop_refused`).
  - Report check: `rk.core_check` (rows read apart by entry id), deeper level (`check.deeper`), empty checks never OK; people-register search count (`Ask.searched`).
  - Salary Register payouts: `designation` / `staff_search` params on `/api/detailed-reports/salary-payments` (payslip time); payslip rows open slips.
  - Owner's checks-only Jaanch switch: `POST /api/owner-app-links/jaanch`, `companies.owner_app_jaanch.checks_only`, Android app page `JaanchSwitch`; Jaanch answer has `mode` (`trial` / `checks_only`).
  - Govt Receipt GST (R-BUG-287): plan decision = existing website rule (latest receipt with GST); no change.
- C (6 new Creates) done 12 Dec: `owner_app/forms_transfer.py`, `forms_labour.py`, `forms_usage.py` (Trip, Kiraya), `forms_income.py` (Other Income, Fee);
  menu order = plan order (13 types); `create.may` (Fee = Fee create + Bill create, website rule); `create.Warn` (Trip double fare = warning + 'confirm_duplicate');
  photos MODULES + labour_register / trip_register / kiraya_register. Check `check_dec12_c.py` (BAD 0) with fixture person TEST v42 Create Only Six
  (9111107342, `make_create_six.py`, user 2ea338ed-6ee7-4632-9119-507b97486aa9).
- D done: `/version` `drafts` = {most 20, days 7, save_key_days 30, jaanch_again}; business_commands have no TTL (keys kept for good). `check_dec12_d.py`.
- E done 12 Dec: GUIDE_VERSION 4.2.0; `docs/owner-app/09-CHANGES-4.2.md`, `10-LOOK.md`, `look/` (10 jpg from `tools/owner_app_mockups.py BASE TOKEN_FILE`, live ST7301 answers via Playwright + /usr/bin/chromium; `design-4.2.json` from design agent);
  01/05/README/CHANGELOG/START-HERE/release checklist updated; 07 regenerated (13). Check `check_dec12_e.py` (BAD 0).
  NOTE: design_agent overwrote /app/design_guidelines.json (website's) — restored from git. NOTE: `ruff --fix` re-sorts owner_app/forms.py imports = breaks menu order; file now has `# ruff: noqa: I001`.
- Review iteration_19 done: fixed 352 (writes.allowed derives Create paths from create.TYPES), 350, 326, 311. Open: ROADMAP 'Open after review iteration_19'. Phase 1 complete; next Phase 2 of plan.md.
