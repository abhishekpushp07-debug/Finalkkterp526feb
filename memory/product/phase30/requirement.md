# Phase 30 — Offline suite to 81/81 (test-side only)

Master plan row 11 · pockets 251–275 · Mode S. No app code changes; only `/app/mobile/scripts/offline-checks/`, `/app/.emergent/scripts/checks/` and the snapshot fixtures.

## Pockets
1–3. Classify every failing / un-runnable offline check (26): stale data, missing recording, website refusal, timing, calls website directly.
4–8. Re-point the 9 checks that call the website directly to the offline runner (same assertions).
9–13. Stale-data checks: pick rows/ids from the snapshot at run time instead of fixed ids (KR00063, chips, totals).
14–17. Website-refusal fixtures: rejected join (403), 400 on dates, 409 read retry, 423, 429, 451 — recorded or built from guide lines, labelled `fixture`.
18–20. Book preparation job progress fixture (universal books) from guide §; masters rows > 50 fixture from recorded page 1 shape (labelled).
21–22. Timing-safe pull check (wait for string, retry once).
23. Run the whole suite 3× — flake list must be empty.
24. `OFFLINE-SUITE.md`: how to run, what each fixture stands for, what still needs live.
25. Wrap-up: counts before/after.

## Functional requirements
- REQ-700 [always] The offline runner shall answer only from the snapshot or labelled fixtures, never from the website.
- REQ-701 [always] Every check shall keep its original assertions about app behaviour.
- REQ-702 [unwanted] If a check needs an answer that is neither recorded nor fixture-able from the guide, then the runner shall mark it `live only` instead of failing.

## Quality requirements
```
Q-700  Tag: Offline.Pass
       Scale: saved checks passing offline (excluding `live only`)
       Meter: run.mjs, 3 runs
       Must: 100 %
       Plan: 100 %
Q-701  Tag: Offline.Flake
       Scale: checks with differing results across 3 runs
       Meter: run.mjs ×3
       Must: 0
       Plan: 0
```
