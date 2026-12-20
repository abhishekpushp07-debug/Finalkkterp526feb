# Phase 68 — Headline, facts, notes, headings + website-% bars (25 pockets)

Goal: the remaining block types look calm and premium. Recorded answers carry only `table`, `tiles`, `facts`, `headline`, `note`, `heading` blocks — no chart blocks — so the app draws no charts of its own (no invented logic). Long explanatory notes (≈5,000 in recordings, e.g. Staff Salary & Advance formula paragraph) are the biggest remaining clutter. Percent figures the website itself sends may show as a thin bar. Context `../overview.md`, phases 65–67.

Version: phase-68.

## Functional requirements
- REQ-1020 [always] The system shall show a `note` longer than 2 lines as 2 lines + "aur padho", expanding in place.
- REQ-1021 [always] The system shall show report-level explanation notes behind an "ⓘ Yeh report kya batata hai" row at the top, collapsed by default. (interpreted)
- REQ-1022 [always] The system shall draw a `headline` block as one hero figure with its label and, if sent, one sub line — website tone only.
- REQ-1023 [always] The system shall draw a `facts` block as a 2-column label/value list with aligned values; more than 6 facts show 6 + "sab dekho". (interpreted)
- REQ-1024 [always] The system shall draw a `heading` block as a quiet section title with spacing that separates sections.
- REQ-1025 [state] While a field's website kind is percent (or its label ends in %), the system shall add a thin bar filled to that website value, capped 0–100 visually, with the number unchanged beside it. (interpreted)
- REQ-1026 [always] The system shall not draw any chart, ratio or bar from figures the website did not send as a percent.
- REQ-1027 [always] The system shall add "chart block" to WEBSITE-FINAL.md as an optional ask (website decides charts).
- REQ-1028 [unwanted] If a percent is negative or above 100, then the system shall show the number as sent and a bar only up to the visual cap with a marker. (interpreted)

## Quality requirements
```
Q-1020 Tag: Look.TopFold
       Scale: px of explanatory text above the first figure on a report
       Meter: DOM measure, all 147 screens
       Must: ≤ 60 px   Plan: ≤ 40 px
Q-1021 Tag: Look.Clutter
       Scale: CARDS-AUDIT median clutter score
       Meter: audit script, same rule
       Must: ≤ phase-65 median (8.0)   Plan: ≤ 6.5
Q-1022 Tag: Money.Fidelity
       Scale: values differing from website
       Meter: verify harness
       Must: 0   Plan: 0
Q-1023 Tag: Trust.NoFigureLost
       Scale: note/fact text not reachable after collapse
       Meter: harness expands all and compares text
       Must: 0   Plan: 0
```
