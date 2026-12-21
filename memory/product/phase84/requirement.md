# Phase 84 — Light theme, whole-app polish (25 pockets)

Goal: the owner mostly sees light mode by day, and reviews show light is weaker than dark (lens 6.0, flat cards, low depth). Lift the whole light theme to the same premium liquid-glass level: very light teal/sky silk, subtle rose accents, real depth (layered highlights, soft coloured shadows), crisp text. Presentation only. Context `../overview.md`, F-5/F-28, phases 76–80, refs `../look-ref/`.

Version: phase-84.

## Functional requirements
- REQ-1340 [always] The system shall give light-theme glass cards three visible layers: frosted body (slight teal tint), top-edge white highlight, soft tinted shadow (teal/rose at low opacity) — pre-rendered, no live blur in lists.
- REQ-1341 [always] The system shall keep the light silk background very light teal/sky with gentle rose bloom, distinct per tab palette (Home, Bill, Payment, Checking).
- REQ-1342 [always] The system shall keep text on light glass at AA contrast (4.5:1 body, 3:1 figures ≥ 18 px).
- REQ-1343 [always] The system shall apply the same light treatment to: Home, tab screens, All Reports, report body (hero, tiles, chips, tables), facts sheet, filter panel, "+" sheet, Settings, Darshan keypad, Checking.
- REQ-1344 [always] The system shall run a vision critique of 20 light screenshots against the rubric (hierarchy, material, depth, colour meaning, typography, consistency) and the refs; iterate the weakest.

## Quality requirements
```
Q-1340 Tag: Look.Light
       Scale: vision critique median over 20 light screens (3 runs median each)
       Meter: review script
       Must: ≥ 7   Plan: ≥ 8
Q-1341 Tag: A11y.Contrast
       Scale: elements below AA on light screens
       Meter: contrast script, 147 screens
       Must: 0   Plan: 0
Q-1342 Tag: Speed.Scroll
       Scale: All Reports fps light, 4× CPU
       Meter: fps script
       Must: 50   Plan: 55
Q-1343 Tag: Money.Fidelity
       Scale: values differing from website
       Meter: harness
       Must: 0   Plan: 0
```
