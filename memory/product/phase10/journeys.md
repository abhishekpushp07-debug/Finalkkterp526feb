# Phase 10 journeys — Ready for real phones

Setup as Phase 1. Throttle = Chrome "slow 4G"-like 400 kbps / 400 ms latency.

- id: JRN-143
  steps: Throttled: sign in, open Home, Bill, a report, Checking.
  expected: Skeletons at once; content arrives in a stable order; no blank screen; no mixed data.
- id: JRN-144
  steps: Throttled: tap Bills, then quickly Supplier Challans, then Kiraya.
  expected: Older requests aborted; only Kiraya's answer is drawn.
- id: JRN-145
  steps: Intercept a report call to hang 25 s.
  expected: After ~20 s the offline / Try again line; Try again reloads.
- id: JRN-146
  steps: Double-tap Save on a master form / Check on an entry (intercepted, nothing real saved).
  expected: One request; the button is disabled while sending.
- id: JRN-147
  steps: Intercept a call to answer 401 while a sheet and a form are open.
  expected: Darshan; sheet and form gone; after PIN Home opens fresh.
- id: JRN-148
  steps: Intercept 3 answers in a row with 503.
  expected: Retries after ~2 s, ~4 s, ~8 s, then one calm line + Try again; no retry storm.
- id: JRN-149
  steps: Android Back through: open Home → story → report → level 2 → Filters panel → picker; press Back repeatedly.
  expected: Picker → panel → level 1 → story → Home → app to background (Darshan cover); never a blank screen. (human on device; web: history steps)
- id: JRN-150
  steps: Open the Checking tab.
  expected: Header shows "All Pending <n> · 2nd Opinion <m>" matching their own answers; Home strip unchanged.
- id: JRN-151
  steps: Open the Darshan keypad on 3 different photos.
  expected: Keys sit in the lower 40 % on a soft frosted panel; the deity's face and body stay clear; nothing typed is shown.
- id: JRN-152
  steps: Browse 50 reports for 30 minutes (scripted), check memory.
  expected: Heap growth under 60 MB; Back on old levels re-reads if needed and keeps the scroll spot.
- id: JRN-153
  steps: Scroll a 2,000-row register, Checking pages to 4,000+, masters 1,000 rows.
  expected: Smooth scroll; no jank; no memory climb.
- id: JRN-154
  steps: Re-run saved Phase 1–9 checks.
  expected: 0 failures.
