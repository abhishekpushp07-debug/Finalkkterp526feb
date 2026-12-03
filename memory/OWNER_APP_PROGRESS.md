# Owner app "धर्म" — pipeline build log (plan: /app/plan/plan.md, approved 2026-11-30, three phases without stopping)

Owner rules: small perfect pockets; no "Go" between phases; ONE Hinglish report at the very end; no questions (a pocket only the owner can answer goes to "Nahi bani"); everything Preview only; Phase 1+2 touch no website screen / number / right / sign-in.

## Design (decided once)
- Door: `GET /api/owner-app/v1/...` in `backend/routers/owner_app.py`, package `backend/owner_app/`.
- The pipeline reads the WEBSITE'S OWN endpoint inside the server (`owner_app/inner.py`, httpx ASGITransport, the person's own Authorization) → same guard, same rights, same number. No formula in the pipeline.
- Answer = one "section" in the Universal Report block words (`universal_book/blocks.py`: headline, tiles, table, facts, note, heading, bars, donut, columns, bullets) + `entities` (pages). Numbers raw + `kind`; the app only formats. `open` on a tile / row = the next level (another report id + params).
- `owner_app/registry.py` = the single list of reports (10 points each). Catalog endpoint and `docs/owner-app/REPORTS.md` are both made from it (`backend/tools/owner_app_guide.py`).
- New routes are registered in `access_control/route_policies.json` as kind "self" with a note (rights are enforced by the inner website endpoint).
- Guide lives in `/app/docs/owner-app/`.
- Test helpers (not in repo): `/root/oa_tok.py` (tokens → /root/oa_tokens.json), `/root/oa_get.py`.

