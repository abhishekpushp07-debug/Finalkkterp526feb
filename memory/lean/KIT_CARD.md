# Lean Kit Card — kaunsi script kya saabit karti hai (one page)
All paths under `/app/backend/tests/tools/`. Run from `/app/backend`. Pipe any output through `lean/mask.py [N]` (masked, at most N lines).
R = read-only. W = writes (only where written). Login always via `tests/auth_session_helper.login_session` (no PINs in chat).

## Lean basics
| Script | Proves / does | Run |
|---|---|---|
| lean/mask.py | phones, emails, PINs, tokens, link keys -> [PHONE_1] ...; bounded lines | `cmd \| python3 tests/tools/lean/mask.py 40` |
| lean/census.py | every file: lines, module, frozen mark, risky-pattern CANDIDATES (nocompany, idleak, rejected, scope) -> /app/memory/lean/census.json | `python3 tests/tools/lean/census.py` / `census.py top rejected` |
| lean/ledger.py | reading ledger: pending / scanned / partly / read / reread (file changed) -> /app/memory/lean/ledger.json | `ledger.py init`, `ledger.py mark PATH read 1-80`, `ledger.py status MODULE` |
| lean/wait.py | waits in one script: url answers / file holds text / background run gone | `wait.py gone "pytest tests/x.py" 600` |

## Proof scripts (re-run, never rewrite)
| Script | Proves | R/W |
|---|---|---|
| p12_noauth_probe.py | every non-public /api route refuses without sign-in (401/403) | R |
| p12_cross_company_probe.py | company A with company B's ids gets none of B's names/numbers/id (every GET) | R |
| p12_owner_sweep.py CODE PHONE | every GET for an owner: no 5xx, no raw Mongo _id | R |
| p12_site_scope_probe.py | a site-limited person never sees another site's entry numbers (every GET) | R |
| p12_site_twin.py | site-limited answers do not change when other sites' entries are taken away | W (moves entries out and back; restores) |
| p12_static_company_filters.py | dict-literal Mongo filters without company_id (list for hand review) | R |
| p12_write_probe.py / p12_site_write_probe.py | writes with another company's / site's ids are refused (throwaway PR1212) | W (PR1212 only) |
| rj_fixture.py MODULE:NO | makes a FINAL Rejected fixture in ST7301 (two checkers) | W (ST7301 fixtures) |
| speed_map.py / speed_ops.py | every GET timed / DB trips + over-reading scans per route | R (speed_ops: profiler on, then off) |
| speed_same.py save\|compare | listed GET answers identical before/after a change | R |
| speed_load.py | answers/second on one worker, everyday mix | R |
| speed_writes.py | everyday save flow timing in PR1212 | W (PR1212 only) |
| ../test_speed_guards_iter416.py | same answers + trip budgets + login code size | R |
| lean/money_ledgers.py [codes] | every party ledger adds up (opening/rows/closing/running/due-advance) + Dues Book, Site parties, Total party dues, Party aggregate = -closing | R |
| lean/money_sources.py [codes] | every counting bill/payment in its party ledger once with its amount (payment = cash+TDS rows; reversals/refunds/salary kinds) ; no Rejected/cancelled row | R |
| lean/money_traces.py [codes] | Site trace grand + every site: lines = entries, bridges add up | R |
| lean/money_sites.py | Current Status Bill Value vs plain bills (OLD v25 model; v26 live rule differs by design - triage aid only) | R |
| lean/checking_edits.py | no Checked/2nd Opinion/Rejected kept after a CONTENT edit (audit v2 changed_fields, bookkeeping fields ignored) | R |
| lean/checking_drills.py [codes] | Current Status drill-downs: no final Rejected counted (reference lists may show it at 0 named REJECTED); 2nd Opinion listed | R |
| ../test_lean_money_checking_iter420.py | the 5 above on ST7301/FU1750/WA2606/PR1212 + trace bridge labels | R |
| lean/perm_rights.py / perm_static.py / perm_sites.py / perm_scope_all.py | denied rights all 403; policy review; limited ledgers = owner filtered; site canaries | R |
| lean/report_outstanding.py / report_registers.py / report_excel.py / report_ledger_excel.py | reports vs ledger families; registers; JSON = Excel; ledger Excel | R |
| lean/badge_parity.py [codes] | each Rejected badge = its list's Rejected total (30 days IST, own sites) | R |
| lean/app_milaan.py [codes] [--limited] | owner app: every report + tap levels = website numbers (raw sources); limited: no other-site canary | R |
| ../test_lean_perm_reports_iter421.py / ../test_lean_badge_app_iter422.py | guards for pockets A-D | R |
| lean/portal_privacy.py client CODE / ca CODE / calogin CODE | Client Portal + CA link + CA sign-in walls (ca makes ONE link, switches it Off) | R* |
| lean/files_audit.py [codes] | file bytes = stored sha256; files open only inside the rule; other company 404; no sign-in 401 | R |
| lean/salary_photos.py [codes] | salary payment photos follow the Salary payments wall | R |
| lean/backup_audit.py [codes] | backup health, newest nightly whole + reopens (recovery test stamps last_check), 30-day keep, nights | R* |
| lean/schedule_audit.py | crons.yml contract, secret first, 401 without it, night runs | R |
| ../test_lean_portals_iter423.py / ../test_lean_files_backups_iter424.py | guards for pockets A2 + E | R |
| lean/rejected_rows.py [codes] | entries behind each Loans/P2/FD/BG pill = the pill (count, window, walls) | R |
| lean/mobile_audit.py CODE LABEL [routes] | phones 360 + 390: sideways scroll, small taps, cut totals, tiny text, errors (Owner token, opens only) | R |

## Work rule (every pocket)
Before: 3–6 checks fixed (a count, a test, a number). After: proof from a real run. Same check fails 3 times -> stop, say why.
Every claim tagged **naapa** (measured) / **anumaan** (inferred) / **andaaza** (guess; not counted as done).
Business logic is never changed: if a number needs a rule change, write a note in /app/memory/lean/NOTES.md instead.
