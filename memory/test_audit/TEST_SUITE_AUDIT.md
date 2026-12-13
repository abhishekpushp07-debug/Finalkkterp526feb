# Test Suite Audit: SitePe website and the "धर्म" phone pipeline
Date: 13 December 2026. Auditor: E1 (acting CTO). This audit covers the automated tests in `/app`: `backend/tests`, `tests`, `ci`, and the phone-pipeline check scripts.

> **What this audit measures:** how many real failures the tests can catch. It does not measure whether the app works today.
> A low score here means "the tests cannot prove it", not "the feature is broken".

---

## 0. How the audit was run safely

- **Preview database never written.** Every experiment ran in a throwaway copy:
  - a separate `mongod` process on its own port, with its own disk under `/tmp`;
  - a separate backend server on its own port;
  - a copy of the code under `/tmp/audit/envN`, with every URL, path and port rewritten;
  - outside services cut off: photo storage, Redis, Stripe, AI keys, email key and cron secret all blank.
- **Code mutations only in the copy.** Each mutation was put back after its run (byte-compared). The repo code was never changed.
  - One old test (`batch16_salary_oracle`) rewrites `/app/test_reports/batch16_salary_oracle.json` when it runs. That file was restored from git, and from then on the copies send such writes to `/tmp`.
- **Forbidden items not touched:** `/api/cron/*` (7 files skipped), production, real companies, publishing.
- **Two incidents during the audit (no data lost):**
  1. **First scratch copy put in the preview mongod.** Its open-files limit is 1,024 and the preview DB alone holds about 900 files. The extra copy made mongod panic ("Too many open files") and restart.
     - I removed my own scratch copy at once.
     - Preview data was checked afterwards: 124,938 objects, all 9 companies present.
  2. **Too many parallel copies.** The pod has **8 GB memory / 2 CPUs** (the cgroup limit), not the 62 GB / 16 cores that `free` and `nproc` show. Four parallel copies made the whole pod restart twice (07:22 and 08:22).
     - Preview came back on its own both times. Data was checked again: 125,185 objects, all companies present.
     - From then on, only one copy at a time with a 0.25 GB database cache.
  - Both lessons are in `memory/test_audit/LEARNINGS.md`.

---

## 1. Complete inventory

| What | Count |
|---|---|
| Test / check files found | **635** (482 pytest files, 54 phone-pipeline check scripts, 99 helpers, tools and journeys) |
| Test functions (static count) | **4,663** (pytest collects **5,446** with parameters) |
| Talk to the server over HTTP | 457 files |
| Import the code directly (in-process) | 26 files (+101 that do both) |
| Use mocks or fakes | 53 files, mostly small fault-injection fakes |
| Contain skip paths | 190 files, 477 skip statements that fire when data is missing |
| Point at deleted companies (GC0001, XX0000, LO2600, …) | 70 files |
| Log in with the old password style or old company codes | 18 more files |
| Touch `/api/cron` (not run, by rule) | 7 files |
| Frontend unit / component tests | **0** (`craco test` exists, but there are no test files) |
| UI scripts (Playwright) | 33 files: tools and screenshot jobs, not a gate |
| CI | `.github/workflows` has only a weekly yarn-hygiene job. `ci/nightly.py` last ran on **26 Feb 2026**. **No test blocks a merge or a publish.** |
| One command runs everything? | **No.** `pytest tests` stops on a collection error (`backend.tests…` import) and 15 files cannot be collected. |

### What really happens when every file is run once (census)

Every file was run once in the throwaway copy. Raw data is in `data/census_*.jsonl`.

| Result | Tests | Share |
|---|---|---|
| PASSED | 2,153 | **42%** |
| ERROR (setup broke: login, fixtures) | 2,146 | 42% |
| FAILED | 421 | 8% |
| SKIPPED | 428 | 8% |

**By file:**
- 208 pytest files fully green.
- 114 mixed.
- **180 files where nothing passes**: 1,852 tests that protect nothing today.
- 18 time out.
- 15 cannot be collected.

