# Phase 65 — Card anatomy everywhere + tap to see every figure (25 pockets)

Goal: every report card / table row follows one calm anatomy (label · one hero figure · at most one secondary line · optional chip), keeping the liquid-glass look (F-5/F-28, Flux), and NO figure is lost: tapping any card or row opens a glass "facts" sheet with every field the website sent, in website order and words. Based on `phase64` audit (`/app/mobile/CARDS-AUDIT.md`, mocks in `reports-check/audit64/mocks/`). Context `../overview.md`.

Version: phase-65. Website owns numbers, names, order. The app only chooses layout.

## Functional requirements
- REQ-960 [always] The system shall draw every card and table row with one label, one hero figure, at most one secondary line, and an optional chip.
- REQ-961 [always] The system shall pick the hero figure from website hints (block/column `role`, `primary`, guide `10-LOOK.md` rules) and, where none exist, the first money column in website order. (interpreted)
- REQ-962 [always] The system shall pick the secondary line from the website's next hinted field, else the next column in website order. (interpreted)
- REQ-963 [event] When a card or row without a website `open` is tapped, the system shall open a facts sheet listing every field of that card/row with the website's label and formatted value.
- REQ-964 [always] The system shall show the same total count of figures per row in the facts sheet as the website answer contains (nothing dropped).
- REQ-965 [event] When a card or row with a website `open` is tapped, the system shall keep the existing drill-down behaviour.
- REQ-966 [always] The system shall show a chevron only on cards/rows that have a website `open`.
- REQ-967 [always] The system shall never cut a hero figure; long figures shrink to fit or wrap below the label.
- REQ-968 [always] The system shall keep the liquid-glass card material, per-tab palette, light and dark themes.
- REQ-969 [always] The system shall limit each report screen to at most 5 accent colours (tones from website meaning: positive, negative, warning, neutral, brand). (interpreted)
- REQ-970 [unwanted] If a card has no figure at all, then the system shall draw label + text only without an empty hero slot.
- REQ-971 [event] When the facts sheet is open, the system shall close on swipe down, Back, or tap outside.
- REQ-972 [always] The system shall record every place it had to guess the hero (no website hint) in WEBSITE-FINAL.md under "needs hero hint".

## Quality requirements
```
Q-960  Tag: Trust.NoFigureLost
       Scale: website fields not reachable on screen (card + facts sheet) per report
       Meter: harness compare of answer fields vs rendered card+sheet, all 105 reports + 42 views
       Must: 0   Plan: 0
Q-961  Tag: Money.Fidelity
       Scale: rendered values differing from website answer
       Meter: verify harness (scripts/verify), all reports
       Must: 0   Plan: 0
Q-962  Tag: Look.Clutter
       Scale: CARDS-AUDIT clutter score, median over all reports
       Meter: audit64 script, same rule
       Must: 40% lower than phase-64 median   Plan: 60% lower
Q-963  Tag: Look.WorstReport
       Scale: clutter score of the worst report
       Meter: audit64 script
       Must: ≤ 20   Plan: ≤ 12
Q-964  Tag: Speed.Scroll
       Scale: fps scrolling a 500-row report (web export, CPU 4×)
       Meter: scripts/look/fps59.mjs
       Must: 50   Plan: 60
Q-965  Tag: Look.Owner
       Scale: owner says "saaf aur sundar"
       Meter: human
       Must: yes   Plan: yes
```
