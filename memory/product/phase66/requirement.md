# Phase 66 — Every card answers a tap; interconnection ready (25 pockets)

Goal: owner said "cards click bhi nahi ho rahe, koi interconnection nahi". After phase 65 every card opens either a drill (website `open`) or the facts sheet. This phase makes taps feel alive and makes every kind of website `open` work the moment the website adds it (report + filters, entry, master row, Checking entry, wallet/bank/party ledger), so 148 "needs open target" lines in WEBSITE-FINAL.md light up without app work. The app never invents a link. Context `../overview.md`, `phase65/`.

Version: phase-66.

## Functional requirements
- REQ-980 [event] When any card or row is pressed, the system shall show press feedback (scale 0.98 + glow) within 100 ms.
- REQ-981 [always] The system shall support every `open` kind in the guide (report with params, entry, master, checking entry, ledger views) from cards, rows, facts-sheet fields and chips.
- REQ-982 [unwanted] If an `open` target is unknown to this app version, then the system shall show "Yeh rasta abhi phone par nahi hai" and stay on the report.
- REQ-983 [event] When a facts-sheet field carries its own website `open`, the system shall show it as a tappable link line with a chevron.
- REQ-984 [always] The system shall group facts-sheet fields that are internal ids (website kind id / uuid lists) under a collapsed "Technical" section at the bottom. (interpreted)
- REQ-985 [event] When the person long-presses a figure in the facts sheet, the system shall copy the website-formatted value and show "Copy ho gaya". (interpreted)
- REQ-986 [event] When a drill opens from a card, the system shall carry the report's current filters as the website's `open` params say (D-31), never adding its own.
- REQ-987 [event] When Back is pressed after a drill, the system shall return to the same card with scroll position kept.
- REQ-988 [always] The system shall show on each report's header a small count "N cards open aage" when at least one card has a website open. (interpreted)
- REQ-989 [always] The system shall keep WEBSITE-FINAL.md "needs open target" current (report id, card/row label, suggested target from the website's own catalogue names only).

## Quality requirements
```
Q-980  Tag: Feel.TapResponse
       Scale: ms from press to visible feedback
       Meter: browser trace, 20 taps
       Must: 150   Plan: 80
Q-981  Tag: Trust.NoInventedLinks
       Scale: drills opened that the website answer did not carry
       Meter: harness: every navigation traced to an `open` in the answer
       Must: 0   Plan: 0
Q-982  Tag: Coverage.OpenKinds
       Scale: guide `open` kinds handled
       Meter: unit tests per kind with recorded/fixture answers
       Must: all   Plan: all
Q-983  Tag: Nav.BackPlace
       Scale: % of drill→Back returning to same card ± 1 row
       Meter: harness, 100 drills
       Must: 98   Plan: 100
```
