# Phase 69 — Report page structure (25 pockets)

Goal: every report opens in the same calm order — header (name, period, pin, files), one-line active-filter chips, the website's top summary (headline/tiles) first, then sections with clear headings, then tables — so the owner always knows where to look. Builds on 65–68. Context `../overview.md`.

Version: phase-69. Order of blocks stays the website's; the app only adds spacing, chips and section navigation.

## Functional requirements
- REQ-1040 [always] The system shall show the report's active filters as removable chips in one horizontal line under the header (tap chip = open that filter; × = clear it as the filter rules allow).
- REQ-1041 [always] The system shall keep website block order; only spacing and grouping change.
- REQ-1042 [state] While a report has 3 or more website `heading` sections, the system shall show a small section jump row ("Hisse") that scrolls to a section. (interpreted)
- REQ-1043 [always] The system shall show the period line once (header), not repeated above the first block.
- REQ-1044 [event] When the report is loading, the system shall show a skeleton in the report's real shape (tiles / rows) instead of a spinner.
- REQ-1045 [unwanted] If the report answer fails, then the system shall show the website message with "Dobara kholiye" and keep the filters.
- REQ-1046 [always] The system shall show "Abhi ka" time of the answer (website `as_of` / generated time) quietly at the end of the report. (interpreted)
- REQ-1047 [always] The system shall keep pin, files and ⓘ in the header and filter row without overlapping on 360 px wide screens.
- REQ-1048 [event] When the person scrolls down, the system shall shrink the header to a compact bar with the report name; scrolling up restores it.

## Quality requirements
```
Q-1040 Tag: Look.Consistency
       Scale: reports whose top order deviates from header → chips → summary → sections → tables (website order kept)
       Meter: DOM order script, 147 screens
       Must: 0   Plan: 0
Q-1041 Tag: Look.NarrowFit
       Scale: overlapping header/filter elements at 360×740
       Meter: bounding-box overlap script, 147 screens
       Must: 0   Plan: 0
Q-1042 Tag: Money.Fidelity
       Scale: values differing from website
       Meter: verify harness
       Must: 0   Plan: 0
Q-1043 Tag: Speed.FirstPaint
       Scale: ms from tap to skeleton visible
       Meter: browser trace 20 opens
       Must: 200   Plan: 100
```