**The 54 phone-pipeline check scripts:**
- 40 pass.
- **8 print `BAD n` and still exit 0.**
- 6 crash.
- **35 of the 54 never exit non-zero**, so any runner that reads exit codes reports them all green.

**Main failure reasons** (from the short summaries):
- **Old login / deleted company:** about 689.
- **Rules changed after the test was written:** many. For example:
  - "Seedha New Bill band hai"
  - site inactive
  - Reject now goes to 2nd Opinion
  - EMD return date now required
  - TDS deposit date "not after today"
- **Hard-coded dates that have since passed** ("date bombs"). For example:
  - `check_p2_tds_deposit.py` uses `"2026-12-13"` as "tomorrow";
  - `check_p2_haazri.py` expects today to be the 12th.
- **Frozen live numbers.** For example, `test_party_dues_public_iter340.py` hard-codes the dues as they were on the day it was written.
- **Not real failures (switched off in the copy):** photo storage (107) and rate limits (36).

### A real regression the suite did catch, but nobody ran

`test_simplicity_r13_r15_iter442::test_owner_app_check` fails because the phone pipeline's overall **Check everything** (`/api/owner-app/v1/check`) now says `ok: false`.
- This is confirmed on preview: 215 reports, 8 "not ok".
- All 8 are reports that need a pick first (Party Ledger, Transaction Summary, People Transactions, WP R1/R2/R3, Wallet Ledger, Staff Ledger). The overall check counts "needs a pick" as an error.
- **It came in with yesterday's 5.0.1 batch and is live.** The fix is small; it is the first pocket in the plan below.

---

## 2. Test-to-feature map

Files are matched to features by name, so these counts are approximate. "Passed in census" counts parametrised runs, so it can be higher than the static test count. Value-checking means the test asserts real values, not only a status code or a shape.

| Feature | Files | Tests (static) | Passed in census | Value-checking tests in live files | Mutation proof (§6) |
|---|---|---|---|---|---|
| Sign-in & PIN | 8 | 48 | 30 | 12 | M11 caught (2 tests), M15 caught (4) |
| Access rights, site & company walls | 22 | 185 | 69 | 87 | M07 caught (9), M16 caught (4), **M08 not caught** |
| Phone pipeline | 7 + 54 check scripts | 84 | 91 | 59 | 35 of 54 check scripts never fail by exit code |
| Emergency Lock | none by name (lives in phone tests) | – | – | – | M06 caught by 1 test only |
| Masters (parties, items, sites) | 36 | 392 | 123 | 144 | not mutated |
| Purchases (challans, bills, invoices) | 30 | 191 | 114 | 102 | **M02, M03, M14 not caught** |
| Payments, TDS, bank | 38 | 211 | 163 | 159 | not mutated |
| Expenses, Daily Kharch, Roznamcha, wallets | 32 | 285 | 287 | 182 | not mutated |
| Salary, Haazri, advances | 31 | 234 | 111 | 139 | M01 caught (6 tests) |
| Stock, inventory, transfers | 22 | 236 | 63 | 65 | **M10 not caught**; M12/M13 caught only by yesterday's test |
| Checking | 76 | 421 | 360 | 315 | M04 caught (2), M05 caught (6) |
| Loans, FD / BG | 22 | 194 | 122 | 90 | not mutated |
| P2 deals | 14 | 144 | 118 | 83 | not mutated |
| Registers & contracts | 41 | 251 | 176 | 176 | not mutated |
| Reports, ledgers, dashboards | 68 | 623 | 287 | 240 | M13: the Report check stayed green |
| CA book, Tally, exports, backups | 12 | 97 | 24 | 32 | not mutated |
| Client portal | 10 | 88 | 82 | 72 | not mutated |
| Photos & documents | 7 | 94 | 38 | 68 | storage switched off in the copy |
| Budget & opening balances | 13 | 88 | 58 | 44 | not mutated |
| Global History | 13 | 138 | 64 | 61 | not mutated |
| Save key (double-tap safety) | 21 files mention it | – | 36 | – | M09 caught (2) |
| Night jobs & email | 3 | 14 | 14 | 12 | cannot be run by rule; no in-process test of the salary auto-run |
| Screens (frontend) | 0 | **0** | 0 | 0 | nothing |

