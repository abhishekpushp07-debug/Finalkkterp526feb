# Phase 32 — Accessibility

Master plan · pockets 301–325 · Mode S (snapshot/offline; live parts only when preview awake). Rules: no figure/rule/flow change; each fix its own pocket; offline suite + unit tests stay green; release growth recorded.

## Pockets
1. Screen-reader labels audit: every pressable has an accessibilityLabel/role (tabs, lens, +, chips, toggles, keypad keys stay unlabeled on Darshan for secrecy — documented)
2. Bottom bar + segmented: selected state announced
3. Reports: table headers/rows readable by TalkBack order; totals announced with label
4. Checking cards + decision ring labels
5. Filters sheet: field labels, switch states
6. Masters forms: field labels, error announcements (rose rim + text)
7. Welcome sheet: forms labelled, errors announced
8. Font scale 130 % / 200 %: Home, report, register, Checking, Settings, Welcome — no clipped or overlapping text
9. Touch targets ≥ 44×44 dp everywhere (list exceptions)
10. Focus order on web/keyboard
11. Colour-blind check (protan/deutan/tritan simulation) for type colours, badge, rose errors — never colour alone
12. Reduce-motion audit across all Flux pieces (recap)
13. Contrast re-sweep all screens Light/Dark on snapshot data
14. Dark mode + font 200 % combo
15. Story viewer: pause/next accessible
16. Books: prepare/progress announced
17. Toasts/status lines: live-region announcements
18. Keyboard-safe forms at 360×640 with 200 % font
19. Landscape sanity (no crash; portrait-lock decision documented)
20. RTL not required — documented
21. A11Y.md: findings, fixes, exceptions
22. Fix pockets for findings (each own pocket)
23. Fix pockets
24. Fix pockets
25. Wrap-up

## Functional requirements
- REQ-740 [always] The system shall give every interactive element an accessible name and role, except the secret Darshan door.
- REQ-741 [always] The system shall keep the offline suite and unit tests passing after every pocket.

## Quality requirements
```
Q-740  Tag: Phase32.Findings
       Scale: open findings at phase end
       Meter: phase report doc
       Must: 0 critical
       Plan: 0
```
