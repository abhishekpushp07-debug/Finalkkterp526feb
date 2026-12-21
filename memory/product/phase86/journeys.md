# Phase 86 journeys

- id: JRN-1380
  steps: Open Checking tab (ST7301 Owner snapshot).
  expected: Lens segments with website counts; entry cards with type · number, hero amount, party/site · date, status chip.
- id: JRN-1381
  steps: Tap an entry.
  expected: Detail with every website field, history, line items aligned; decision bar fixed at bottom.
- id: JRN-1382
  steps: Approve with a fixture answer ok; then a fixture refusal.
  expected: Ok → short liquid done + next entry; refusal → website words, entry kept; request body/key same as before.
- id: JRN-1383
  steps: Type with nothing pending.
  expected: Kind empty state; "Sab check ho gaya" once when pending reaches 0.
- id: JRN-1384
  steps: Scroll 500-entry fixture; critique 8 screens; harness, units, offline suite.
  expected: ≥50 fps; median ≥7; 0 differences; all pass.