The per-feature data is in `data/coverage_map.json` and `data/flows.json`.

---

## 3. Weak, misleading and ineffective tests

The appendix **`WEAK_TESTS.csv`** lists **every** weak or dead test: **2,757 rows**, each with file, line, test name, weakness, the defect it lets through, and the stronger check it needs. The patterns, with real examples:

| # | Pattern | How many | Real example | Defect that escapes | Stronger check |
|---|---|---|---|---|---|
| W1 | **Test skips itself when the check fails** | 101 tests can skip themselves; at least 1 skips on a broken rule | `test_audit_pc_iter263.py:334` "balance invariant": `if abs(current - expected) > 0.5: pytest.skip(...)` | A wrong wallet balance shows as *skipped*, never *failed* | `assert abs(current - expected) <= 0.01` |
| W2 | **Assertion that can never fail** | 11 (5 with `or True`, 6 with `len(x) >= 0`) | `test_rejected_salary_tds_t2t_iter398.py:220` `assert slips["A"] not in pending or True`; `test_fd_bg_module.py:541`; `test_checking_module.py:256` | A rejected slip still shows in the pending list | `assert slips["A"] not in pending` |
| W3 | **Only the answer code is checked** | 512 success-only and 461 refusal-only tests across the suite (216 and 289 of them in live files) | `test_audit_flags_enabled.py:278` only `status_code == 200` | Wrong totals, wrong rows, other company's rows | Assert saved figures, read the record back |
| W4 | **Refusal checked, "nothing written" not checked** | 289 | many "403 for viewer" tests | The server says 403 **but writes anyway** | After the refusal, count rows / balance / history and assert unchanged |
| W5 | **Accepts both allowed and denied** | 35 `in (200, 403)`, 41 `in (200, 404)`, 1 accepts **500** (`test_ultimate_erp_mutations.py:843`) | | Permission regressions, missing routes, crashes | One expected outcome per role |
| W6 | **Oracle compares the data with itself** | `canonical_verification/test_batch16_salary_oracle.py` | Puts slips with a ready-made `net_salary` into the DB, then compares the DB with the same rows ("oracle is for seeded data"). The API's maths is never compared. | Any salary-maths bug (M01 was caught by other tests, never by this one; this file also fails at baseline) | Feed attendance and rates in; assert hand-worked net pay |
| W7 | **Report check = pipeline vs website** | All phone Report checks | M13 made stock value 10% too high everywhere: `real-stock-status` check still **OK** | Any calculation bug shared by website and phone (both read the same code) | Fixed fixture figures worked out by hand (independent oracle) |
| W8 | **"Nothing to compare" handled inconsistently** | `check_registers.py` (BAD 8 on empty registers); overall check now fails on "needs a pick" | | Red that is not real trains people to ignore red | Count "empty" separately; a pick-needed report gets a sample pick |
| W9 | **Check scripts print BAD but exit 0** | 35 of 54 | `check_g5_guide.py`, `check_checking.py`, … | Any CI or runner reports green | `sys.exit(1 if bad else 0)` |
| W10 | **Date bombs** | 2 proven (`check_p2_tds_deposit.py:30`, `check_p2_haazri.py:34,44`); 67 files hard-code dates after today, and the ones that mean "today" or "tomorrow" break as the calendar moves | "2026-12-13" as tomorrow | The test is wrong after that date and gets ignored | Dates relative to the IST server day |
| W11 | **Frozen live numbers** | `test_party_dues_public_iter340.py` `EXPECT` | | Fails as soon as anyone enters data, so real failures are ignored too | Build a fixture with known numbers |
| W12 | **Dead tests** | 1,852 tests in 180 files never pass | `test_ultimate_erp_mutations.py` (197 tests, GC0001 deleted), `test_qa_full_harness.py`, `test_launch_certification.py` (old company codes) | Everything they were meant to guard | Rewrite on ST7301 / WA2606 fixtures or retire |
| W13 | **Write tests off by default** | 16 files gated by `WRITE_SETUP=1` / `CJ93_ALLOW_SETUP` | `test_iteration114_*`, `connected_journeys/*` | The strongest money journeys never run | Run them in the throwaway env by default |
| W14 | **Reports claim 100%** | 461 of 623 percentage claims in `test_reports/iteration_*.json` say 100% | | "All green" while 42% of tests error | Report pass / fail / error / skip counts, never "100%" with skips |

