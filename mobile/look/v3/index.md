# Phase 28 — Flux · before / after

390×844, Light + Dark. `before` = `../v2/after/` (Phase 27). Answers: the preview test website was down (404) during PART 2, so the guide's sample answers (`/app/docs/owner-app/samples`, read only) were routed test-side; nothing shipped, every write blocked in the test.
Sample limits: the guide 3.1 catalog has 3 groups (sparse Home), no masters sample (Masters shows "Not found" + the glossy Try again pill), the Company Report sample raises a dev-only React warning that also appears on the pre-Phase-28 code (not from this phase).

| # | Screen | Before (v2/after) | Light | Dark |
|---|---|---|---|---|
| 01 | Home top | ../v2/after/01-…-sample.png | 01-home-top-light-sample.png | 01-home-top-dark-sample.png |
| 02 | Home scrolled | ../v2/after/02-…-sample.png | 02-home-scrolled-light-sample.png | 02-home-scrolled-dark-sample.png |
| 03 | Story viewer | ../v2/after/03-…-sample.png | 03-story-viewer-light-sample.png | 03-story-viewer-dark-sample.png |
| 04 | Company Report | ../v2/after/04-…-sample.png | 04-company-report-light-sample.png | 04-company-report-dark-sample.png |
| 05 | Bills register | ../v2/after/05-…-sample.png | 05-bills-register-light-sample.png | 05-bills-register-dark-sample.png |
| 06 | Filters panel | ../v2/after/06-…-sample.png | 06-filters-panel-light-sample.png | 06-filters-panel-dark-sample.png |
| 07 | Checking tab | ../v2/after/07-…-sample.png | 07-checking-tab-light-sample.png | 07-checking-tab-dark-sample.png |
| 08 | Entry sheet | ../v2/after/08-…-sample.png | 08-entry-sheet-light-sample.png | 08-entry-sheet-dark-sample.png |
| 09 | "+" sheet | ../v2/after/09-…-sample.png | 09-plus-sheet-light-sample.png | 09-plus-sheet-dark-sample.png |
| 10 | Masters | ../v2/after/10-…-sample.png | 10-masters-light-sample.png | 10-masters-dark-sample.png |
| 11 | Settings (theme toggle) | ../v2/after/11-…-sample.png | 11-settings-light-sample.png | 11-settings-dark-sample.png |
| 12 | Darshan keypad | ../v2/after/12-…-sample.png | 12-darshan-keypad-light-sample.png | 12-darshan-keypad-dark-sample.png |

## Flux controls

| Control | Light | Dark |
|---|---|---|
| Liquid Switch (flipped / back) | toggle-flipped-light-sample.png, toggle-back-light-sample.png | toggle-flipped-dark-sample.png, toggle-back-dark-sample.png |
| "+" pressed (squish) | plus-pressed-light-sample.png | plus-pressed-dark-sample.png |
| Elastic string, pull mid-way | pull-midway-light-sample.png | pull-midway-dark-sample.png |
| Darshan hold 0 / 200 / 800 / 1800 ms | darshan-hold-{0ms,200ms,800ms,1800ms}-light-sample.png | darshan-hold-{0ms,200ms,800ms,1800ms}-dark-sample.png |
| Welcome sheet 429 line (D-29b) | welcome-429-light-sample.png | — |
| Regression replay p26-fresh-hold-welcome-sheet (360×640) | — | regression-p26-fresh-hold-welcome-360-dark.png |

PART 1 shots (live ST7301 data, before the review tuning) stay as `*.jpeg` in this folder.

## Side by side with the reference (`compare/`)

Reference frame f_05 (`/app/memory/product/look-ref/video2/`) on the left, our shot on the right; `_reference_sheet.jpg` = all 12 frames.

| Control | Dark | Light |
|---|---|---|
| switch | compare/switch-dark.jpg | compare/switch-light.jpg |
| lens-tabs | compare/lens-tabs-dark.jpg | compare/lens-tabs-light.jpg |
| elastic-string | compare/elastic-string-dark.jpg | compare/elastic-string-light.jpg |
| hold | compare/hold-dark.jpg | compare/hold-light.jpg |
