# Phase 22 — Roles and rights

Master plan · Mode L (snapshot where possible). Rules: no writes except intercepted; no figure/rule change; app never calculates; each fix its own pocket; offline suite + unit tests green; phones [] at end.

## Pockets
1. Owner vs Checker vs Site Supervisor: catalog, home, naye, stories, grid per role (live)
2. Forced GET of every non-catalog report per role → 403 line shown same
3. Checking: Checker can decide; Owner own-entries rule; Supervisor none
4. Decision ring rights per module (intercepted writes)
5. Masters: view/add/edit/band rights per role per master (17) — UI offers only allowed actions
6. Plus sheet offers only allowed masters
7. Universal Report options per role
8. Files per role
9. Filters options per role (sites limited)
10. Supervisor 'only his sites' (W-17 if still missing)
11. Rights change on website mid-session (simulate via intercept 403 on next call) → app follows
12. Custom role (if test company has one) — record
13. Join user pending/rejected lines
14. TE3200 single owner
15. WA2606 roles (if any)
16. RIGHTS.md matrix role × surface
17. Fix pockets
18. Fix pockets
19. Fix pockets
20. Fix pockets
21. Re-run
22. Website findings
23. Docs
24. Unit tests for rights gating
25. Wrap-up; phones []

## Functional requirements
- REQ-820 [always] The system shall offer each person only what the website's rights allow.
- REQ-821 [always] The system shall keep earlier tested behaviour unchanged except fixes of bugs found here.

## Quality requirements
```
Q-820  Tag: Phase22.Leaks
       Scale: cases where a check finds a wrong company/role/figure on screen
       Meter: phase report doc + harness
       Must: 0
       Plan: 0
```