---

## 4. Mocking and isolation

- **Mocking is not the problem.** Only 53 files mock anything. Most of them are honest fault injection: fake DB errors in `test_iteration117_fault_injection.py`, rollback in `test_iteration113_*`, bank fences.
  - My own `check_g5_exact_item.py` uses a small fake DB with its own `match()`. That is fine for exact-item rules, but it may not behave like Mongo for `$elemMatch` and similar operators.
- **The real problem is the shared live environment:**
  - **Shared database.** 558 files (457 HTTP-only + 101 mixed) hit the one preview server and database. Writes stay in ST7301 and WA2606 (by design), but **142 writing files have no clean-up or reversal at all**, so counts drift and tests "measure from what they find at the start".
  - **Order and shared state.** 129 files use module- or session-scoped "created" state, and 37 are numbered step-by-step journeys (order-dependent).
  - **Login pacing.** Logins are paced about 9 s apart to avoid the lock-out; 36 failures were rate limits, so tests flake.
  - **Unrealistic data.** Seeded tests write fake rows straight into Mongo (`salary-test-co-001` and similar), skipping validation, so their data is not like real entries.

---

## 5. Important missing regression scenarios

1. **Bill / challan maths.** No live test fixes the result of GST %, discount, transport / loading charges or paise rounding (M02, M03, M14 all survived).
2. **Company walls.** No test proves that WA2606 can never see an ST7301 bill in the Bills list (M08 survived). There is no sweep over every list and report.
3. **Stock never below zero.** No test tries to issue more than is in stock and checks for a refusal with the stock unchanged (M10 survived).
4. **Independent report figures.** No fixture with hand-worked totals for the key reports (stock value, party ledger, outstanding, salary, P&L).
5. **Night jobs.** The 1 Feb 2027 salary auto-run, morning mail and night backups have no in-process test with a fake clock.
6. **Refusals write nothing.** 289 refusal tests do not read back.
7. **Emergency Lock.** Only one test catches a session getting past the lock (M06).
8. **Screens.** No automated test opens a page and checks what the owner sees.
9. **Failure paths.** Photo storage down, email down, DB timeout during a save (partly covered by fault injection, not by journeys).
10. **Overall phone Check.** The regression above shows that nobody runs the suite before a publish.

---

## 6. Mutation testing results

Each mutant is one deliberate bug, put only into the throwaway copy. Each run started from a fresh copy of the preview data, and the baseline was run first on the same fresh data.

| # | Deliberate bug | Result | Caught by |
|---|---|---|---|
| M01 | Salary net pay ignores deductions | **Caught** (6 of 22) | `test_salary_options_iter321`, `test_salary_correct_slip_iter323`, `check_p2_slip_carry` |
| M02 | Bill discount not taken off the grand total | **NOT caught** | – |
| M03 | Line GST divided by 1000 instead of 100 | **NOT caught** | – |
| M04 | Maker may check his own entry | Caught (2 of 29) | `test_check_rules_api_iter279`, `test_p28_wallet_checking` |
| M05 | Reject / Flag without a reason accepted | Caught (6 of 13) | `test_check_rules_api_iter279` |
| M06 | Emergency Lock lets signed-in sessions through | Caught (1 of 24) | `test_owner_app_p3` only |
| M07 | Site-limited people see every site | Caught (9 of 29) | site-limit tests |
| M08 | Bills list loses its company filter | **NOT caught** | – |
| M09 | Same save key with different values replays the old save | Caught (2 of 14) | `check_p2_refund_key`, `test_iteration113_*` |
| M10 | Stock may go below zero | **NOT caught** | – |
| M11 | PIN locks after 6 wrong tries instead of 5 | Caught (2 of 35) | `test_sign_in_pin_iter257` |
| M12 | Real Stock Status item filter back to "same name" | Caught (1) | only `check_g5_exact_item` (written yesterday) |
| M13 | Stock value 10% too high, website and phone alike | Caught (1) | only `check_g5_exact_item`; **the phone Report check stayed OK** |
| M14 | Paise rounding cuts down instead of half-up | **NOT caught** | – |
| M15 | Old session still works after the PIN changed | Caught (4 of 25) | `test_owner_app_p3`, `test_sign_in_pin_iter257` |
| M16 | Central permission gate lets everyone in | Caught (4 of 34) | `test_lean_perm_reports_iter421`, `test_p10_iter296`, `test_phase2_section_access_iter250` |

