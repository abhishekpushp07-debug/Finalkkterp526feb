
## 2026-12-12 guide screenshots
- Headless shots must open the PREVIEW URL (REACT_APP_BACKEND_URL), not localhost:3000: some pages call relative `/api/...` (CompanyInsightsPage) and
  the static server answers index.html with 200 → empty screens.
- Close the red Owner alert strips (aria-label "Alert band karo", sessionStorage per tab) once per context; wait for `.animate-pulse/.animate-spin` to go.
- Click hub cards inside `main` with `visible=true` (sidebar has the same words). Company Insights opens at `/dashboard?insights=1`.
