# Phase 76 — Visual hierarchy & finishing (25 pockets)

Goal: owner asked "is everything aesthetic?" — honest review of phase-75 screens (Party Summary, Bank Book, Site Performance) shows: all tiles equal size (Closing balance = "Banks 1"), side-bar colours with no meaning, counts in big money tiles, raw ISO dates ("2026-12-19"), lowercase labels ("missing history count"), negative balances not toned. Fix these app-wide in the shared renderer, presentation only. Context `../overview.md`, phases 65–75.

Version: phase-76. Numbers, order and words stay the website's; the app only changes size, colour, case and date display.

## Functional requirements
- REQ-1180 [always] The system shall draw the page's hero tile (website hint, else first money tile in website order) full width and larger, with the rest of the tiles below it.
- REQ-1181 [always] The system shall draw count / number tiles (website kind count/number, no ₹) as a compact chip row ("Entries 2,270 · Reversals 726 · Banks 1") under the money tiles, keeping website order within each kind. (interpreted)
- REQ-1182 [always] The system shall colour a tile's accent only by meaning: website tone if sent; else negative value → rose, everything else → neutral. No decorative colours.
- REQ-1183 [always] The system shall show negative money in the negative tone with the website's sign.
- REQ-1184 [always] The system shall show zero-value tiles muted (lighter figure), still visible. (interpreted)
- REQ-1185 [always] The system shall display labels with a capital first letter ("Missing history count") without changing the words.
- REQ-1186 [always] The system shall display ISO dates in headers, chips and cells as "19 Dec 2026" and ranges as "1 Apr – 19 Dec 2026"; the website's own text (e.g. applied.period.text) is shown as sent.
- REQ-1187 [always] The system shall use one spacing scale (4/8/12/16/24) and one radius scale across tiles, rows, chips and sheets.
- REQ-1188 [always] The system shall keep tile height to its content (no large empty areas inside tiles).
- REQ-1189 [always] The system shall show the same visual language in light and dark (glass, depth, tone mapping).
- REQ-1190 [always] The system shall run a design critique: 30 screenshots (10 reports × light/dark + 10 tab screens) scored by a vision review against a written rubric (hierarchy, colour meaning, density, alignment, typography, consistency), each ≥ 8/10.

## Quality requirements
```
Q-1180 Tag: Look.Hierarchy
       Scale: report screens where the hero figure is not the largest figure above the fold
       Meter: DOM font-size scan, 147 screens
       Must: 0   Plan: 0
Q-1181 Tag: Look.ColourMeaning
       Scale: accents not traceable to website tone or sign
       Meter: DOM scan
       Must: 0   Plan: 0
Q-1182 Tag: Look.RawDates
       Scale: ISO dates (YYYY-MM-DD) visible on screen
       Meter: DOM text scan, 147 screens
       Must: 0   Plan: 0
Q-1183 Tag: Look.Critique
       Scale: rubric score per screenshot (vision review)
       Meter: 30 screenshots
       Must: ≥ 7/10 each   Plan: ≥ 8.5 median
Q-1184 Tag: Money.Fidelity
       Scale: values differing from website
       Meter: verify harness
       Must: 0   Plan: 0
```
