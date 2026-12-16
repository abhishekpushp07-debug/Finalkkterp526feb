# Phase 21 — Company separation ST7301 ↔ WA2606 ↔ TE3200

Master plan · Mode L (snapshot where possible). Rules: no writes except intercepted; no figure/rule change; app never calculates; each fix its own pocket; offline suite + unit tests green; phones [] at end.

## Pockets
1. Sign in ST7301 Owner; record ids seen (sites, parties, entries, masters) — harness
2. Sign in WA2606 Owner; same
3. TE3200 Owner; same
4. Cross-read: WA2606 token asks every ST7301 id seen (reports levels with ST7301 params, /checking/{module}/{id}, masters rows) → 403/404, never data
5. Reverse: ST7301 token asks WA2606 ids
6. TE3200 token asks both
7. App: sign out ST7301 → sign in WA2606 on same phone/browser → no ST7301 name, number, list, story, chip, cache anywhere (screens + storage + memory)
8. Quick PIN remembered company switches correctly (code+phone of the new one only)
9. Link-code phone of ST7301 cannot open WA2606 data
10. Home/catalog/naye per company differ as website sends
11. Checking lists never mix companies
12. Books/Universal options per company
13. Files download per company (names, content header)
14. Masters lists per company
15. Story viewer / All Reports search after switch
16. Back stack after switch: Back never shows a previous company screen
17. Rapid switch (sign out/in ×5) — no bleed
18. Web storage audit after each switch
19. SEPARATION.md table: every pair × surface
20. Fix pockets (if any)
21. Fix pockets
22. Fix pockets
23. Re-run
24. Website findings
25. Wrap-up; phones []

## Functional requirements
- REQ-810 [always] The system shall never show one company's data after signing in to another company.
- REQ-811 [always] The system shall keep earlier tested behaviour unchanged except fixes of bugs found here.

## Quality requirements
```
Q-810  Tag: Phase21.Leaks
       Scale: cases where a check finds a wrong company/role/figure on screen
       Meter: phase report doc + harness
       Must: 0
       Plan: 0
```
