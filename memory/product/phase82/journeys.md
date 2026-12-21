# Phase 82 journeys

- id: JRN-1300
  steps: Open report → drill → facts sheet; press Back repeatedly.
  expected: Facts sheet closes, then drill, then report, then Home; on Home a second Back within 2 s asks "App band karein?".
- id: JRN-1301
  steps: All Reports search, PIN keypad, filter text box with keyboard open.
  expected: Field and its button stay visible above the keyboard.
- id: JRN-1302
  steps: Turn network off on a report, then on.
  expected: "Internet nahi hai" strip, screen still readable, auto-retry on return; no crash/blank on 20 screens.
- id: JRN-1303
  steps: Slow network (8 s+).
  expected: "Thoda dheere chal raha hai…" with retry.
- id: JRN-1304
  steps: Background > 2 min, return, enter PIN.
  expected: Same screen and scroll place restored.
- id: JRN-1305
  steps: Inspect prebuild manifest + app.json.
  expected: Portrait lock, adaptive icon, splash light/dark, name धर्म, no extra permissions; FLAG_SECURE / recents cover set.
- id: JRN-1306
  steps: Open ANDROID-READY.md and PHONE-TEST.md.
  expected: Every item marked code-verified / browser-verified / needs phone; phone steps updated.
