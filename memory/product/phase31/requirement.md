# Phase 31 — Code health: unit tests and lint review

Master plan row 12 · pockets 276–300 · Mode S. Adds tests (test-only files) and fixes only proven bugs the tests expose, each its own pocket.

## Pockets
1. Test runner setup (jest-expo or vitest, dev-only; no release size change).
2–6. `src/door.ts`: base routing (dev vs release), every status rule (401, 403, 409, 423, 429, 451, 503, offline), refusal detail pass-through, idempotency key reuse only on no-answer resend.
7–10. `src/format.ts` + kinds: money, number, date, datetime, percent, null/empty, negative, lakh/crore grouping — against the harness fmt.py cases.
11–13. Filters: catalog → panel mapping, defaults, Reset, badge count, half-filled compare.
14–15. Checking `useDecision`: ok / errors / missing fields / 409.
16–17. Masters `held.ts`: empty 409 refresh, empty 400 line, new key after any answer.
18–19. Auth (Phase 26): remembered {code, phone} only; quick PIN silent refusal; 429 detail-first.
20. brand.ts: release server, darshan flag.
21–22. Lint advisory review: the 8 React-compiler findings — keep, or fix only with a test proving no behaviour change.
23. Coverage report for src/door.ts, format, filters, auth (target ≥ 80 % lines).
24. `npm audit` (prod deps) — list; upgrade only patch versions with zero API change.
25. Wrap-up: PROGRESS, test count, coverage, findings.

## Functional requirements
- REQ-720 [always] The system shall keep runtime behaviour unchanged unless a test proves a bug.
- REQ-721 [always] The system shall keep test code out of the release bundle.

## Quality requirements
```
Q-720  Tag: Test.Coverage
       Scale: line coverage of door.ts, format.ts, filters, auth
       Meter: test runner coverage
       Must: 70 %
       Plan: 85 %
Q-721  Tag: Size.Release
       Scale: release bundle growth
       Meter: release_check.sh
       Must: 0 KB
       Plan: 0 KB
```
