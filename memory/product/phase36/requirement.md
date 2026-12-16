# Phase 36 — Error, empty and slow states

Master plan · pockets 401–425 · Mode S (snapshot/offline; live parts only when preview awake). Rules: no figure/rule/flow change; each fix its own pocket; offline suite + unit tests stay green; release growth recorded.

## Pockets
1. Inventory of every status line shown (401,403,404,409,423,429,451,503, offline, timeout)
2. Each line: words from website kept; app fallback only when empty
3. 409 read retry (W-25) UX: Try again keeps scroll
4. 423 on paged tables UX
5. Offline banner + auto-retry when back
6. Slow (>3 s) skeleton then 'still loading' line
7. Timeout 30 s line + retry
8. TE3200 empty company: Home, reports, Checking, masters empty states
9. Supervisor with no reports: friendly empty Home
10. Checker with no pending: calm empty Checking
11. Report with 0 rows
12. Level with no rows
13. Files not ready
14. Book prepare failed
15. Session expired mid-scroll
16. Version mismatch screen
17. Emergency lock screen
18. Sign-in errors recap
19. Masters refuse recap
20. Fixture tests for each (offline suite)
21. STATES.md
22. Fix pockets
23. Fix pockets
24. Regression offline
25. Wrap-up

## Functional requirements
- REQ-820 [always] The system shall show the website's own line for every refusal, and the app line only when the website sent none.
- REQ-821 [always] The system shall keep the offline suite and unit tests passing after every pocket.

## Quality requirements
```
Q-820  Tag: Phase36.Findings
       Scale: open findings at phase end
       Meter: phase report doc
       Must: 0 critical
       Plan: 0
```
