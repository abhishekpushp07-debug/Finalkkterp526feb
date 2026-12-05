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

## Work rule (every pocket)
Before: 3–6 checks fixed (a count, a test, a number). After: proof from a real run. Same check fails 3 times -> stop, say why.
Every claim tagged **naapa** (measured) / **anumaan** (inferred) / **andaaza** (guess; not counted as done).
Business logic is never changed: if a number needs a rule change, write a note in /app/memory/lean/NOTES.md instead.