**Score: 11 of 16 caught (69%).**
- 5 are not caught at all, and all 5 are about **money or walls**.
- Several "caught" results hang on a single test.

**Wide net for the survivors:** each survivor was run again against every *live* test file that writes bills or checks walls.
- **Bills.** M02 + M03 + M14 were put in together and run against 27 live bill-writing files (167 passing tests). **Still not caught: 0 of 167 failed.** Discount, GST and rounding can all be wrong at the same time and every test stays green.
- **Company walls.** M08 was run against 18 live company / isolation files (146 passing tests). One test turned red, but it was `test_launch_certification::test_1_invalid_credentials` getting a **429 rate limit instead of 401**: a flaky login, nothing to do with the Bills company filter. **So M08 is effectively not caught, and the run itself showed the flakiness problem.**
- **Stock.** The wide run was stopped to save time and memory. A static search found that **no test anywhere asserts the "Insufficient stock" refusal**, so M10 cannot be caught by the current suite.

Raw results are in `data/mutants/*.json`. The harness is `mutate.py` and `wide_run.py`; rerun it after a pod restart with `make_env.py 1`.

---

## 7. Exact test improvements, ranked by business impact

| Rank | Improvement | Proves it works when |
|---|---|---|
| 1 | Fix the overall phone **Check everything**: needs-a-pick reports get a sample pick, not an error | `test_owner_app_check` green on preview |
| 2 | **Bill maths golden tests**: `transaction_validation` with hand-worked lines (qty × rate, GST 5/12/18/28, discount, charges, half-paise), plus one API test that saves a bill without totals and reads back the grand total | M02, M03, M14 caught |
| 3 | **Company-wall sweep**: for every list / report route in `route_policies.json`, WA2606 owner results contain no ST7301 id, and the reverse | M08 caught |
| 4 | **Stock floor test**: issue more than in stock → 400; stock, ledger and history unchanged | M10 caught |
| 5 | **Independent report oracle**: a fixture company built by script with hand-worked figures for the 15 key reports; Report checks also compare with these numbers | M13 caught by a report test |
| 6 | **Exit codes**: the 35 check scripts exit 1 on BAD | runner sees red |
| 7 | **Refusal = nothing written**: the 289 refusal tests read back | a "403 but saved" mutant is caught |
| 8 | **Remove the escape hatches**: W1, W2, W5 (skip-on-fail, `or True`, `>= 0`, accept-any-status) | – |
| 9 | **Retire or rewrite the 180 dead files** (1,852 tests); relative dates; no frozen live numbers | census: 0 dead files |
| 10 | **One-command release gate** in the throwaway env (< 20 min, one env, low memory): items 1–7 plus key journeys, run before every publish; a 16-mutant smoke run monthly | gate red blocks publish |
| 11 | **Night-job tests in-process** with a fake clock (salary auto-run 1 Feb 2027, mails, backups); no `/api/cron` calls | wrong month / double run caught |
| 12 | **Screen smoke tests** (Playwright) on the throwaway env for 10 key screens | a broken page is caught |

---

## 8. Twenty-level score (test trust, 100 marks each)

