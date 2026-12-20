# Phase 64 journeys

- id: JRN-940
  steps: Owner taps "+".
  expected: Sheet shows masters "Naya jodo" rows as before and one muted row "Entry — coming soon"; tapping it does nothing; no Daily Kharch / Payment / Bill rows.
- id: JRN-941
  steps: Open the address /create/daily-kharch directly.
  expected: "Entry coming soon" shown; no request to /create/* in network log.
- id: JRN-942
  steps: Open CARDS-AUDIT.md.
  expected: One row per live catalogue main report, view and first level; counts match the live catalogue; each row has clutter score, card count, cards with/without open.
- id: JRN-943
  steps: Open WEBSITE-FINAL.md draft.
  expected: Section "needs open target" lists every card without a website open (report id + card label).
- id: JRN-944
  steps: Look at the 3 before/after mocks.
  expected: Each "after" shows one hero figure per card, max one secondary line, same website numbers as the "before".
- id: JRN-945
  steps: Regression: Home, reports, Checking, pins, masters from "+".
  expected: Unchanged; offline suite and units all pass.
