# Phase 26 journeys — Sign in like the website

Setup: Expo web preview, preview test website. Sign-ups at most: 1 new company, 1 join request per run. Never Live.

- id: JRN-260
  steps: Fresh app (nothing remembered); hold Darshan 2 s.
  expected: Frosted Welcome sheet with liquid tabs Sign in · New company · Join company and a small "I have a link code" row.
- id: JRN-261
  steps: Sign in with the ST7301 Owner code + phone + preview PIN from /app/memory/test_credentials.md.
  expected: Home opens as Step1 Owner (same data as before); the website's login gave the token; the key store now holds only company code + phone (+ theme).
- id: JRN-262
  steps: Background > 2 min, come back, hold 2 s, type the preview PIN.
  expected: Hidden 4-digit keypad (no sheet); the 4th digit opens Home.
- id: JRN-263
  steps: On the quick keypad type a wrong PIN once (intercept the login with 401 — no real wrong PIN).
  expected: Nothing visible; Darshan stays.
- id: JRN-264
  steps: Sign out from Settings (confirm); hold 2 s.
  expected: Darshan, memory wiped; the Welcome sheet appears again.
- id: JRN-265
  steps: On the Sign in tab intercept the login with 401 {"detail":"Invalid credentials"} and with 429.
  expected: The website's line is shown on the sheet each time; nothing remembered.
- id: JRN-266
  steps: New company: "TEST APP Co <hhmm>", owner "TEST APP Owner", a fresh phone, 4 digits, PIN twice.
  expected: Success card "Your company code: XX1234" with copy; Home opens for the new company (empty figures as the website gives); the same code + phone + PIN signs in on the website.
- id: JRN-267
  steps: Join company: code ST7301, name "TEST APP Join <hhmm>", a fresh phone, PIN twice.
  expected: "Request sent — the Owner approves it on the website"; the website shows the pending user; signing in with it shows the website's pending line.
- id: JRN-268
  steps: As the Site Supervisor and the Checker sign in on the sheet.
  expected: Each sees only what their website rights allow (same as Phases 1–10).
- id: JRN-269
  steps: "I have a link code" → mint a code → type it → PIN.
  expected: The old link-code way still works; Settings shows Unlink for this phone.
- id: JRN-270
  steps: Intercept a signed-in call with 451, then with 401.
  expected: Darshan both times; after 401 the quick PIN works again (code + phone still remembered).
- id: JRN-271
  steps: Inspect the release bundle and storage; view the Welcome sheet Light / Dark.
  expected: Release auth + pipeline base https://sitepe.app; no PIN / token stored; the sheet is beautiful and readable. (human for look)