| # | Level | Marks | Why |
|---|---|---|---|
| 1 | Bill maths (GST, discount, charges, rounding) | **15** | M02, M03, M14 not caught |
| 2 | Salary and net pay | 60 | M01 caught by 6; the "oracle" never checks the API; the p1 suite is all skipped |
| 3 | Stock and inventory | 30 | M10 not caught; M12/M13 caught only by yesterday's test |
| 4 | Payments, TDS, ledgers | 45 | many live tests; not mutated; date bombs and frozen numbers |
| 5 | Checking (maker-checker, reasons) | 70 | M04 and M05 caught |
| 6 | Rights / permission gate | 70 | M16 caught by 4 |
| 7 | Site walls | 75 | M07 caught by 9 |
| 8 | Company walls | **15** | M08 not caught |
| 9 | Save key / retry safety | 65 | M09 caught by 2 |
| 10 | PIN, sessions, Emergency Lock | 60 | M11/M15 caught; M06 by 1 test only |
| 11 | Phone pipeline = website | 55 | strong parity checks, but they compare the system with itself |
| 12 | Report figures right on their own | **20** | M13: Report check stayed green |
| 13 | Screens (frontend) | **5** | no UI tests in any gate |
| 14 | Negative and boundary cases | 45 | many refusals, 289 without read-back; the PIN boundary was caught |
| 15 | Failure paths (storage, email, DB error) | 40 | some fault injection, no journeys |
| 16 | Reliability (flaky, order, dates) | 25 | rate-limit flakes, 37 ordered files, date bombs |
| 17 | Isolation (throwaway env) | 15 | default runs hit the shared preview DB |
| 18 | One command + release gate | **5** | no gate; nightly stale since Feb; suite cannot collect |
| 19 | Suite hygiene (dead, skip, always-true) | **10** | 42% of tests error; 1,852 tests in dead files |
| 20 | Honest reporting (green means green) | 15 | 35 scripts exit 0 on BAD; "100%" claims |
| | **Average** | **≈ 38 / 100** | |

---

## 9. Phase plan (needs Owner permission before any fix)

Every pocket changes **tests and test tools only**, except pocket F1 (one small fix in `owner_app/check.py`). Each pocket is proven by re-running its mutants in the throwaway env. Nothing touches the preview or production data.

| Phase | Pocket | Done when |
|---|---|---|
| F1 | Fix the overall phone Check (needs-a-pick → sample pick) | preview `/api/owner-app/v1/check` ok, `test_owner_app_check` green |
| T1 | Throwaway test home: one-env tool in `backend/tools/test_env/` (low memory), fix the 15 collection errors, exit codes for the 35 check scripts | `gate` command runs end to end |
| T2 | Money guards: bill maths golden tests, stock floor, rounding | M02, M03, M10, M14 caught |
| T3 | Walls: company-wall sweep + site-wall sweep over all list / report routes | M07, M08 caught; sweep runs in < 5 min |
| T4 | Independent report oracle: fixture company + hand-worked figures for 15 key reports | M13 caught by report tests |
| T5 | Clean-up: rewrite or retire 180 dead files, remove escape hatches, relative dates, refusal read-backs, triage the 421 failing tests (first the money-tie ones: TDS register vs CA book, payment TDS CA, salary TDS CA, party dues, lock proof) | census: 0 dead, 0 always-true, every failure explained |
| T6 | Release gate: one command, < 20 min, run before every publish; monthly mutant smoke; honest counts | gate blocks a bad publish |
| T7 | Night jobs in-process (fake clock) and 10 screen smoke tests | night-job and screen mutants caught |

---

## 10. Files of this audit
- `memory/test_audit/TEST_SUITE_AUDIT.md`: this report.
- `memory/test_audit/WEAK_TESTS.csv`: every weak or dead test (2,757 rows).
- `memory/test_audit/data/`: census, mutants, inventory, asserts, coverage, flows, the preview overall-check result.
- Scripts: `make_env.py` (throwaway env), `census.py`, `mutate.py`, `wide_run.py`, `inventory.py`, `asserts.py`, `coverage.py`, `flows.py`, `weak_tests.py`, `report_data.py`.
- `memory/test_audit/LEARNINGS.md`: the safety lessons.
