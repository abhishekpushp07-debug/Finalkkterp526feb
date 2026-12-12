# Phase 1 — Darshan, the secure door and the beautiful shell

Version: phase-1 · App targets guide **5.0.1**, pipeline `owner-app/v1`, server = `EXPO_PUBLIC_API_BASE` (Preview test website for testing, `https://sitepe.app` for release). Product: `/app/memory/product/overview.md`. Assets: `/app/memory/product/assets.md`.

## Goal
The app opens as a pure Darshan app. A hidden keypad links the phone (8-digit code) and opens it (4-digit website PIN). Inside, a very beautiful liquid-glass shell: Home (header, Checking strip, stories row, 2×3 main-reports grid, Books tabs), a frosted bottom bar with the rainbow "+" bubble, and Profile → Settings. Every door rule of the guide (`05-APP-RULES.md` §2–§5, §7; `01-PIPELINE.md` §7) holds from day one.

## Must read first (builder)
`/app/docs/owner-app/README.md`, `05-APP-RULES.md` (all), `01-PIPELINE.md` §1, §7, §8, `10-LOOK.md`, `look/*.jpg`, `look/design-4.2.json`, `guide-5/GUIDE-5.0.md`, `13-CHANGES-5.0.1.md`, `samples/version.json`, `samples/catalog*.json`. Pipeline code for exact shapes: `/app/backend/owner_app/home.py`, `registry.py`, `phone.py`, `/app/backend/routers/owner_app*.py` (read only).

