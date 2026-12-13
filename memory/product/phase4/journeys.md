# Phase 4 journeys — Filters

Setup as Phase 1. Compare with the website (preview test website, same company, same filters). Figures are random; compare equality, not sense.

- id: JRN-69
  steps: Open Company Report; tap the filter pill.
  expected: Frosted panel with exactly the catalog filters (e.g. "Site Filter") in catalog order, defaults shown ("All Sites"); hidden filters absent.
- id: JRN-70
  steps: In Site Filter pick 2 sites with the glowing chips, Apply.
  expected: Request carries sites=<id1>,<id2>; the applied line shows "Site Filter: <2 names>"; numbers equal the website with the same 2 sites.
- id: JRN-71
  steps: Open the Sites picker and type 2 letters; tap "Show more".
  expected: /lists/sites?search=…&limit=50 then after=<next>; picked chips stay picked while searching.
- id: JRN-72
  steps: Open Total Party Dues; set Types (party-types) and Sites; Apply; then Reset.
  expected: Both filters sent in multi format; Reset restores defaults and the report equals the default one.
- id: JRN-73
  steps: Open a Concurrent report (e.g. Concurrent Supplier Report); open its Suppliers filter.
  expected: The picker lists only names from the report's applied.choices (report-own list), same as the website.
- id: JRN-74
  steps: On a register with From / To dates, set From after To with the wheel picker and Apply.
  expected: The pipeline's 400 line shows under the panel; the previous report stays.
- id: JRN-75
  steps: Set a valid From / To on Bills Register; Apply; drill into a row.
  expected: date_from / date_to in YYYY-MM-DD; the drill request uses exactly open.params (no extra app filter).
- id: JRN-76
  steps: Use a choice filter (e.g. a period / view choice) and a flag filter (e.g. Checking "Purani: check nahi hui").
  expected: choice sends its id; flag sends 1 / 0; liquid segmented / toggle animate (no animation with reduce-motion).
- id: JRN-77
  steps: Tap an applied-filter chip in the line.
  expected: The panel opens scrolled to that filter.
- id: JRN-78
  steps: Change filters on 2 reports, go to Darshan (background > 2 min), sign in, reopen both.
  expected: Both open with catalog defaults (memory cleared).
- id: JRN-79
  steps: Checking tab → filter pill → pick a site and a date range, Apply.
  expected: /checking reloads with sites=…, date_from, date_to; cards match the website's Checking with the same filters.
- id: JRN-80
  steps: For 15 reports compare the panel with the guide page "Filter parity" table.
  expected: Same filters, same choices, same defaults; 0 differences.
- id: JRN-81
  steps: View the panel, chips, wheel date picker, toggles in Light and Dark.
  expected: Liquid-glass look like the owner's inspiration (glowing chips, lens-bubble segmented, wheel picker), faint red hint on selection, readable. (human)
