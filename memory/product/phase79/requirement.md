# Phase 79 — Liquid-glass segments, orbs & cards from the owner's new references (25 pockets)

Goal: owner sent new inspiration for "segments / reports / cards" (`../look-ref/inspo3/inspo_1..4.jpg`):
1. a glass segmented track where the selected segment sits under a raised clear droplet lens that magnifies its label, with a glossy accent pill ("★ Important");
2. a clear glass sphere holding coloured liquid with a wave surface and tiny bubbles, glow beneath;
3. frosted glass cards each holding a liquid-filled orb icon in its own colour (blue, green, violet, gold);
4. a home with greeting, a row of clear glass bubble shortcuts with icons + labels, a 2×2 frosted glass grid, and a glass pill tab bar with a central bubble.
Bring this language into the app's segments, report category cards, pinned shortcuts and website-percent figures — keeping our light teal/sky base (light) and aurora-like depth (dark), lightweight on Android. Context `../overview.md`, F-5/F-28 look rules, phases 65–76.

Version: phase-79. Presentation only; no figure computed.

## Functional requirements
- REQ-1240 [always] The system shall draw every segmented choice (दिखाओ views, period presets, Light/Dark, Checking filters, Table/Card view) as a glass track with a raised droplet lens over the selected segment that slightly magnifies its label (ref 1).
- REQ-1241 [event] When the selection changes, the system shall glide the lens to the new segment with a soft liquid stretch (≤ 300 ms; instant under reduce-motion).
- REQ-1242 [always] The system shall draw the "Important" story chip and other accent chips as a glossy pill in their meaning colour (ref 1, red pill).
- REQ-1243 [always] The system shall give each report group / story card on Home and All Reports a frosted glass card with a liquid-filled orb icon in the group's palette colour (ref 3), icon from the existing icon set.
- REQ-1244 [always] The system shall show Home pinned reports as a row of clear glass bubbles with icon + short name (ref 4), max 8, horizontal scroll.
- REQ-1245 [state] While a tile's figure is a website percent (kind percent / label ending %), the system shall show a small glass orb whose liquid level equals that value, capped 0–100 visually, number unchanged beside it (ref 2). (interpreted)
- REQ-1246 [always] The system shall keep orbs static (no endless animation); a gentle wave settles once on appear (≤ 1.2 s) and stops.
- REQ-1247 [always] The system shall render lens, orb and glass with pre-rendered gradients/highlights (no heavy live blur on Android lists).
- REQ-1248 [always] The system shall translate the dark references to light theme: same shapes, light frosted glass on teal/sky silk, rose accents.
- REQ-1249 [always] The system shall keep the tab bar's existing glass pill + central rainbow "+" bubble, aligning its highlight style with the new lens.

## Quality requirements
```
Q-1240 Tag: Look.RefMatch
       Scale: vision review score vs each reference (shape, material, light, depth)
       Meter: 8 screenshots (4 refs × light/dark) side by side
       Must: ≥ 7/10   Plan: ≥ 8.5
Q-1241 Tag: Speed.Scroll
       Scale: fps scrolling All Reports with orb cards, 4× CPU
       Meter: fps script
       Must: 50   Plan: 58
Q-1242 Tag: Speed.Segment
       Scale: ms from tap to lens settled
       Meter: browser trace 20 taps
       Must: 350   Plan: 280
Q-1243 Tag: A11y.Contrast
       Scale: labels under lens / on orbs below AA
       Meter: contrast script
       Must: 0   Plan: 0
Q-1244 Tag: Money.Fidelity
       Scale: values differing from website
       Meter: verify harness
       Must: 0   Plan: 0
```
