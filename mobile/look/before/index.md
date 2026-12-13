# Phase 9 — BEFORE (look before any Phase 9 change)

Two sets:

- **Real preview data (ST7301)**: copied from earlier phases (names kept). `store/*` = 1080×1920 store set (Phase 8); `phaseN-*` = test-report shots of that phase.
- **Routed guide samples** (`*-sample.png`, 390×844 @2x, Light + Dark): taken now with Playwright answering the app's calls from the guide's own sample answers (test-side only, nothing shipped), because the preview test website was asleep (all `/api` 404). The AFTER set is taken with the same script (`/tmp/look.py`), so the two compare like for like.

| # | Screen | Real data (Light / Dark) | Routed sample (Light / Dark) |
|---|---|---|---|
| 1 | Home top | `02-home-light.jpg` / `02-home-dark.jpg`, `phase1-light-03-home-top.png` / `phase1-dark-03-home-top.png` | `01-home-top-{light,dark}-sample.png` |
| 2 | Home scrolled | `phase1-light-04-home-grid-books.png` / `phase1-dark-04-home-grid-books.png` | `02-home-scrolled-{light,dark}-sample.png` |
| 3 | Story viewer | `03-story-p2-light.jpg` / `03-story-p2-dark.jpg`, `phase56-light-story-viewer.png` / `phase56-dark-story-viewer.png` | `03-story-viewer-{light,dark}-sample.png` |
| 4 | Company Report | `04-report-current-status-light.jpg` / `-dark.jpg`, `phase23-light-company-report.png` / `phase23-dark-company-report.png` | `04-company-report-{light,dark}-sample.png` (sample body = Total Party Dues answer) |
| 5 | Bills Register | `05-bill-light.jpg` / `05-bill-dark.jpg`, `phase23-light-bills-register.png` / `phase23-dark-bills-register.png` | `05-bills-register-{light,dark}-sample.png` |
| 6 | Filters panel | `08-filter-bills-register-light.jpg` / `-dark.jpg`, `phase4-light-filter-panel.png` / `phase4-dark-filter-panel.png` | `06-filters-panel-{light,dark}-sample.png` |
| 7 | Checking tab | `07-checking-light.jpg` / `07-checking-dark.jpg`, `phase23-light-checking-tab.png` / `phase23-dark-checking-tab.png` | `07-checking-tab-{light,dark}-sample.png` |
| 8 | Entry sheet | `phase23-light-entry-sheet-ring.png` / `phase23-dark-entry-sheet-ring.png` | `08-entry-sheet-{light,dark}-sample.png` |
| 9 | "+" sheet | `phase1-light-06-plus-sheet.png` / `phase1-dark-06-plus-sheet.png` | `09-plus-sheet-{light,dark}-sample.png` |
| 10 | Masters | `10-masters-light.jpg` / `10-masters-dark.jpg`, `phase7-light-masters-home.png` / `phase7-dark-masters-home.png` | `10-masters-{light,dark}-sample.png` |
| 11 | Settings | `phase1-light-07-settings.png` / `phase1-dark-07-settings.png` | `11-settings-{light,dark}-sample.png` |
| 12 | Darshan keypad | `phase1-light-02-keypad-open.png` / `phase1-dark-02-keypad-open.png` | `12-darshan-keypad-{light,dark}-sample.png` |

Other earlier shots kept here for reference: books (`09-book-outline-*`, `phase56-*book*`), filters pieces (`phase4-*`), masters pieces (`phase7-*`), Payment tab (`06-payment-*`), Darshan (`01-darshan-*`).
