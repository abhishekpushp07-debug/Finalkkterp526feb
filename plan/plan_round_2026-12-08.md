# SUPERSEDED: everything below is merged into /app/plan/plan.md (8 Dec 2026, full phases + pockets). Kept only as history.
# Round plan (owner 2026-12-08, fork) — Preview only, ST7301 / WA2606, one pocket at a time
Rules: GOLDEN_RULES.md (part 2: no questions, keep working), AGENTS.md (lean check, parity snapshot before/after).
Owner answers: site filter = many sites; read-only company test rows stay; 1 Jan 2027 night job checked in January.

## Phase 0 — Live sirf padhna (no code)
- L1 send_to_deployer debug, read only: Checking indexes exist; the 5 old 'running' cron rows (interrupted or still running); Monday mail slow line.
- L2 (2 Jan 2027): monthly book row = done + mail sent. Parked.

## Phase 1 — Recent First (owner: very important)
- RF0 inventory (read only): every screen with a list of transactions; mark each list "browser has all rows" or "server pages".
- RF1 one small shared button + hook (one file). Label "Recent First" / "Purane Pehle", top right, remembered per screen on that device.
- RF2..n one screen per pocket, owner's order: Ledgers -> Bills -> Dashboard / KPI drilldown popups -> CA Master Book + Audit Book + Audit Trail
  -> Dues Book -> Cash Day Book / Bank Book -> Payments / Challans -> Detailed Reports -> Roznamcha / Stock ledger -> the rest.
- Browser-side lists: only the order flips. Server-paged lists: the order goes to the server (same as Checking's newest_first) so page 1 = newest.
- Running balance: each row keeps its own balance (bank-app style); opening row goes to the bottom.
- Checks per pocket: default order identical to before (ui_parity snapshot); totals identical; Recent First row 1 = newest date; exports unchanged; lean check.
- Checking already has the toggle: verify only.

## Phase 2 — Inventory report + flexible filters
- I1 Avg Rate / Qty / Value 2 decimals (screen + Excel/PDF).
- I2 Movement from/to: app calendar instead of the browser date box.
- I3 Site filter many sites (valuation + movement API accept a list; 2 sites = sum of each); page root + site filter testids.
- I4 site + date together on Movement (UI = API).
- F1 inventory of every site filter that is single-only or silently resets; then one pocket per screen.

## Phase 3 — Tests and tools (no app behaviour change)
- T1 Site-inactive broad tool: ignore valid audit-history additions, money must still match.
- T2 refresh route inventory files (all_routes.json, routes_actual.json, coverage matrix).
- T3 the 32 skipped legacy tests rewritten for ST7301 only.
- T4 Dashboard R13 parity: explain the 5 differences in 240 calls; fix only a real bug.
- T5 screenshot login PIN timeout fix.

## Phase 4 — Exports and reports
- X1 TDS Register PDF; X2 Site Cost Excel/PDF; X3 Real Stock Status export with as-on date; X4 site filter on P2 + CI.
- X5 Excel/PDF click check on the remaining 11 Detailed Reports.
- X6 bigger drilldown popups (Part C); X7 CA Master Book buttons screen check.

## Phase 5 — Simplicity programme continues
- transactions.py -> masters.py -> ceo.py, one per pocket, parity proof.

## Speed (measure only)
- Brotli and dropdown stay as decided on 8 Dec (risk > gain). Re-measure once after Phase 1; change only if gain is big and safe.

## Owner ke aane par (nothing blocks work)
- (2026-12-13, Rule 1: business logic not touched; only shown here) Server saves a bill / challan's GST amount as sent: a "GST 18%"
  entry can be saved with ₹0 GST by a hand-made request (the website screen and phone always send the right figure; proved by
  tests/money_guards). Should the server refuse a GST amount that does not match its GST %? (only new saves; old entries listed, not changed)
- Govt receipts round ₹2.345 to ₹2.34 (banker's rounding); bills / stock round to ₹2.35. Make receipts half-up too?
- Bill number series follow UTC: a bill made on 1 April before 5:30 am (India) gets the old year's series. Switch to India time?
- Site transfer visibility: reports need both sites to be yours, record history needs one. One rule — "both" or "either"?
- Old disk space: /app is 96% full (agent scratch in /root/sal 1.8 GB, /root/scratch, /root/perf_old, npm cache 0.8 GB). Remove them?
