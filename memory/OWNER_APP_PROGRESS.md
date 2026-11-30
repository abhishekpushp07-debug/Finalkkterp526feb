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