## Pockets (one at a time; each touches only its own files)
1. Expo project in `/app/mobile` (Expo Router, TypeScript strict), env `EXPO_PUBLIC_API_BASE=https://kkt-construction-erp--0j3lwram.preview.emergentagent.com` (release: `https://sitepe.app`), Android `allowBackup=false`, no FLAG_SECURE, app name धर्म
2. Bundled fonts Noto Sans + Noto Sans Devanagari; tabular digits; Indian number format helper (`₹1,63,415.00`)
3. Design tokens (Light + Dark): very light teal + very light sky-blue mesh, ink, accents, website `tone` colours softened, radii, spacing, motion
4. Mesh background (very light teal / sky blue, faint blush) — static, cheap
5. Glass primitives: card (pre-made translucent fill + thin bright rim, no live blur), bar / sheet (real blur only Android 12+, tint on 9–11)
6. Liquid bubble selection primitive: glossy lens-bubble that slides + slightly stretches with a spring (150–250 ms), very faint red hint on its rim / glow; reduce-motion = instant
7. Darshan screen: 20 photos full-screen, swipe, no UI at all
8. Darshan assets (`darshan_01` … `darshan_20` WebP) + icon + splash
9. Hidden keypad: 2-second press opens a dialer keypad (liquid-glass keys), nothing typed is visible, auto-send on last digit, forget after Back / 10 s idle
10. Secure store adapter: native = expo-secure-store (Keystore); web preview = sessionStorage (testing only)
11. Door client: one base `/api/owner-app/v1`, Bearer token from memory, one response-rule table (401, 403 Unlinked, 403, 409, 423, 429 + Retry-After, 451, 503, 5xx, offline)
12. Link: 8 digits → `POST /phone/link {code, device_name}`
13. Open: 4 digits → `POST /phone/open {device_key, pin}` → token in memory only
14. Session guard: 401 / 451 → Darshan + wipe; 401 or 403 "Unlinked" → also delete device_key
15. `/alive` every 60 s while signed in
16. Background rules: cover with Darshan on background (recent apps); > 2 min away or cold start = Darshan + PIN; token forgotten
17. Bottom bar: Home · Bill · ( + ) · Payment · Checking — frosted, liquid bubble on the selected tab, badge = Checking total
18. "+" bubble: glassy, lucid, frosty, very fading rainbow rim, plus sign; opens the entry-shortcut sheet (Phase 1 content: masters the person may add, from `GET /masters`, names only)
19. Home header: "धर्म" wordmark, company name, today from `server_day`, profile bubble (top-right, person's initial in a ring)
20. Checking strip: "Checking me baaki" + `GET /checking?limit=1` `total` + top 3 `types` counts; tap → Checking tab
21. Stories row (table below), ring gradient teal → sky with a faint rose
22. Main reports 2×3 grid + full-width "All reports" (table below)
23. Books section: liquid tabs of the Universal books (names from `GET /universal/options` `books`), under each tab its chapter titles; "Other books" chips (table below)
24. Profile → Settings: person, company, Light / Dark switch next to Unlink, Unlink (confirm), "Guide 5.0.1 · owner-app/v1" and the server's version; Masters entry (opens in Phase 7)
25. Phase self-check: every journey below on Expo web + screenshots; version check against the server

## Decided content
Stories (in this order; a story shows only if at least one of its reports is `available` in `/catalog`; tap → module page = glass list of its available reports; full story viewer comes in Phase 5):

| # | Story | Reports (ids / catalog group keys) |
|---|---|---|
| 1 | Wallet | wallet-ledger, cash-day-book, register.roznamcha, register.daily-kharch, group roznamcha-reports |
| 2 | P2 | p2.deal-summary, p2.pending, p2.commission-cost, p2.party-statement, p2.receipts, register.p2-deals |
| 3 | Labour Contractor | subcontract.report, subcontract.cards, register.labour |
| 4 | Salary | register.salary, register.salary-payments, staff-ledger, salary-tds-pending, group salary-reports |
| 5 | Work Programme | work-programme, group wp-reports |
| 6 | PC | pc.register, pc.site-wise, pc.officer-wise, pc.summary |
| 7 | Government | tds-register, tax-summary, register.fd-bg, group fd-bg-reports |
| 8 | Stock | real-stock-status, stock-ledger, register.inventory-transactions, insights.material-rates, insights.low-stock, insights.stock-table, market-rates, register.site-transfers, groups inventory-reports, site-transfer-reports |
| 9 | Expenses | register.other-expenses, category-kharch, company-insights.expenses, site-cost, group expense-reports |
| 10 | Ledgers | ledger, total-party-dues, dues-advance-book, lender-statements, register.loans, company-insights.loans, company-insights.suppliers, company-insights.parties, company-insights.site-suppliers, company-insights.site-parties |
| 11 | Employees | employee-tracking, employee-tracking.team, employee-tracking.weekly, employee-tracking.me, employee-tracking.score |
| 12 | History | owner-alerts, global-history, audit-trail |
| 13 | Quick & Full | groups quick-reports, full-reports, reports-hub |

Never in stories (bottom-bar modules): Bill (register.bills, register.challans, register.kiraya, register.trip, register.fee, outstanding.payables), Payment (register.payments, bank-book, register.govt-receipts, register.other-income, outstanding.receivables), Checking. If `/catalog` names an id differently, map it to the closest story and list the change in `/app/mobile/MAPPING.md`; never drop a report silently.

Main grid (2 columns × 3 rows, then one full-width item; a tile whose report is not `available` is left out and the rest close up in order):

| # | Tile | Opens |
|---|---|---|
| 1 | Company Report | current-status |
| 2 | Current Insights | company-insights |
| 3 | Audit Reports | audit-book (interpreted: owner said "order reports") |
| 4 | Real Stock Status | real-stock-status |
| 5 | All Payments | register.payments |
| 6 | All Loans | loan-interest |
| 7 | All reports (full width, last) | list of `/catalog` `home` groups (owner's 35 lines, order kept) + `more` groups, names only; polished browser in Phase 5 |

Other books chips: dues-advance-book, bank-book, cash-day-book, ledger, loan-interest, audit-book.

Report taps in Phase 1 open the report screen frame (report name + back); its content is Phase 2.

## Functional requirements
Darshan and keypad
- REQ-1 [always] The system shall open on a full-screen Darshan showing `darshan_01` (श्री राम दरबार) with no button, logo, text, theme, glass or company name.
- REQ-2 [event] When the person swipes left or right on Darshan, the system shall show the next or previous of the 20 photos in guide order (no failure mode).
- REQ-3 [state] While the phone has no internet, the system shall still show all 20 Darshan photos.
- REQ-4 [event] When the person keeps a finger on the photo for 2 seconds, the system shall open a dialer-style number keypad.
- REQ-5 [always] The system shall show no box, dot, digit or echo for typed keys.
- REQ-6 [event] When the keypad is closed by Back, the system shall forget the typed digits.
- REQ-7 [event] When 10 seconds pass without a key, the system shall forget the typed digits.
- REQ-8 [state] While no device_key is stored, the system shall send the 8 typed digits to `POST /phone/link` as soon as the 8th digit is typed, with a `device_name` of the phone (≤ 40 chars).
- REQ-9 [event] When `/phone/link` answers 200, the system shall keep `device_key` in the Keystore-backed store.
- REQ-10 [event] When `/phone/link` answers 200, the system shall stay on Darshan with nothing visible changed.
- REQ-11 [unwanted] If `/phone/link` answers 401, then the system shall show nothing.
- REQ-12 [state] While a device_key is stored, the system shall send the 4 typed digits to `POST /phone/open` as soon as the 4th digit is typed.
- REQ-13 [event] When `/phone/open` answers 200, the system shall open Home.
- REQ-14 [always] The system shall keep the token only in memory.
- REQ-15 [unwanted] If `/phone/open` answers 401, then the system shall show nothing: no message, no vibration, Darshan stays.
- REQ-16 [unwanted] If `/phone/open` answers 403 "Unlinked", then the system shall delete device_key so the keypad next takes 8 digits.

Session and door
- REQ-17 [unwanted] If any signed-in call answers 401, then the system shall forget the token and every shown data and show Darshan.
- REQ-18 [unwanted] If any call answers 401 "Unlinked", then the system shall also delete device_key.
- REQ-19 [unwanted] If any call answers 451, then the system shall show only Darshan with token and every shown data wiped.
- REQ-20 [unwanted] If any call answers 451, then the system shall keep device_key.
- REQ-21 [unwanted] If any call answers 429, then the system shall not call that address again before `Retry-After` seconds, showing nothing.
- REQ-22 [state] While the person is signed in, the system shall call `GET /alive` once every 60 seconds.
- REQ-23 [event] When the app goes to the background, the system shall cover the screen with the Darshan photo so "recent apps" shows only Darshan.
- REQ-24 [event] When the app returns after more than 2 minutes in the background, the system shall show Darshan with the token forgotten.
- REQ-25 [event] When the app is opened from closed, the system shall start on Darshan with no token.
- REQ-26 [always] The system shall call only `<EXPO_PUBLIC_API_BASE>/api/owner-app/v1/...`.
- REQ-27 [always] The system shall never write PIN, Link code, device_key or token to logs, crash reports or analytics.
- REQ-28 [always] The system shall keep nothing on the phone except device_key and the theme choice.
- REQ-29 [unwanted] If a Home call fails with 5xx, 503 or no network, then the system shall show the pipeline's `detail` line (or "This report could not be read" / "Internet nahi hai") with a "Try again" button, never a blank screen.
- REQ-30 [unwanted] If a call answers 423, then the system shall retry the same call after 2 seconds up to 3 times before showing "Try again".

Home
- REQ-31 [event] When Home opens, the system shall show "धर्म", the person's name, the company name when the pipeline gives it (`/universal/options.company`) and today's date from `server_day` (e.g. "13 Dec 2026").
- REQ-32 [event] When Home opens, the system shall show "Checking me baaki" with the `total` of `GET /checking?limit=1`.
- REQ-33 [unwanted] If `/checking` answers 403, then the system shall hide the Checking strip.
- REQ-34 [always] The system shall show the stories row in the decided order, Wallet first and P2 second.
- REQ-35 [unwanted] If none of a story's reports is available in `/catalog`, then the system shall hide that story.
- REQ-36 [always] The system shall never show Bill, Payment or Checking as a story.
- REQ-37 [event] When a story is tapped, the system shall open its module page listing only its available reports (interpreted).
- REQ-38 [always] The system shall show the six main-report tiles as a 2×3 grid in the decided order.
- REQ-39 [always] The system shall show "All reports" as the last, full-width item below the grid.
- REQ-40 [unwanted] If a grid tile's report is not available, then the system shall leave the tile out and close the gap in order.
- REQ-41 [event] When "All reports" is tapped, the system shall list the `/catalog` `home` groups in their order followed by the `more` groups.
- REQ-42 [event] When Home opens for an Owner / Super Admin, the system shall show one Books tab per book in `/universal/options` `books`.
- REQ-43 [event] When a Books tab is tapped, the system shall slide the liquid bubble to it and list that book's chapter titles.
- REQ-44 [unwanted] If `/universal/options` answers 403, then the system shall show only the Other books chips.
- REQ-45 [always] The system shall show the Other books chips for the books available to the person.

Bottom bar, "+" and Profile
- REQ-46 [always] The system shall show the bottom bar in this order: Home, Bill, "+", Payment, Checking.
- REQ-47 [always] The system shall draw "+" as a raised round frosted-glass bubble with a very fading rainbow rim and a plus sign.
- REQ-48 [event] When "+" is tapped, the system shall open the entry-shortcut sheet listing the masters the person may add (`GET /masters`, `can.add`).
- REQ-49 [event] When a bottom-bar tab is tapped, the system shall move the liquid bubble (faint red hint) to it within 250 ms.
- REQ-50 [state] While the phone's reduce-motion setting is on, the system shall move bubbles without animation.
- REQ-51 [state] While the Checking total is above 0, the system shall show it as a badge on the Checking tab.
- REQ-52 [event] When the profile bubble is tapped, the system shall open Profile showing the person's name and company.
- REQ-53 [always] The system shall show Settings and Masters on Profile.
- REQ-54 [always] The system shall place the Light / Dark switch next to the Unlink button in Settings.
- REQ-55 [event] When Light / Dark is switched, the system shall restyle every screen at once.
- REQ-56 [event] When the app is reopened, the system shall keep the chosen theme.
- REQ-57 [state] While no theme has been chosen, the system shall follow the phone's theme.
- REQ-58 [event] When Unlink is tapped, the system shall ask "Unlink this phone?" with Yes / No.
- REQ-59 [event] When Unlink is confirmed, the system shall call `POST /phone/unlink`, delete device_key, wipe memory and show Darshan.
- REQ-60 [always] The system shall show "Guide 5.0.1 · owner-app/v1" in Settings with the server's `guide_version` beside it.
- REQ-61 [unwanted] If the server's `guide_version` is not 5.0.1, then the system shall show both versions in Settings (interpreted).
- REQ-62 [always] The system shall render text in Noto Sans / Noto Sans Devanagari with tabular digits.
- REQ-63 [always] The system shall use real blur only on Android 12+ and only in the top bar, bottom bar and bottom sheets.
- REQ-64 [event] When a report is tapped in Phase 1, the system shall open the report screen frame with the report's name and a back button.

## Quality requirements
```
Q-1  Tag: Speed.HomeAfterPin
     Scale: ms from 4th PIN digit to Home skeleton visible / to catalog content visible (Wi-Fi)
     Meter: Expo web + device stopwatch, 5 trials, median
     Must: skeleton 500, content 2500
     Plan: skeleton 250, content 1000
Q-2  Tag: Security.Secrets
     Scale: occurrences of PIN / code / device_key / token in console, logs, storage other than the key store
     Meter: code grep + runtime console capture during the journeys
     Must: 0
     Plan: 0
Q-3  Tag: Security.Wipe
     Scale: report data / token still reachable after 401, 451, Unlink, > 2 min background
     Meter: journeys JRN-14..19, 3 trials each
     Must: 0
     Plan: 0
Q-4  Tag: Look.Darshan
     Scale: photos stretched, letter-boxed, blurred or out of order
     Meter: human, all 20 on a 390×844 and a 360×800 screen
     Must: 0
     Plan: 0
Q-5  Tag: Look.Beauty
     Scale: owner's verdict on Home, bottom bar, "+" bubble, stories, grid, Books tabs, Settings vs his inspiration (very light teal + sky blue, liquid bubbles, faint red hint)
     Meter: human (owner) + screenshots Light and Dark
     Must: "beautiful" on every screen
     Plan: "perfect" on every screen
Q-6  Tag: Motion.Smooth
     Scale: fps while scrolling Home and sliding bubbles on a mid / low phone
     Meter: human on device; Expo perf monitor
     Must: 50
     Plan: 60
Q-7  Tag: Clarity.Readable
     Scale: text / number contrast ratio on glass in both themes
     Meter: contrast check of screenshots
     Must: 4.5:1 body, 3:1 large
     Plan: 7:1 numbers
Q-8  Tag: Device.Range
     Scale: Android versions where the shell works (blur or tint fallback)
     Meter: human / emulator 9, 11, 12, 14
     Must: 9+
     Plan: 9+
```
