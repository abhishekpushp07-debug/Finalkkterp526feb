# Phase 80 — Light-theme lens + scroll speed (25 pockets)

Goal: close the two phase-79 targets that were missed: the light-theme lens scored 4/10 against ref 1 (`../look-ref/inspo3/inspo_1.jpg`), and All Reports scrolls at 45–48 fps at 4× CPU (target 50). Presentation and performance only. Context `../overview.md`, `phase79/`.

Version: phase-80.

## Functional requirements
- REQ-1260 [always] The system shall draw the light-theme lens as a clearly raised, clear droplet: a cool frosted track darker than the silk, a white rim highlight, an inner refraction ring, a soft drop shadow, and a 1.1× bolder label beneath. (pre-rendered, no live blur)
- REQ-1261 [always] The system shall keep the dark-theme lens at least as good as phase 79 (6/10 or better).
- REQ-1262 [always] The system shall render All Reports rows with at most one shadow layer per card, no per-row SVG gradients, and memoised row components.
- REQ-1263 [always] The system shall keep every phase 64–79 behaviour and figure unchanged.

## Quality requirements
```
Q-1260 Tag: Look.LightLens
       Scale: vision review score of light lens vs ref 1 (3 runs, median)
       Meter: scripts/p79 pair + review
       Must: ≥ 6.5   Plan: ≥ 7.5
Q-1261 Tag: Speed.AllReports
       Scale: fps scrolling All Reports, light + dark, 4× CPU
       Meter: fps script, 3 runs median
       Must: 50   Plan: 55
Q-1262 Tag: Money.Fidelity
       Scale: values differing from website
       Meter: verify harness
       Must: 0   Plan: 0
Q-1263 Tag: Regression
       Scale: failing units / offline checks
       Meter: units + offline suite
       Must: 0   Plan: 0
```
