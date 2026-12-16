# Phase 23 — Same number on every screen

Master plan · Mode L (snapshot where possible). Rules: no writes except intercepted; no figure/rule change; app never calculates; each fix its own pocket; offline suite + unit tests green; phones [] at end.

## Pockets
1. Inventory: every figure that appears on 2+ surfaces (Home strip, tiles, stories cards, report headline, level totals, books, Checking counts, badge)
2. Home strip vs Checking header vs badge (known rule: All Pending = unchecked; strip = server total)
3. Tile vs report headline for every Home tile
4. Story card vs report
5. Report total vs sum shown in level rows (display only, no app math — compare website numbers)
6. Book chapter vs report
7. Universal Report estimate vs book outline
8. Dikhao view vs parent report shared figures
9. Naye card vs report
10. Search result vs report name
11. Light vs Dark same values
12. 360 vs 390 widths same values (no truncation hiding digits)
13. Rounding/format same kind everywhere
14. Date labels same
15. Negative/credit display same
16. PARITY.md table
17. Fix pockets
18. Fix pockets
19. Fix pockets
20. Fix pockets
21. Re-run
22. Website findings (numbers differ on website side)
23. Docs
24. Unit tests for format consistency
25. Wrap-up

## Functional requirements
- REQ-830 [always] The system shall show the same website figure the same way on every screen.
- REQ-831 [always] The system shall keep earlier tested behaviour unchanged except fixes of bugs found here.

## Quality requirements
```
Q-830  Tag: Phase23.Leaks
       Scale: cases where a check finds a wrong company/role/figure on screen
       Meter: phase report doc + harness
       Must: 0
       Plan: 0
```