## Pockets
(see below; update after every pocket)
- [x] P1 catalog (`/catalog`), P2 lists (`/lists`, `/lists/{key}`; 10 lists), P3 Current Status (3 ids), P4 Total Party Dues (3 ids), P5 check (`/check`, `/check/{id}`) — all green for FU1750 / JO2026 / ST7301 owners (2026-11-30). Rights: site-limited user gets only his sites; no-access user 403; no token 401.
- [x] R1 Company Insights (`owner_app/r_insights.py`, 9 ids: page, kpi, drill (27 card kinds via /kpi-drilldown), suppliers, parties, site-suppliers, site-parties, loans, expenses). Check green in 3 companies; walker opened 112 links for ST7301 with 0 failures.
- Kit: `ask.offer(key, options)` = a report's own pick-list → `applied.choices`; `ask.carry()` passes filters to the next level; `ask.rows()` pages already-searched rows; `kit.fixed` = JS toFixed; `kit.js_round` = Math.round.
- Local test tools (not in repo): `/root/oa_tok.py` (refresh tokens), `/root/oa_get.py`, `/root/oa_walk.py <actor> <report> [depth]` (follows every `open`).
- Route drift guard (`tools/route_drift_guard.py`) was ALREADY failing before this work (inventory of 517 routes is months stale, ~380 uncatalogued routes). Not touched; goes to Findings.
- FINDINGS so far: (F1) website "Active Loans" card opens the Loan Aggregate popup with an empty list (loan list rides only on the "Loan Aggregate Report" card) — pipeline mirrors the website. (F2) `/api/users` returns all users to a site-limited user (existing behaviour; pipeline uses `/api/access-control/users`, Owner/Super only).
- Decision: Reports Hub catalogs (simple 26, advanced 59, expense 9, inventory 10 reports) are NOT in the owner's section-5 list → not in the pipeline; listed in guide appendix + "Nahi bani / owner tay kare".
- TODO next: inventory specs (no `read`) for R2..R10 in registry → `tools/owner_app_guide.py` → docs/owner-app/*.md (G0, G1, G2) → pytest `tests/test_owner_app_p1.py` → testing agent Phase 1 → Phase 2 builds.
- [x] Guide tool `backend/tools/owner_app_guide.py` (02-REPORTS, 03-GLOBAL-LISTS from registry; `--live BASE /root/oa_guide_tokens.json` → 04-MILAAN + samples). Hand-written: docs/owner-app/README.md (G0 + golden rules per phase), 01-PIPELINE.md, 05-APP-RULES.md, 06-FINDINGS.md, CHANGELOG.md.
- [x] `owner_app/planned.py` = not-yet-built reports (17) shown in guide as "abhi baaki"; delete a line when its module is built.
- [x] `backend/tests/test_owner_app_p1.py` 25 passed (2026-11-30).
- Next: testing agent Phase 1 → Phase 2 modules in order: universal (door /universal/*, pass-through of /api/universal-report/*) → books → ledgers → p2 → pc (no PC data in test companies: create test PC entries in a test company) → govt-money → employee-tracking → global-history (NEVER pass password_hash / old_values raw: F3) → checking (read-only).

## Fork 2 notes (2026-11-30, after compaction) — READ FIRST
- Built + self-tested before this fork: R2 universal (`owner_app/universal.py`, door `/universal/*`), R3 books (`r_books.py`: dues-advance-book(+.type,.party), bank-book, loan-interest, site-cost, cash-day-book(+.site), audit-book(+.section,.master)), R4 ledgers (`r_ledgers.py`), R5 P2 (`r_p2.py`, 5 ids), R6 PC (`r_pc.py`, 5 ids), `views.py` (website SectionReportView config in Python). Phase-1 testing agent: iteration_339 = 52/52, only minor (users list cap) → already fixed (`lists.CAP`).
- Finding ids used in code: F1 Active Loans card empty popup; F2 route drift guard stale (docs) ; F3 global history raw old_values/password fields (never pass raw); F5 source-book pick-lists give 25 names by prefix; F6 Bank Book table footer > Money in tile (dated opening line); F8 P2 party filter = suppliers only, 80. (F4, F7 free.) Also noted: /api/users returns all users to site-limited user (pipeline uses /api/access-control/users).
- R7 govt-money sources: `/api/reports/tds-register?fy=2026-27&quarter=FY|Q1..Q4&site_ids=` (right reports.financial.view; tabs individuals/from_bills(+deposits)/from_payments/from_salary(+salary_deposits)/govt; tiles; basis[]), `/api/salary-tds/pending?month=` (finance.salary.view), `/api/reports/financial/tax-summary?period=fy|year|quarter|month|week|today&from_date&to_date` (reports.financial.view; SectionReportView config 'Tax Source Bridge' in frontend incomeReportConfig.js; NO site filter on server → Finding F4).
- R8 employee tracking sources (`/api/employee-tracking`): `/daily?day` `/summary?date_from&date_to[&user_id]` `/checks?user_id&day` `/weekly-report?week` (all admin.employee_tracking.view), `/me` `/score?month` `/activity?user_id&day` `/timeline?user_id&day` (self). Website tabs: Roz ki report (Din/Hafta/Mahina), Sab employees, Monday report, Mera samay (non-owner), Mahine ka score.
- R9 global history: `/api/global-audit?module&record_id&actor_id&from_date&to_date&before_time&before_id&limit<=100` Owner/Super only (`require_super`); events have old_values/new_values/changed_fields (already `clean`ed = secrets redacted). Pipeline passes ONLY changed_fields (website shows the same), never old_values/new_values.
- R10 checking: `/api/checking/pending?module&include_legacy&search&light=true` (workflow.checking.view) → entries (light), total, types[{key,label,count}], legacy_total, capped, cap=500. Website tabs: All Pending (unchecked) / 2nd Opinion (flagged); filters module, sites, search, from/to; 50 at a time. READ-ONLY in pipeline (no open/verify).
- Then: R11 guide v2 (`python tools/owner_app_guide.py [--live BASE /root/oa_guide_tokens.json]`), tests `tests/test_owner_app_p2.py`, testing agent Phase 2, then Phase 3 (load clerk-auth skill first).

## Fork 3 notes (2026-11-30 evening) — READ FIRST
- PHASE 2 BUILT + SELF-CERTIFIED. Registry = 55 reports / levels, `planned.REPORTS = []`. New modules this fork: `r_govt.py` (tds-register, salary-tds-pending, tax-summary), `r_tracking.py` (10 ids), `r_history.py`, `r_checking.py` (read-only: counts + list, NO entry detail), `universal.py` now also has a registry report `universal-report` (cover page, `door: "universal"` in catalog) + check.
- Every report has its own check (added: loan-interest, site-cost, pc.site-wise, pc.officer-wise, pc.summary, employee-tracking.me). `/check` = 31 reports per owner.
- `registry.allowed`: `anyone` (tracking self pages), `boss` (Owner/Super only: universal, global-history), `wide` (company-insights hidden from site-limited person, like the website).
- Bug fixed: PC inner drill lost `group` (kit.Ask.carry() skips key "group") → r_pc passes it explicitly.
- Lint clean for owner_app/ + tools/owner_app_guide.py (B008 on router = codebase baseline).
- Tests: `tests/test_owner_app_p1.py` (25), `test_owner_app_p1_agent.py` (27), `test_owner_app_p2.py` (16) all green. P1 expectations updated: no-access catalog = only employee-tracking self pages; lists are a superset of the 10.
- Local cert tools (not in repo): `/root/oa_cert.py actors depth` (check + walk, flags HOLLOW drills), `/root/oa_univ.py actor [books]`, `/root/oa_univ_filters.py actor`. Results: 4 owners 752 check lines OK, 869 links 0 fail; universal 5 books ST + 2 FU byte-identical incl. PDF/XLSX; 42 filter cases.
- 4th test company for PC: WA2606 (owner 9111102606; token key `wa_owner`). Created there via website API: officer "TEST owner-app Officer B", PC00138/139/140 (₹4,700.75). In ST7301: 2 officers "PC Test Officer A/B" set inactive (no entries: no Factory Cash Wallet).
- Guide v2 written: GUIDE_VERSION 2.0.0; `python tools/owner_app_guide.py --live BASE /root/oa_guide_tokens.json` (4 companies A=FU, B=JO, C=ST, D=WA). `samples/universal-proof.json` is hand-fed from /root/univ_*.log. 06-FINDINGS has F1–F12, N1–N3, D1–D9.
- Sporadic 35–70 s latency is NOT server side (PERF log shows <1 s) → Finding F12.
- NEXT: testing agent Phase 2 → fix → Phase 3 (clerk-auth skill loaded: existing-auth recipe = extend in place). Phase 3 design decided (see below).

### Phase 3 design (decided, not yet built)
- Hash of codes: PBKDF2-HMAC-SHA256, pepper derived from JWT_SECRET_KEY (no new env key), deterministic (lookup by code alone). Collections: `owner_app_links`, `company_emergency` (_id = company_id), `security_code_guard` (per-IP wrong-code counter with doubling).
- App endpoints (public): `POST /api/owner-app/v1/phone/link {code}` → device_key (shown once), `POST /phone/open {device_key, pin}` → token with claim `oal` (link id), `POST /phone/unlink {device_key}`, `GET /api/owner-app/v1/alive`. Per-phone PIN counters (5 wrong → 15 min doubling; 20/day → unlink); website `user_pins` failures untouched.
- Website (Owner only): `/api/owner-app-links` (list / approve → 8-digit code, 10 min, single use / unlink / unlink-all; max 5), `/api/security/emergency` (state + events; set codes with PIN, old Open code to change; "Choose a different code", 3/day).
- Lock/Open through `POST /api/auth/login` when pin is 6 / 10 digits (company code + phone optional); wrong code falls through to today's answer. Locked company: every signed-in request and every sign-in → blank (white) answer; sessions made before the lock die after Open. Mail/alerts skip a locked company; backup untouched.
- Frontend: PinField maxLength prop (login passes 10, still 4 boxes), white screen state, 60 s alive check, Settings → "Android app" and "Security" (owner only).

## Fork 4 notes (2026-11-30 night) — PHASE 3 BUILT; READ FIRST
- Backend (new files): `emergency_lock.py` (prints, session_gate, by_sign_in, set_codes, alive), `owner_app/phone.py` (approve / link / open / unlink, per-phone PIN counters), `routers/owner_app_phone.py` (11 routes; all in `route_policies.json` = 915 policies).
- Backend (small joins in old files): `deps.get_current_user` (session_gate in the same gather), `routers/auth.py` (login: code in PIN box; login / pin-create / signup-employee / refresh blank when locked; token claim `ce` = lock epoch), `ca_book/share.py` (CA link blank), `owner_mail.deliver` + `morning_mail` + `haazri_summary` (no mail), `photo_archive` (no night delete), `asgi_middlewares` (context `app_inner`), `owner_app/inner.py` (marker header), `server.py` (router + indexes).
- Phone session (`oal` claim): only `/api/owner-app/v1/` paths (else 403); stopped person → 401; unlinked → 401 "Unlinked"; PIN changed → 401 (existing pv rule).
- Frontend: `services/blankScreen.js` (451 watcher), `AuthContext` (blank state + 60 s `/auth/alive`), `App.js` BlankGate, `pages/AndroidAppPage.jsx`, `pages/SecurityPage.jsx`, `components/ownerApp/PhoneParts.jsx`, `PinField maxLength`, LoginPage (6 / 10 digits need no company code / phone; `pin_step: again`), Layout (2 owner-only Settings entries), `pagePolicies.js`, 15 reviewed entries in `controlPolicyManifest.json`. `yarn build` green.
- Tests: `backend/tests/test_owner_app_p3.py` (run ALONE; locks WA2606 ~2-3 min and always opens it; reads TEST_LOCK_CODE_WA2606 / TEST_OPEN_CODE_WA2606 from test_credentials.md; never deletes: guard counters are put back with updates). `/root/p3_roles.py` = every role of every test company signs in the old way. `/root/p3_regress.sh` = P1 + P1 agent + P2 + iter325..333 one by one.
- NOTE: backend runs with `--reload` and watches tests/*.py too: editing ANY .py under backend restarts the server (do not edit while a suite runs). `app-api` (8002, internal, no reload) must be restarted by hand to load new code.
- Guide v3: 05-APP-RULES (sections 3, 4, 5, 7 final), 01-PIPELINE (phone addresses, 401 / 403 Unlinked / 429 / 451), README (Phase 3 golden rules + hand-over checklist), 06-FINDINGS (F13-F15, N4-N9, D10-D22), CHANGELOG 3.0.0.
- Decisions: CEO panel NOT blanked by a lock (F13, owner decides). Hash key derived from JWT_SECRET_KEY (F15: never rotate it while a company is locked).

### Final verification (2026-12-01 early morning IST) — ALL THREE PHASES DONE IN PREVIEW
- Suites (each alone): P1 25, P1-agent 27, P2 16, P3 11, P3-agent 12 (testing agent, iteration_341), iter325..333 54, sign-in iter257 7, wallet access iter257 9, bcrypt iter276 19. Roles sweep 20 actors. Cert: owners 744 check lines 0 bad, 841 links 0 failed; 7 other roles 494 lines 0 bad, 403 links 0 failed.
- Browser flows self-tested (test_reports/iteration_342.json): Android app approve / link / unlink, Security form, white screen on next click and after 57 s untouched, codes typed on the sign-in screen, CA link blank, 390 px.
- Found + fixed in the final check: pipeline Global history 500 on a field the website already hid (r_history.sides); stale iter331 expectation (Total Party Dues `grand_total.status` gone since 2026-11-30 morning: now advance - dues).
- Learnt: a lock across midnight IST changes as-of-today interest figures (compare a fixed past day); 10 sign-in calls a minute per machine then 5 min lockout (browser tests must count them); WA2606 lock count must end at 0 for in-process token suites.
- State left: WA2606 open, lock count 0, no phones, test CA links off, test codes unchanged (test_credentials.md). No other company has codes.
- NOT done / owner: Live deploy, Save to GitHub, real codes on Live, CEO panel blank (F13) if wanted, Android app (App Agent).


## 2026-12-03 — S9 Subcontract (guide 3.2.0)
- `owner_app/r_subcontract.py`: `subcontract.report` (rights LR view + `also` finance.bill.create), `subcontract.contractor` (child, block `file` when Ledger view + LR export), `subcontract.cards` (LR view; site required -> "Select site").
- New door `GET /files/subcontract-statement/{party_id}?sites&date_from&date_to` = website statement PDF via `Reader.file` (route policy kind self).
- `registry.allowed`: optional `also` list (one of them must also be held). Catalog group `subcontract` after `pc`. 58 reports, owner /check = 33 lines of reports.
- Docs: 01-PIPELINE (address + block `file`), 05-APP-RULES (file button), CHANGELOG 3.2.0, README version; 02/03 regenerated by `python tools/owner_app_guide.py` (04-MILAAN not re-run live).
- Known stale: `test_owner_app_p2_agent.py::test_no_500_in_backend_log` trips on an old 2026-11-30 global-history line in the log tail (already fixed then).
