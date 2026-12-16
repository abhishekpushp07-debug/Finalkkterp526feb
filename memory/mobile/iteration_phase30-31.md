# Phases 30 + 31
- Preview asleep (404) at start → no live work; R-4/R-9 pendings of Phases 13–20 still open.
- Phase 30: offline 55 → 59 PASS, 0 FAIL, 22 `live only` (was 17 fail + 9 needs-website); 3 identical runs → flake 0. Details: scripts/offline-checks/OFFLINE-SUITE.md.
- Phase 31: `npx jest --coverage`; 77 tests; no F-31 fix (no test proved a bug); 8 React-compiler advisories unchanged (O-2); yarn audit 133 (8 high: ws ×7, zod ×1, tooling only). Release bundle growth 0 (devDependencies only, no app/src change).
