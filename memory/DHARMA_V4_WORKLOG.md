# धर्म pipeline v4 — work log (agent memory)

## Done (Dec 11 2026)
- P1 Home: `owner_app/home.py` (35 lines, `home`/`more` in /catalog).
- P2-P5 registers: `owner_app/regkit.py`, `r_registers.py` (bills, payments, challans, govt-receipts, other-income, daily-kharch, site-transfers),
  `r_registers2.py` (salary S01+payouts, labour, fee, kiraya, trip, stock-ledger). Group "registers". All 13 Report checks OK in ST7301+WA2606
  (`tests/owner_app_v4/check_registers.py`).
- P6 Create foundation:
  - Jaanch = dry run of the real website save: header `X-Dry-Run: <token>`; token in `business_commands.context.dry_runs` (in-process only);
    `business_commands/dry_run.py` (DryRun -> journal.rollback -> state rolled_back + dry_run:true -> DryRunDone exception handler in server.py, 200 JSON {dry_run, result, saved}).
  - `owner_app/create.py` (TYPES, field(), jaanch(), save() with Idempotency-Key -> website key `app:{type}:{key}`), `forms.py` imports form modules.
  - Reader.write(method, path, body, key, dry) in `owner_app/inner.py`.
  - Phone session writes whitelist: `owner_app/writes.py`, used in `phone.session_ok`.
  - Audit `via: "app"` in `global_audit/service.py` (from_app(context)).
  - Door routes in routers/owner_app.py: /create, /create/{key}, /create/{key}/options/{name}, /create/{key}/jaanch, /create/{key}.
  - Route policies added by `tests/owner_app_v4/add_policies.py` (format: indent=1, ensure_ascii=False). Restart backend after JSON change.
- Daily Kharch form (`forms_cash.py`) tested: jaanch leaves nothing (check_jaanch.py), save once + replay same entry + via app (check_save.py).

- Payment (forms_pay.py), Challan + Individual Bill (forms_goods.py, Decimal port of billPricing.js), Govt Receipt (forms_receipt.py), P2 deal/receipt (forms_p2.py): Jaanch tested in WA2606/ST7301.
  Bill happy path tested in ST7301 by turning website direct_bill switch ON then OFF again (both test companies have it OFF).
- Photos door (photos.py): website /api/documents chunked upload; 10 per entry from app (tested: 10th ok, 11th 409). writes.py whitelist updated.
- Checking door (checking.py): list, detail, open (30s), decide (checked/flagged/rejected + reason + confirmed), maker-checker, 2nd opinion. Tested in WA2606 with WK Checker / WK Checker Two.
- Phone session test (check_phone.py): website writes from phone 403; create menu per rights; unlink -> 401.
- IMPORTANT: route_policies.json entries must have the exact endpoint function name, else route becomes "unreviewed business" and gets wrapped as a command (caused 423 on photo complete). add_policies.py now rewrites entries.
- Guide v4: GUIDE_VERSION 4.0.0; tools/owner_app_guide.py makes 02 (with Home), 03, 07-CREATE.md; 01 §10-13, 05 §8, README, CHANGELOG, FINDINGS (N10, N11, D23-D27), guide_zip START_HERE.
  tests/owner_app_v4/guide_v4_proof.py = 13 register checks (ST7301+WA2606) into 04-MILAAN + samples create*.json, checking-list.json.
- Frontend: GlobalHistory.jsx shows "App se" badge (audit-via-app-{id}); yarn build done.

## Test data made (WA2606 / ST7301 only)
- WA2606 Daily Kharch EXP00042/2026-27 (₹3, "TEST pipeline v4 save"), 10+1 test photos, flagged then checked by WK Checker Two.
- ST7301 direct_bill switch toggled ON->OFF (history rows in company_switches).

## Next
- Testing agent run; fix findings. PRD update at finish.
