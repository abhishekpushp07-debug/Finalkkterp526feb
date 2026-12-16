# Phase 30 journeys
- id: JRN-700
  steps: Run the offline suite 3 times with the website unreachable.
  expected: Every check passes or is marked `live only` with a reason; results identical across runs.
- id: JRN-701
  steps: Diff each changed check against its original.
  expected: App-behaviour assertions unchanged; only data selection, fixtures and timing waits changed.
