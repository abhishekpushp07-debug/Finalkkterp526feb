# Phase 24 journeys — app ↔ website
- id: JRN-240
  steps: Sign up "TEST WEB Co <hhmm>" on the website UI; sign in with it on the app.
  expected: App Home of that company; name/code same as website.
- id: JRN-241
  steps: Log in on the website UI with TE3200 (made on the app).
  expected: Website Home opens for TE3200.
- id: JRN-242
  steps: Join TEST WEB Co from the app; approve on the website; sign in on the app.
  expected: Pending on website, then approved; app opens with the given rights.
- id: JRN-243
  steps: Decide a TEST E2E entry on the app; view it on the website; then decide another on the website and view on the app.
  expected: Same status both sides.
- id: JRN-244
  steps: Add/edit/band a TEST master on the app and on the website.
  expected: Both lists match after refresh.
- id: JRN-245
  steps: Sign out on the app; then Logout on the website for another session.
  expected: Other side's session ends (401 → sign-in / Darshan within a minute).
- id: JRN-246
  steps: Account close request on the app for a TEST user; approve on the website.
  expected: Website shows the request; after approve the app shows the closed line.
