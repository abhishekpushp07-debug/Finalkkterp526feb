# Phase 87 — Home dashboard, first impression (25 pockets)

Goal: Home is the first screen after Darshan. Make it the calmest, most beautiful screen: greeting, website's own Home figures with one clear hero, pinned bubbles, Checking pending card, story/group orb grid, "Naye reports" with Important pill — with the ref-4 layout rhythm (`../look-ref/inspo3/inspo_4.jpg`) and phase 84 light glass. Order and figures stay the website's. Context `../overview.md`, phases 79–86. Version: phase-87.

## Functional requirements
- REQ-1400 [always] The system shall lay out Home as: greeting → website hero card (website hero hint, else first money tile) → pinned bubbles row → Checking pending card (website count) → story/group orb grid (2 columns) → Naye reports.
- REQ-1401 [always] The system shall keep every Home figure exactly as the website sends it and in the website's order within each section.
- REQ-1402 [always] The system shall show the hero card with "Abhi ka · time" from as_of when sent.
- REQ-1403 [event] When the Checking pending card is tapped, the system shall open the Checking tab on All Pending.
- REQ-1404 [always] The system shall keep vertical rhythm on one spacing scale with section titles quiet and consistent.
- REQ-1405 [state] While Home loads, the system shall show a skeleton in Home's real shape (no spinner).
- REQ-1406 [always] The system shall keep Home first paint (after PIN) no slower than phase 86 and Home scroll ≥ 55 fps at 4× CPU.

## Quality requirements
```
Q-1400 Tag: Look.Home
       Scale: vision critique median, Home light + dark + ref-4 side by side (3 runs)
       Meter: review script
       Must: ≥ 7.5   Plan: ≥ 8.5
Q-1401 Tag: Speed.HomeReady
       Scale: ms PIN → Home content, 4× CPU, 5 runs
       Meter: browser trace
       Must: ≤ phase-86   Plan: −10%
Q-1402 Tag: Money.Fidelity
       Scale: Home values differing from website
       Meter: harness
       Must: 0   Plan: 0
```
