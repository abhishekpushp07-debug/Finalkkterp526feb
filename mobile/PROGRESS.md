# धर्म — Phase 1 progress

Server during development: the preview test website `https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/api/owner-app/v1` (`EXPO_PUBLIC_API_BASE`). Live sitepe.app is used only for the Phase 8 release build.
Guide check: `/version` → `guide_version` **5.0.1**, `server_day` 2026-12-13. This matches the 5.0.1 the app is built for.

| # | Pocket | Files | State |
|---|---|---|---|
| 1 | Expo project, env, app.json (name धर्म, allowBackup=false, no FLAG_SECURE, portrait) | app.json, .env | done |
| 2 | Bundled Noto Sans + Noto Sans Devanagari (4 weights each), tabular digits, Indian format | assets/fonts, src/theme.ts (`fontFiles`, `font`), src/format.ts, src/ui/Txt.tsx | done |
| 3 | Design tokens Light + Dark, tone colours, radius, spacing, motion | src/theme.ts | done |
| 4 | Static mesh background | src/ui/Mesh.tsx | done |
| 5 | Glass card (no live blur) + bar / sheet (BlurView `dimezisBlurViewSdk31Plus` = Android 12+ only; tint on 9–11) | src/ui/Glass.tsx | done |
| 6 | Liquid bubble (spring slide + stretch, faint rose rim/glow, reduce-motion = instant) | src/ui/Bubble.tsx, src/ui/Toggle.tsx, src/ui/Press.tsx | done |
| 7 | Darshan: 20 photos full-screen cover, swipe pager (only ±1 photo mounted), no UI | app/index.tsx | done |
| 8 | darshan_01…20 WebP (q80, 848×1264, 64–122 KB), icon, adaptive icon, splash | assets/darshan, assets/images, src/darshan.ts | done |
| 9 | Hidden keypad: 2 s hold, glass keys, no echo, auto-send, forget on Back / 10 s idle | src/Keypad.tsx | done |
| 10 | Key store: native expo-secure-store (Keystore), web sessionStorage | src/keystore.ts, src/keystore.web.ts | done |
| 11 | Door client: one base, Bearer from memory, one rule table (401 / 403 Unlinked / 403 / 409 / 423×3 / 429 Retry-After / 451 / 503 / 5xx / offline) | src/door.ts | done |
| 12 | Link: 8 digits → `/phone/link {code, device_name}` | src/Keypad.tsx | done |
| 13 | Open: 4 digits → `/phone/open` → token in memory | src/Keypad.tsx, src/door.ts | done |
| 14 | Session guard: Stack.Protected; any close unmounts every shell screen, which wipes the data | app/_layout.tsx, src/door.ts | done |
| 15 | `/alive` every 60 s while signed in | app/(shell)/_layout.tsx | done |
| 16 | Background: Darshan cover on leave; more than 2 min away = session closed; cold start = Darshan | app/_layout.tsx | done |
| 17 | Frosted bottom bar, liquid bubble, Checking badge | src/ui/BottomBar.tsx, app/(shell)/(tabs)/_layout.tsx | done |
| 18 | "+" bubble (glass, rainbow rim) + "Naya jodo" sheet (masters with can.add) | src/ui/PlusBubble.tsx, src/PlusSheet.tsx, src/ui/Sheet.tsx | done |
| 19 | Home header: धर्म, company (or person), server_day, profile bubble | app/(shell)/(tabs)/home.tsx, src/ui/Frame.tsx, src/home/ProfileBubble.tsx | done |
| 20 | Checking strip | src/home/CheckingStrip.tsx | done |
| 21 | Stories row | src/home/Stories.tsx, src/ui/StoryRing.tsx, src/content.ts, app/(shell)/story/[key].tsx | done |
| 22 | Main grid 2×3 + All reports | src/home/Grid.tsx, app/(shell)/all-reports.tsx, app/(shell)/report/[id].tsx | done |
| 23 | Books liquid tabs + chapter titles + Other books chips | src/home/Books.tsx | done |
| 24 | Profile → Settings (theme switch next to Unlink, confirm sheet, guide + server version), Masters entry | app/(shell)/profile.tsx, app/(shell)/masters.tsx | done |
| 25 | Phase self-check on Expo web (390×844 + 360×800, Light + Dark) | test report iteration_446 | done: 29/29 journey checks passed; minor fixes applied after (Unlink contrast, badge at 360 px, hitSlop to 44 px, chevron on Light strip, router `anchor`) |

Bill / Payment / Checking tabs show their frames only: title, the liquid tab names and the count (src/Hub.tsx, app/(shell)/(tabs)/*).

## Human checks on a device
- The recent-apps snapshot showing Darshan (REQ-23). Android may take the snapshot before React re-renders.
- Keystore storage, `allowBackup=false`, real blur on Android 12+ vs tint on Android 9–11, fps.

---

# Phase 2: one drawing code for every report

| # | Pocket | Files | State |
|---|---|---|---|
| 0a | Restored the website files the pod boot changed: `git checkout HEAD` on 327 paths. Before: 1,091 modified tracked files; after: 0 outside the exceptions | — | done |
| 0b–j | Polish: Home order (stories first), header shows person · company and the date, light-glass Checking strip, livelier 100 px grid tiles with glossy badges, rose hint 16 % / 14 %, 2-line story labels, chapter chips, 2-column "+" sheet, readable knob, soft rose Unlink | home.tsx, Frame.tsx, CheckingStrip.tsx, Grid.tsx, Books.tsx, PlusSheet.tsx, StoryRing.tsx, Toggle.tsx, profile.tsx, theme.ts | done |
| 1 | `kind` → formatter map (money2, money, count, qty, pct, date, month, text; null = —) | src/format.ts `show()` | done |
| 2 | Tone colours for both themes | src/theme.ts `tones` | done |
| 3 | Report frame: title, tagline, filter chips, period, updating line, error / retry | app/(shell)/report/[id].tsx, src/report/ReportBody.tsx (`Top`) | done |
| 4–9 | heading, headline, tiles (tone edge, info, sum, lock, on), table as cards (+ total, note), facts, bullets, note | src/report/Simple.tsx, Tiles.tsx, Rows.tsx | done |
| 10 | Charts: bars, donut, columns | src/report/Charts.tsx | done |
| 11 | An unknown block type is skipped (`known()` against the `BLOCKS` map) | src/report/ReportBody.tsx | done |
| 12–13 | Drill-down with exactly the given params (`p` = JSON route param), `levels` breadcrumb, Back keeps the scroll position (stack). Entry links (`_open.path`) open a read-only entry view | src/report/drill.ts, Footer.tsx (`Levels`), app/(shell)/entry.tsx | done |
| 14–15 | Entities as liquid tabs; tab tiles (`on`): tap = `open` with replace | ReportBody.tsx (`Entities`), Tiles.tsx | done |
| 16–17 | Paging: offset (+ `q` search), cursor (`before_time` + `before_id` / `after`), per-table (`table` + `offset`); one FlashList, so only visible rows are mounted | src/report/useReport.ts (`nextPage`, `grow`), ReportBody.tsx | done |
| 18 | "Recent First" on dated tables reverses the loaded rows on screen only | Rows.tsx, ReportBody.tsx | done |
| 19 | Required-filter gate + reusable list picker (`/lists` 50 at a time, search, Show more, or given choices); a required date gets a date box | src/Picker.tsx (own file), src/report/ReportScreen.tsx | done |
| 20 | Report check sheet: OK / lines / "Milane ko kuch nahi" | src/report/CheckSheet.tsx | done |
| 21 | Excel / PDF: native cache → share box → file deleted after share and on Darshan; web download; "Ban raha hai..."; `detail` on error | src/report/files.ts, files.web.ts, Footer.tsx | done |
| 22 | Grid, Other books, stories and All reports open the real report (home `query` / `also` sent as given) | all-reports.tsx, report/[id].tsx | done |
| 23–24 | Bill and Payment tabs render their registers with the same renderer; the tab is remembered while the app is open; a sub-tab the person can't open is left out | src/Hub.tsx | done |
| 25 | Live journeys JRN-32..52, the full /catalog walk and the 20-report number check on Expo web against ST7301 | testing agent iteration on the live preview | DONE on the live preview. Results went to root. Fixed: the table search box was sending a `q` filter that 5 registers don't take, which gave a 400. |

## Open items
- **Phase 2, done on 2026-12-13 (04:20 UTC), the short time the owner's preview was awake:** (1) the test phone "agent-python" was unlinked (0 phones). (2) Catalog walk over the API as ST7301 Owner: 240 report ids; **214 opened, 0 server errors**; 25 are drill levels (`level_of`, opened only from their parent); **1 refused**: `quick.people.transactions` answers 400 "Select a party type or up to 200 parties for one register" (its filter is not marked `required` in `/catalog`, so the app shows that line + Try again). Every block type in the answers is in the `BLOCKS` map.
- DONE on the live preview: JRN-32..52, the 20-report number check and the testing agent run. The table search box now appears only on reports whose catalog lists a `q` filter.
- **Unlink when that server is back:** the walk linked a new "agent-python" phone (ST7301 Owner) again; it could not be unlinked before the server slept. Use `/api/owner-app-links` → unlink.
- A local pod test server was tried and then fully undone at the owner's request: backend stopped, local Mongo back to `status_checks` only, its credentials section removed. No result from it counts as evidence.

---

# Phase 3: Checking dashboard

| # | Pocket | Files | State |
|---|---|---|---|
| 1 | Checking tab frame: title, liquid glass "Checking me baaki" total (= `/checking?limit=1`, same as the badge), list line "All Pending · n", updating line, error / Try again | app/(shell)/(tabs)/checking.tsx | done |
| 2 | Liquid segmented switch All Pending / 2nd Opinion → `status=unchecked` / `status=flagged` (the two values `checking.waiting` takes) | src/ui/Bubble.tsx (`Segmented`), checking.tsx | done |
| 3 | Type chips from `types[]` (name + count as given), "All" first, one choice, sliding glowing bubble with the rose hint; one horizontal row in the sticky header | src/ui/Bubble.tsx (`LiquidTabs` + count) | done |
| 4 | Search → `search=` 400 ms after the last key | checking.tsx | done |
| 5 | Entry card: type, number, party, site · date, by · at, amount (money2), status badge, flag reason + who flagged, "Can decide" mark only on `can_decide` | src/checking/EntryCard.tsx, src/checking/look.ts | done |
| 6 | Paging `page` / `limit=25` / `next`, no duplicates (module + id), FlashList, pull-to-refresh | src/checking/useWaiting.ts | done |
| 7 | Empty lines "No unchecked entries pending verification." / "No entries need 2nd opinion right now." | checking.tsx | done |
| 8 | Entry sheet: facts (kind formatter), lines as the renderer's table cards, edits (who, when, old → new), status | src/checking/EntrySheet.tsx, src/checking/EntryBody.tsx (reuses `Facts`, `RowCard`, `show`) | done |
| 9 | Review clock: `POST …/open {session_id}` (one new id per opened sheet); liquid SVG ring on Check from `remaining_seconds`; Check enabled only at 0 | src/checking/Ring.tsx | done |
| 10 | Check → "Check this entry?" No / Yes → `{status:"checked", confirmed:true}` + new `Idempotency-Key` | src/checking/DecisionBar.tsx, src/checking/useDecision.ts, src/checking/decide.ts | done |
| 11–12 | Flag (calm amber) / Reject (soft rose) reason sheet; empty → "Please add a reason", nothing sent | src/checking/DecisionBar.tsx (`ReasonSheet`) | done |
| 13 | Buttons only when `can_decide` and not `read_only` | EntrySheet.tsx | done |
| 14 | `ok` → website `message` as a toast, sheet closes, list + Home strip + badge refresh; `ok:false` → every `errors[]` line; `wait:true` → ring restarts from `remaining_seconds` (or a fresh `open` when not given) | useDecision.ts, src/ui/Toast.tsx, src/shell.tsx (`recount`) | done |
| 15 | No answer (network drop / 20 s timeout) → up to 3 sends with the SAME key, then "Dobara bhejo" with that same key | decide.ts, src/door.ts (`dropped`, headers, timeout) | done |
| 16 | Photos: list after `open`, thumbs in a glass strip, full-screen swipe viewer; bytes only in memory (data address in state); a refused photo → `open` again + list read once | src/checking/Photos.tsx | done |
| 17 | Internet off → buttons disabled + "Internet nahi hai" (NetInfo; browser online state on web) | src/checking/online.ts, online.web.ts | done |
| 18 | 403 on `/checking` → its `detail` line, no switch / chips / list; Home strip and badge hidden | checking.tsx | done |
| 19 | Register row → `/entries/…` view: same facts / lines / edits body, never decision buttons | app/(shell)/entry.tsx | done |
| 20 | Liquid look Light + Dark: type-tinted icon bubbles, rose / amber glass, glowing ring | theme.ts (`amber*`, `roseInk`, `ringTrack`) | done |
| 21 | Live journeys JRN-53..68 as Owner / Checker / Site Supervisor in ST7301 + testing agent | testing agent on the live preview | DONE: all pass. Fixes: the list goes back to the top when the view or type changes, and the Supervisor's empty Bill/Payment tabs now show the access line. |

Before the live run, everything was checked in the browser with the guide's own sample answers routed in Playwright (nothing of it is in the app): the clock disables Check until 0, No sends nothing, empty reason sends nothing, a dropped first send is resent with the same key, ok:false lines show, wait restarts the ring (12 s), the ok message toasts and the sheet closes, paging loads page 2, type + search reach the address, offline disables the buttons, 403 shows only the line, photos open full screen and close back to the sheet. Light and Dark screenshots taken.

Decisions noted: the big total is `/checking?limit=1` (badge and Home strip); the list itself always sends `status` because the guide's All Pending is "sirf unchecked" (3,307 of 4,324 on 2026-12-13; the other entries are flagged).

# Phase 4: Filters like the website

| # | Pocket | Where | Status |
|---|---|---|---|
| 1-20 | Filter pill, frosted panel (catalog order, hidden filters skipped), multi chips (search, Select all / Clear, Show more, picked chips stay picked), one picker, wheel date, liquid segmented choice, flag toggle, text/number, Reset/Cancel/Apply, 400 line inside the panel with the old report kept, party-type/parties focus for the quick.people 400, applied chip opens the panel at that filter, filters kept in memory and cleared at Darshan, Checking dashboard panel | `src/filters/*`, `src/report/ReportScreen.tsx`, `app/(shell)/(tabs)/checking.tsx` | DONE (typecheck and lint clean, look checked in Light and Dark) |
| 21 | Parity script: catalog filters compared with the guide's "Filter parity" tables for 15 reports | `scripts/filter_parity.py` (test-side, not shipped) | DONE: 0 differences against the catalog read on the preview |
| 22 | Live journeys JRN-69..81 as Owner / Checker + testing agent | testing agent iteration_447, retest iteration_448 | DONE: JRN-69..79 pass. JRN-80 has 0 parity differences. JRN-81 (look) checked in Light and Dark; the final look is a human check. Fixes: catalog choices are used when the answer gives none (Bill types and others); a person whose Checking report is refused gets no Sites row; tapping the selected segment of a no-default choice clears it; the badge counts changes from the drill's own params. |
| 23 | Polish from root: no raw ISO period line under the title; Back returns each level to its exact scroll place; one glossy segmented capsule (sheen inside, faint rose rim); entry sheet party · site line on up to 2 lines | `ReportBody.tsx`, `Bubble.tsx`, `EntrySheet.tsx` | DONE (retest: Back is 0 px off) |

# Phase 5: Story viewer + All reports browser

| # | Pocket | Where | Status |
|---|---|---|---|
| 1-11 | Full-screen viewer (transparent modal over the tabs, status bar follows the light / dark look), glossy progress segments, big icon bubble + name + count, large glass cards (`about` + "needs ..." hint, faint rose rim when pressed, gesture-aware press so a swipe never opens a card), swipe and 22 px edge taps for next / previous with a spring slide plus a slight scale and rounding, swipe down from the top that follows the finger with a scale-down, close button and Back, no auto-advance, viewed rings grey until Darshan, mesh tinted per module, cross-fade with reduce-motion | `app/(shell)/story/[key].tsx`, `src/stories/*`, `src/ui/StoryRing.tsx`, `src/ui/Mesh.tsx` | DONE (checked on web with Light, Dark and reduce-motion) |
| 12-16 | All reports: sticky search + group chips (jump under the header), owner's order, local search (`useDeferredValue`, no network), row = name + group chip + needs hint, "Koi report nahi mili", rows open the Phase 2 report and Back returns | `app/(shell)/all-reports.tsx` | DONE |
| 17 | Story ring row: gradient teal → sky with a faint rose; viewed = soft grey ring and muted icon | `src/ui/StoryRing.tsx` | DONE |
| — | Home keeps its scroll spot after viewer → report → Back → close (the spot is kept once scrolling settles, so the web focus jump at the tap is not kept) | `src/ui/Frame.tsx` | DONE |
| 18 | Live self-check JRN-82..91 (Owner + Site Supervisor) | testing agent iterations 449 and 450 + own check | DONE: JRN-82..90 pass; JRN-91 Light and Dark screenshots taken (the beauty verdict is the owner's). Fixes: search keeps focus after a chip jump (no programmatic-scroll dismissal on web, a fresh list per search word, no FlashList layout error); the viewer address follows the module; a cold open lands on the asked module; reduce-motion really cross-fades (`ReduceMotion.Never` on the 200 ms fade); All reports keeps its scroll place after Back (`src/ui/keptPlace.ts`, shared with the report screen) |
| — | Root's note: Checking Sites row shows a soft skeleton until /reports/checking answers | `app/(shell)/(tabs)/checking.tsx`, `FilterPanel.tsx` | DONE |

# Phase 6: Books (Universal Report book maker, other books, files)

| # | Pocket | Where | Status |
|---|---|---|---|
| 1-6 | Book maker: book from `/universal/options`; glowing chapter chips (on / off); order (Order card → move earlier / later, "Usual order" → `order: []`); state rows = the Phase 4 panel on the catalog's `universal-report` filters (sections / order excluded); state = `empty_state` + picks only; a refused value shows the website's line inside the panel; a half-chosen comparison applies but blocks Prepare with its line; the estimate follows every change (500 ms debounce) | `app/(shell)/book/make.tsx`, `src/books/book.ts` | DONE |
| 7-9 | Prepare → `{id}`; 429 → the pipeline's line with Try again (`door.ts` rule for `/universal/books`); progress screen with a liquid fill bar + step text, GET every 1.5 s, one at a time; failed → its error; 404 → the line + Prepare again (same state) | `app/(shell)/book/[id]/index.tsx`, `src/books/job.ts`, `src/books/LiquidProgress.tsx` | DONE |
| 10-12 | Outline as lucid cards (title, tagline, pages, chapter error); a chapter drawn by the Phase 2 renderer (`useReport` with a path, `ReportBody bare`); pages with a ‹ Page n of m › pager (`page?index=N`) | `app/(shell)/book/[id]/[key].tsx`, `src/report/useReport.ts`, `src/report/ReportBody.tsx` | DONE |
| 13 | Book PDF / Excel: POST, POST again every 2 s while running, then GET → share box → delete (Phase 2 `shareFile`) | `src/books/BookFile.tsx` | DONE |
| 14-15 | Home Books: Open book, Saved views (prepare with the saved state), Monthly books (open by id), "Made just now" (memory, 3, cleared at Darshan) | `src/home/Books.tsx` | DONE (ST7301 has no saved views, so that row is hidden) |
| 16-17 | Other books (Phase 2 screens) and the `file` block (button + its about line) | `src/report/Footer.tsx` | DONE |
| 18-21 | Live journeys JRN-92..104 (Owner + Site Supervisor) | testing agent iteration_451 + own check | DONE: 12/13 pass at first, and JRN-94 passes after the fix (the half comparison now shows the maker's line, and Prepare sends nothing). This run made 2 small books (1 site, 3 chapters each). |

# Phase 7: Masters + "+" quick-add

| # | Pocket | Where | Status |
|---|---|---|---|
| 1-2 | `GET /masters`; Masters home: the masters with `can.see`, in `order`, as glass cards (step bubble, website place, "sirf dekhna") | `app/(shell)/masters.tsx`, `src/masters/data.ts` | DONE |
| 3-5 | List: search `q` (350 ms), `cursor` paging without duplicates, Chalu / Band badge, the master's own filters in the Phase 4 panel; row detail sheet with every field and only the `can` actions | `app/(shell)/master/[key]/index.tsx`, `src/masters/MasterDetail.tsx` | DONE |
| 6 | Form engine from `fields`: text / number / boolean (toggle) / choices (segmented) / dates (wheel) / list-backed fields → Picker or MultiPicker in the top overlay (global list, or another master's rows: Units, Projects, HSN, the parent category) | `src/masters/MasterField.tsx` | DONE |
| 7-11 | Add (POST), change (PUT with the full form + stamp), band / chalu, delete (`?stamp=`), each with its own Idempotency-Key. No answer → same key + same body (`src/save.ts`, shared with Checking's decide); 423 → door waits 2 s ×3; any answer → a new key for the next change | `app/(shell)/master/[key]/form.tsx`, `src/save.ts` | DONE |
| 12-13 | Refusals as given (website lines from `{ok:false, errors}`, 403 / 405 lines, 409 → toast + row reopened with a fresh stamp, 404 → list read again); offline → Save disabled with "Internet nahi hai" | same | DONE |
| 14 | Party bank accounts: list + add with a key (fields of the website's PartyBank form) | `app/(shell)/master/[key]/banks.tsx` | DONE |
| 15-16 | Site ↔ Party links and Client Companies follow `can` (the Supervisor has no link right on ST7301; Client Companies only for the Owner) | — | DONE (see report) |
| 17 | "+" sheet → master add form; after a save the sheet opens again; none to add → its line | `src/PlusSheet.tsx`, `(tabs)/_layout.tsx` | DONE |
| 18-20 | "Pehle chahiye: …" from `need`; 451 → Darshan, form + key forgotten; liquid-glass look, teal focus glow, glossy pill Save, rose glass confirm | — | DONE |
| 21 | Live self-check (Owner / Checker / Site Supervisor, ST7301, TEST APP rows) | testing agent iteration_452 + own check | DONE: 16/17 pass; JRN-116 partly, because the Supervisor has no link right. The fix (a new key after any answer) was rechecked live. |
| — | Root's pocket: a book not made in this session answering 404 → its line + Prepare again opens the book maker (default sections) | `app/(shell)/book/[id]/index.tsx` | DONE |

# Phase 8: Speed, size, identity, self-check, Play Store hand-over

| # | Pocket | Where | Status |
|---|---|---|---|
| 1 | D-11 release switch: `__DEV__` → `EXPO_PUBLIC_API_BASE` (preview), release → `https://sitepe.app/api/owner-app/v1` only | `src/door.ts`, `scripts/release_check.sh` | DONE: the release bundle (`expo export --platform android`) has the Live base and not the preview host; the web preview still reads the preview. Live `/version` answers 401 (reachable); no sign-in on Live |
| 2 | Identity: package `com.dharm.darshan`, versionCode 1, name धर्म, icon / adaptive / new themed monochrome icon, splash | `app.json`, `assets/images/monochrome-icon.png` | DONE |
| 3-4 | Size: removed unused packages (react-query, date-fns, dayjs, webview, web-browser, symbols, haptics, dotenv) and the unused `query-client.ts`. Release JS 5.5 MB (before bytecode), assets 5.3 MB | `package.json` | DONE: estimated AAB download about 20 MB per phone (universal APK about 30 MB) |
| 5-9 | Speed: PIN → Home median 809 ms on web (5 trials; skeleton first at about 0.5 s); lists are FlashList; real blur only on Android 12+; one request at a time for polling | — | DONE (the cold-start figure needs a real phone; it is in HANDOVER.md) |
| 10 | Permissions: Internet only; camera / mic / location / contacts / storage / overlay / vibrate blocked | `app.json` | DONE |
| 11 | Accessibility: no icon-only button without a label (runtime audit: 0 on 7 screens). At 1.3× text, checking numbers and master places wrap to 2 lines and tile money shrinks to fit | `EntryCard.tsx`, `masters.tsx`, `Tiles.tsx`, `Txt.tsx` | DONE |
| 12 | Privacy: storage = device_key + theme only; no figures / PIN / code / token in logs (error boundary and storage warnings only in `__DEV__`); no analytics or crash SDK | `error-boundary.tsx`, `storage-base.ts` | DONE |
| 13-14 | Offline lines + Try again; Darshan opens offline; error paths 400 / 403 / 404 / 405 / 409 / 423 / 429 / 451 / 503 each give a line. A refusal with no detail now says "This report could not be read" | `src/door.ts` | DONE |
| 15 | Per-page self-check of all 100 guide pages | `SELF-CHECK.md`, `self-check/` | DONE: 819 PASS · 123 FAIL (all explained or website items) · 254 N/A |
| 16-18 | Store listing, privacy statement, Data safety answers, 20 store screenshots (Light + Dark, 1080×1920) | `STORE.md`, `store/` | DONE |
| 19 | Owner hand-over note | `HANDOVER.md` | DONE |
| — | Root's pockets: (1) masters form marks empty required boxes with a rose rim after an `ok:false`; (2) after a change, a 409 or Back, the masters list drops its old rows so no action can use a stale stamp | `MasterField.tsx`, `master/[key]/form.tsx`, `master/[key]/index.tsx` | DONE |
| — | Root's last pocket: on masters, ANY 409 (any detail, even none) marks the list stale and re-reads the row; a masters refusal with no detail says "This change could not be saved". Refusals carry their status + raw detail from the door (additive) | `src/masters/held.ts`, `MasterDetail.tsx`, `master/[key]/form.tsx`, `master/[key]/banks.tsx`, `src/door.ts` | DONE: checked on Expo web with intercepted empty 409 / 400 (no real write) |

# Phase 9: Beauty & feel pass (look and motion only)

No request, number, label or rule changed. One spring everywhere (`motion.spring` = damping 18, stiffness 220), timings 150–250 ms, and reduce-motion turns off the shimmer, the rainbow turn and the springs. BEFORE / AFTER screenshots are in `look/` (see `look/before/index.md` and `look/after/index.md`).

| # | Pocket | Where | Status |
|---|---|---|---|
| 1 | Story rings like Instagram: teal → sky → faint rose ring, thin white / navy gap, pastel bubble with the tone icon; viewed = grey ring | `src/ui/StoryRing.tsx`, `src/ui/ToneBubble.tsx`, `src/home/Stories.tsx` | DONE |
| 2 | "धर्म" wordmark teal → sky (MaskedView on the phone, CSS text clip on web); Home header folds on scroll (wordmark 1 → 0.8, name / date fade) into the frosted bar | `src/ui/Frame.tsx` | DONE |
| 3 | Pull to refresh: teal / sky spinner on a surface disc, kept while the same Home calls are out | `src/ui/Frame.tsx` | DONE (Android-only gesture; web has none) |
| 4 | Shimmer skeletons (teal band, 1.2 s, still with reduce-motion) on Home, reports, Checking, masters, "+" sheet, filter waiting row | `src/ui/Shimmer.tsx` + users | DONE |
| 5 | Grid tiles: curved glossy sheen (crescent + bottom light line) instead of the white blob; each tile a faint tint of its own tone; press = squish 0.97 + rose-rim glow | `src/ui/Sheen.tsx`, `src/home/Grid.tsx`, `src/ui/Press.tsx`, `src/content.ts` (tones only) | DONE |
| 6 | Bottom bar hairline highlight; selected tab = the same glossy capsule as the segmented control; "+" 64 dp, frosted body, fading rainbow rim turning every 8 s, soft drop shadow | `src/ui/BottomBar.tsx`, `src/ui/PlusBubble.tsx`, `src/ui/Bubble.tsx` | DONE |
| 7 | "+" sheet grows and rises from the bubble (spring), the bar stays visible and the plus turns into ×; tapping × or a tab closes it with the reverse motion | `src/ui/Sheet.tsx` (`rise`, `lift`, `shut`), `src/PlusSheet.tsx`, `(tabs)/_layout.tsx` | DONE |
| 8 | Filter panel: Apply = glossy teal → sky pill with ink text; Reset / Cancel clear glass; segmented control in a visible glass track (inset shade) | `src/filters/FilterPanel.tsx`, `src/ui/Liquid.tsx`, `src/ui/Bubble.tsx` | DONE. The same pill replaced the other dark navy slabs (Open book, Prepare book, Prepare again, Done, Try again, Save, Badlo, Check, Yes) |
| 9 | Masters: a tone icon per master (Units ruler, Item Categories tag, Services wrench, Items box, Parties people, Kharch wallet, Vehicles truck …), pipeline order kept; same icons in the "+" sheet | `src/masters/look.ts`, `app/(shell)/masters.tsx`, `src/PlusSheet.tsx` | DONE |
| 10 | Report header rhythm 8 / 4 / 12; Filters pill on the title line | `src/report/ReportBody.tsx` | DONE |
| 11 | Report tiles: stripe 3 dp, 60 %, inset; number 700 tabular, label 500 | `src/report/Tiles.tsx` | DONE |
| 12 | Table line cards: every other card faintly tinted; money right-aligned tabular; tap = rose-rim glow | `src/report/Rows.tsx`, `ReportBody.tsx` | DONE |
| 13 | Checking cards: type bubble in its tone, status as a liquid capsule, amount right-aligned; hero card blob → soft top light | `src/checking/EntryCard.tsx`, `(tabs)/checking.tsx` | DONE |
| 14 | Story viewer: module tint strongest at the top fading down; cards with a 1 dp bright rim; the current segment glows | `src/stories/*` | DONE |
| 15 | Bill / Payment: compact Instagram-like title row (52 dp), no empty space above the sub-tabs | `src/ui/Frame.tsx` (`compact`), `src/Hub.tsx` | DONE |
| 16 | Profile: large avatar with the gradient ring, name + company; grouped glass sections; liquid toggle (teal → sky, glossy knob); Unlink soft rose glass | `app/(shell)/profile.tsx`, `src/home/ProfileBubble.tsx`, `src/ui/Toggle.tsx` | DONE |
| 17 | Keypad: lucid glass keys with sheen over a soft bottom fade (deity clear); press = soft ripple; `android_disableSound`, no vibration | `src/Keypad.tsx` | DONE |
| 18 | Empty states: small line-art icon + the existing words, centred (Checking, masters, master rows, "+" sheet, All reports search) | `src/ui/Empty.tsx` + users | DONE |
| 19 | Dark: deeper navy mesh with faint teal / sky glow, glass rims 8 % white, toned bubbles without grey wash | `src/theme.ts` | DONE |
| 20 | Motion: one spring preset everywhere (tabs bubble, toggle, press, "+" sheet, plus → ×, story swipe) | `src/theme.ts` + users | DONE |
| 21 | Self-check: before / after 12 screens Light + Dark; fps on web | `look/` | DONE: AFTER with real ST7301 data and with the same routed samples as BEFORE; Phase 1–8 re-run with real data (Owner / Checker / Site Supervisor): 0 failures (testing agent iteration_454; look journeys iteration_453). Every phone unlinked |

Size: release JS 5,524,201 → 5,541,353 bytes (+17 KB = 0.02 MB), assets unchanged (`release_check.sh` before / after; Live base present, preview host absent). New native module: `@react-native-masked-view/masked-view` (Expo SDK 58 version, in Expo Go).
Fixes from the checks: "+" sheet labels may take 3 lines (Bank Master (company accounts)), tile labels 3 lines, sheet more opaque, keypad digits with a soft shadow, toggle off-rim stronger, `aria-selected` on the bottom tabs. "Total expense excl suppl" is the server's own label (W-16).
fps on web (headless Chromium, rAF count, routed samples): Home scroll 60.1, tab switch ≥ 60, "+" open/close ≥ 60, story swipe 53.8 (Must 50, Plan 60; the mid-Android check is the owner's).

## Phase 10 — Ready for real phones (hardening)

| # | Pocket | Files | State |
|---|---|---|---|
| 1 | Timeouts: reads 20 s, saves 25 s (same key resent), book poll 10 s → "Internet nahi hai" + Try again | `src/door.ts`, `src/save.ts`, `src/book/job.ts` | DONE (hang → line at 20.3 s) |
| 2 | Stale report / list reads aborted on fast tab / filter switches | `src/door.ts`, `src/report/useReport.ts`, `src/checking/useWaiting.ts`, `src/shell.tsx` | DONE (Bills, Challans aborted; only Kiraya drawn) |
| 3 | Identical GETs in flight share one request (aborted only when every caller left) | `src/door.ts` | DONE (0 duplicates over an 18-screen walk) |
| 4 | Slow network: skeletons first, stable order | — (existing) | DONE (400 ms / 50 kB/s: 0 wrong of 18 screens) |
| 5 | 401 mid-session → Darshan, every sheet gone, fresh after PIN | — (existing `closeSession` + `hideOverlay`) | DONE |
| 6 | Long-session memory | — (answers live only in mounted screens) | DONE: 50 reports opened / closed, heap +7.9 MB (Must 60) |
| 7 | Back closes the top-most layer first | `src/ui/Overlay.tsx` (layers close when their screen is left), `src/checking/DecisionBar.tsx` (confirm box first) | DONE; Android hardware Back is human-checked on the phone. On Home, Back is Android's own (app to background, Darshan cover on return) |
| 8 | Keypad Back closes and forgets | — (existing) | DONE |
| 9 | Double-tap guards (ref, not only state) | `app/(shell)/master/[key]/form.tsx`, `banks.tsx`, `src/masters/MasterDetail.tsx`, `app/(shell)/book/make.tsx` | DONE (3 taps → 1 POST; Check: 2 taps → 1 POST, routed) |
| 10 | Dates from the server day, not the phone clock | `src/masters/MasterField.tsx`, `app/(shell)/master/[key]/index.tsx` | DONE |
| 11 | Unknown kind → text, unknown block skipped | — (existing `format.ts`) | DONE |
| 12 | Portrait, 360×640 | — | DONE (all buttons inside; keypad keys shrink to 50 dp) |
| 13 | Keyboard never hides a field | — (existing keyboard-controller) | DONE |
| 14 | 503: 2 / 4 / 8 s, then one calm line + Try again | `src/door.ts` | DONE (2.0 / 4.0 / 8.0 s) |
| 15 | 429: short Retry-After waited silently, then continues | `src/door.ts` | DONE (2.05 s, no line) |
| 16 | Checking header "All Pending <n> · 2nd Opinion <m>" from their own answers | `app/(shell)/(tabs)/checking.tsx` | DONE (3,303 · 76 = server); Home strip unchanged |
| 17 | Darshan keypad: 60 dp keys in the lower 40 % on a soft frosted panel | `src/Keypad.tsx` | DONE on 3 photos; no echo, no vibration |
| 18 | Big lists | — (FlashList) | DONE (routed): 2,000-row register, 4,200 checking (9 pages), 1,000 masters; ~48 cards mounted |
| 19 | WORDS.md audit of app-made lines | `WORDS.md` | DONE |
| 20 | Release size | — | release JS 5,541,353 → 5,544,106 bytes (+2.7 KB), assets unchanged; Live base present, preview host absent |
| 21 | Phase 1–9 re-run with real data | `src/checking/useDecision.ts` | DONE after the preview woke (14:34 UTC): Owner / Checker / Site Supervisor, 0 app failures. Script-only misses re-checked by hand: Bank Book needs its account first (gate passes), owner card 0 can_decide=false, RESP dict keeps first-key order (Reset+Apply re-read is sent), estimate POST blocked by the test write-guard, masters list counts `masters-title`/`masters-sub` (17 masters, 17 icons, order = server), Checker's Bill tab shows its allowed Outstanding Payables. `/tmp/p10/d.py` 3/3 (level 2 → back → level 1 → Home), `/tmp/p10/e.py` 5/5 (Check double-tap → 1 intercepted POST). Fix: an answer without `errors` no longer breaks the entry sheet. Every phone unlinked (phones: []) |

## Phase 11 — Report-by-report verification, part 1 (24 reports)

Harness (test-side, never shipped): `scripts/verify/harness.py` + `core.py` + `fmt.py` + `selftest.py`. Results: `REPORTS-CHECK.md` (Phase 11 rows, method at the top), screenshots `reports-check/<id>.png`, hand checks `reports-check/notes.json`.

| # | Pocket | State |
|---|---|---|
| 1–24 | current-status … dues-advance-book.party | DONE: every row PASS or N/A with reason; 45,175 on-screen values (4,513 rows, auto-paged rows included) compared with the pipeline answer by kind: 0 differ (Q-43). R-1…R-10 100 % run (Q-44). Self-test: a changed value of every block kind is caught |
| F-1 | Tiles block's own `open` / `role` / `note` (Current Status FD / BG block) were not drawn → `current-status.fdbg` unreachable | FIXED `src/report/Tiles.tsx`, `src/report/types.ts`, `src/report/ReportBody.tsx`; re-run current-status + .fdbg PASS |
| F-2 | Back after a tap made within 250 ms of scrolling lost the scroll spot | FIXED `src/ui/keptPlace.ts` (place kept on leave); re-run R-5 of all reports PASS |
| F-3 | Long tile `sub` cut at 3 lines ("… rakam jod me …") | FIXED `src/report/Tiles.tsx` (sub wraps fully) |
| 25 | Wrap-up | DONE: website findings W-23 (Checker has fdbg level without its parent), W-24 (guide gap: tiles block open/role/note, `heat`, `was`), W-25 (read-409 "Company data changed during this read" + figure drift while others write); T-3 closed. Every phone unlinked (phones: []) |

## Phase 27 — Liquid Glass 2.0 (look + motion only)

Material built once in `src/ui/glass/` — `Silk.tsx` (M-5 per-tab silk + veil, `tintOf`), `Lens.tsx` (M-2: fill, silk refraction copy ×1.15 offset — skipped on Android 9–11, highlight blob, rim-hugging crescent specular, chromatic edge, rose hint when selected), `Material.tsx` (M-1 `Track`, M-4 `Pane`, M-3 `useLiquid`: stretch 1.3 × 0.9 then spring damping 18 / stiffness 220; reduce-motion = no stretch / morph). Theme tokens added in `src/theme.ts` (silkVeil, glass*, lens*, pane*, tint*).

| # | Pocket | Files | State |
|---|---|---|---|
| 1 | 7 silks → WebP 540 px | `assets/silk/` | DONE: 49.9 KB total (≤ 1.3 MB) |
| 2 | Silk ground per route, theme-aware, veil | `src/ui/glass/Silk.tsx`, `src/ui/Frame.tsx` (Mesh → Silk) | DONE: Home teal, Bill sky, Payment mint, Checking lavender, others pearl; Dark navy (Home/Bill/Payment) / champagne (Checking, reports, settings) |
| 3–6 | Track, Lens, liquid travel, Pane | `src/ui/glass/*` | DONE |
| 7 | Settings theme toggle: track + lens, sun ↔ moon morph | `src/ui/Toggle.tsx` (`morph`), `app/(shell)/profile.tsx` | DONE |
| 8 | Bottom bar selected tab = travelling lens, tint per tab | `src/ui/BottomBar.tsx`, `src/ui/Bubble.tsx` | DONE |
| 9 | "+" = big lens with rainbow rim + refraction copy | `src/ui/PlusBubble.tsx` | DONE |
| 10 | Segmented controls: track + travelling lens | `src/ui/Bubble.tsx` (Segmented, LiquidTabs) | DONE |
| 11 | Toggles (filters, masters flags): small track + lens | `src/ui/Toggle.tsx` | DONE |
| 12 | Chips: selected = travelling lens (rose hint) | `src/ui/Bubble.tsx` | DONE |
| 13 | Pills: glossy lens pills | `src/ui/Liquid.tsx` | DONE |
| 14, 15, 18 | Story rings, tile icon bubbles, keypad keys = clear lenses | `src/ui/Sheen.tsx` (now the lens) | DONE |
| 16, 17 | Cards / sheets: translucent pane over silk (existing glass fills) | — | DONE (calm, readable) |
| 19, 20 | Per-tab identity, dark warm specular | tokens + Silk | DONE |
| 21 | Perf / size / low-end | — | Home scroll 60.2 fps, tab switch 107.9, "+" 162.3, story swipe 52.2 (web perf); release JS 5,544,106 → 5,552,600 (+8.5 KB incl. Phase 11 fixes), assets +49.9 KB → +58 KB total (≤ 1.5 MB); Android 9–11 lens without refraction copy |
| 22 | Before / after 12 screens + Settings toggle, Light + Dark | `look/v2/` (index.md) | DONE |
| 23 | Regression Phase 1–10 + Phase 11 fixes | — | see testing report |
| 24 | Contrast tokens (muted text, badge) | `src/theme.ts` (muted L #5F7887→#4F6878, D #8AA3B2→#9BB3C1; new badge #C2185B / onBadge #FFFFFF), `src/ui/BottomBar.tsx` + `src/filters/FilterPill.tsx` (badges read tokens) | DONE: muted Light 5.03–5.64:1, Dark 5.34–8.69:1 over panes on every silk (worst 1% pixel + mean, veil + pane); Checking tab badge and Filters pill badge white on #C2185B 5.87:1 (were 3.08 Light) |

---

## Phase 26 — Sign in like the website, PART 1 (pockets 1–8)

Spec: `/app/memory/product/phase26/requirement.md` (D-15…D-23, REQ-250…263). Built only from the Phase 27 material (Sheet/GlassBar, `Pane`, `Segmented` track + travelling lens, `LiquidFill` pill, `Press` rose glow). Shots: `look/v2/phase26/`.

| # | Pocket | Files | State |
|---|---|---|---|
| 1 | Brand file: name, darshan on, release server https://sitepe.app, signUpVisible, welcome words, icon set; door's Live base, Home wordmark and Welcome words read it | `src/brand.ts`, `src/door.ts` (`LIVE_BASE` = brand server + `/api/owner-app/v1`, same value), `app/(shell)/(tabs)/home.tsx`, `app/index.tsx`, `scripts/release_check.sh` (greps server + path) | DONE |
| 2 | Auth client: login / signupCompany / signupEmployee → `<host>/api/auth/*` (host = pipeline base minus `/api/owner-app/v1`); website lines read like its own `authErrorMessage`; token in memory only → door session Bearer | `src/auth/client.ts`, `src/door.ts` (`HOST`) | DONE (bodies = auth.py field names; Bearer checked) |
| 3 | Welcome sheet: frosted Sheet over Darshan (photo clear above), Segmented liquid tabs Sign in · New company · Join company, faint rose rim/glow on the form pane, "I have a link code" row | `src/auth/Welcome.tsx`, `src/auth/Field.tsx` | DONE: Light / Dark / 360×640 / reduce-motion shots |
| 4 | Sign in form: code (6, auto-uppercase), phone (10), PIN (4, hidden), glossy pill (silent until complete); website line as given; 451 → Darshan | `src/auth/SignInForm.tsx` | DONE (401 / 403 / 429 / 503 / pin_step lines intercepted) |
| 5 | New company form + "Your company code: XX1234" card with copy → Open Home | `src/auth/NewCompanyForm.tsx` (expo-clipboard) | DONE (intercepted; no real company made in PART 1) |
| 6 | Join company form → "Request sent — the Owner approves it on the website" → back to Darshan | `src/auth/JoinForm.tsx` | DONE (intercepted; no real join request in PART 1) |
| 7 | Remember sign-in (code + phone only; SecureStore / web sessionStorage); quick PIN keypad = 4th digit → website login, refusal silent | `src/keystore.ts`, `src/keystore.web.ts`, `src/Keypad.tsx` (`signIn` prop), `app/index.tsx` (D-15 door order) | DONE (storage audit: only `sign_in` {code, phone}; no PIN / token) |
| 8 | "I have a link code" → the existing 8-digit link keypad, unchanged | `app/index.tsx`, `src/auth/Welcome.tsx` | DONE (link → open → Home, intercepted; live pending, see below) |

Live check of pocket 4/7 and the link-code path: the old preview answered `404 page not found` on every `/api` path during the first run; the website moved to the new preview test website `https://construction-books-5--6d50sbnr.preview.emergentagent.com` (`.env` EXPO_PUBLIC_API_BASE, `scripts/verify/core.py`, `.emergent/scripts/checks/*.mjs` hosts switched; release bundle: only https://sitepe.app, neither preview host).

### PART 1 live results (new preview, 2026-12-14)

| Journey | Result |
|---|---|
| JRN-260 fresh hold → Welcome sheet (3 tabs + link-code row) | PASS live |
| JRN-261 Sign in ST7301 Owner on the sheet | PASS live: Home "Step1 Owner · Step One Test Co", 7 tiles, 26 stories, Checking 4,455 (same as the link-code Home); storage = `sign_in` {code, phone} only, no PIN / token |
| JRN-262 cold start → hold → quick keypad → PIN | PASS live: keypad (no sheet), Home |
| JRN-263 wrong quick PIN (login intercepted 401) | PASS: nothing visible, keypad stays |
| JRN-269 "I have a link code" → minted code → PIN → Home, then unlink | PASS live: /phone/link 200, /phone/open 200, Home; Settings shows Unlink; Unlink → /phone/unlink 200 → Darshan |
| Link-code regression: device key kept → cold start → hold → old PIN keypad → Home | PASS live. Note: the saved `.emergent/scripts/checks` that seed an old-preview `device_key` or expect a fresh hold to open the keypad need their setup updated (fresh hold now opens the Welcome sheet, D-15; old device keys are not on the new website) — hosts only were changed, as asked |

## Phase 26 — PART 2 (pockets 9–18)

| # | Pocket | Files | State |
|---|---|---|---|
| 9 | Session rules for website tokens: 401 → Darshan (code + phone kept), 451 → Darshan, > 2 min away → Darshan + quick PIN, cold start → Darshan; `/alive` kept (pipeline answers 200 for a website token) | `src/door.ts` (Session `code`), `app/_layout.tsx` / `app/(shell)/_layout.tsx` unchanged | DONE: 451 / 401 intercepted on a live signed-in session → Darshan, quick PIN live → Home again; 1 min away = Home, 3 min away = Darshan → quick keypad → Home |
| 10 | Settings: signed-in phone = "Sign out" (confirm No / Yes) → forget code + phone, memory wiped, Darshan; link-code phone keeps "Unlink"; "Company code ST7301" under the person | `app/(shell)/profile.tsx`, `src/auth/client.ts` | DONE live (shots `settings_signout_{light,dark}.jpeg`, `settings_signout_confirm_light.jpeg`) |
| 11 | Switch account: Sign out → hold → Welcome sheet | — | DONE live (a phone that also keeps an old device key opens the old keypad, by D-15) |
| 12 | Rate / lock lines only on the visible sheet; quick PIN silent | `src/auth/*`, `src/Keypad.tsx` | DONE (intercepted 429 "Wrong PIN 5 times…": sheet shows it, quick keypad shows nothing) |
| 13 | Keyboard-safe (KeyboardAwareScrollView in the sheet), 360×640, Light / Dark, reduce-motion | `src/auth/Welcome.tsx` | DONE on web (real keyboard = human check on a phone) |
| 14 | Privacy re-audit | — | DONE: session/local storage = `sign_in` {code, phone} + `theme`; IndexedDB empty; no token (eyJ) / PIN in storage, cookies or console; no app logging of inputs |
| 15 | Release: auth + pipeline base https://sitepe.app; preview host only in dev | `scripts/release_check.sh` | DONE: OK Live base present, both preview hosts absent |
| 16 | Regression on the link-code path | — | DONE live (link, open, old keypad, Settings Unlink); saved check scripts: see note above |
| 17 | Live test on the new preview | — | DONE: Owner / Supervisor / Checker sign in (JRN-268: Owner 7 tiles + Books + Checking; Supervisor only All reports, 2 stories, no Checking strip — pipeline refuses him `workflow.checking.view`; Checker All reports, 12 stories, Checking 4,454); new company "TEST APP Co 1955" → code TE3200 card + copy → Home (Checking 0) → same code + phone + PIN signs in on the website API and /version; join "TEST APP Join 1955" into ST7301 → "Request sent", pending in /api/users/pending, app sign-in shows "Your account is pending approval by admin", then rejected by the Owner (website now answers "Your account has been rejected"); JRN-270 451 / 401 intercepted |
| 18 | W-26 in `/app/memory/product/pending.md` (in-app account deletion request before public listing) | `/app/memory/product/pending.md` | DONE |

Phones linked at the end: `GET /api/owner-app-links` → `phones: []`.

---

## Phase 28 — Flux, PART 1 (pockets 1–9)

Spec: `/app/memory/product/phase28/requirement.md` (D-24…D-29). Technique: react-native-svg + Reanimated (UI thread), Phase 27 image-copy magnify; no new native library. Shots: `look/v3/` (before: `look/v2/after/`). Bundle: JS 5,556,552 → 5,590,801 bytes (+34.2 KB), no new assets (budget ≤ 1.0 MB).

| # | Pocket | Files | State |
|---|---|---|---|
| 1 | Iridescent rim primitive: layered SVG linear gradients on a stroke (amber → #96E0FF → #A570F0 → #F075FF → amber), white top-left sheen, a hot spot that travels with a shared value (two nested windows over a brighter copy), Light (deeper hues) / Dark tuning, `soft` for panes | `src/ui/flux/Iris.tsx` | DONE |
| 2 | Pearl knob: milky radial #F4F2FA → lilac edge, inner glow, specular, iridescent edge ring, shadow | `src/ui/flux/Pearl.tsx` | DONE |
| 3 | Lens v2: `iris` rim on the lens; oversize lens (taller than its track, `round` circle option); icon magnify 1.15× on the selected bar icon; silk image-copy magnify kept | `src/ui/glass/Lens.tsx`, `src/ui/Bubble.tsx` (`SlidingBubble`) | DONE |
| 4 | Liquid Switch: clear capsule + hair-thin iris rim brightest at the knob, glow halo following it, pearl knob, droplet stretch + one overshoot (LIQUID spring), sun ↔ moon morph inside the pearl; same props / behaviour / testIDs | `src/ui/Toggle.tsx` | DONE: shots `settings_toggle_off_light.jpeg`, `settings_toggle_on_dark.jpeg`; web 60–61 fps |
| 5 | Lens Tabs on the bottom bar: oversize round lens bulging 8 px above the bar, per-tab tint, iris rim, icon magnify; Checking badge (badge/onBadge) and all testIDs kept | `src/ui/BottomBar.tsx` | DONE: `bar_{home,bill,payment,checking}_{light,dark}.jpeg`; tab travel 45–60 fps on web (includes the screen mount) |
| 6 | Lens Tabs on every segmented control (Checking, Bill, Books, Welcome): track iris rim, oversize lens 48 px on a 42 px track (bulges 3 px above + below), chip-row lens 42 px | `src/ui/Bubble.tsx` | DONE: `segmented_checking_{light,dark}.jpeg`; 60 fps |
| 7 | "+" bubble: pearl-clear lens (radial pearl body, clear lens), full iris rim, liquid squish on press-in / spring back; same sheet, testID, labels | `src/ui/PlusBubble.tsx`, `src/ui/Press.tsx` (optional onPressIn / onPressOut pass-through) | DONE: `plus_pressed_{light,dark}.jpeg` |
| 8 | Elastic string pull: iridescent string between pearl anchors under the header, bends under a glass droplet, snaps back with one overshoot; Home (follows the overscroll where the platform reports it, rests bent while the re-read is out) and Checking (dips + snaps when a pull refreshes). RefreshControl, trigger distance and request unchanged | `src/ui/flux/ElasticString.tsx`, `src/ui/Frame.tsx` (lint count unchanged: 1 known), `app/(shell)/(tabs)/checking.tsx` | DONE: `pull_midway_{light,dark}.jpeg`, `pull_checking_{light,dark}.jpeg`, `pull_snapback_overshoot_*.jpeg` (web has no pull gesture: a `__DEV__`-only hook sets a pull for the shots); 60 fps |
| 9 | Darshan hold liquid (D-25): nothing before 300 ms; glass basin at the bottom of the frame with iris rim, liquid rising with a wavy glowing surface (static wave moved by transforms, UI thread), a pearl droplet running once around the rim, early release drains, soft ripple at 2 s, then the same door; no icon, no text; reduce-motion = nothing until 2 s, no wave / orbit; Android 9–11 = flat surface | `src/ui/flux/HoldLiquid.tsx`, `app/index.tsx` | DONE: `darshan_hold_{0ms,200ms,800ms,1800ms,2s_ripple}_{light,dark}.jpeg`, `darshan_release_early_*.jpeg`; 60 fps |

Open: on Android the native RefreshControl does not report the pull distance, so the string there appears from the moment the pull counts (not live during the drag); iOS follows the finger. The 2 s ripple is very soft (the sheet / keypad covers it at once). The flat "Flux Dark" ground (#05060A) is a later pocket (13); Dark shots still show the Phase 27 silk.

### Phase 28 — PART 2 (review + pockets 10–21)

Preview test website down (404) for the whole of PART 2: screens use the guide's sample answers routed test-side (writes blocked), see `look/v3/index.md`.

| # | Pocket | Files | State |
|---|---|---|---|
| R | CTO review of PART 1: switch 64×36 / knob 30, rim 1.8 dp, knob-side halo (10 dp, ~30 %), pearl specular dot + edge ring, Light rims deeper with a dark under-edge; bar lens rim 1.8 + strong specular arc + chromatic halo; "+" rim 2.2 + halo; hold basin = bottom 18 % strip, ~60 % translucent liquid, glow surface 2.4 + 10 dp glow, droplet 16 dp with glow; string 2 dp + glow, droplet 22 dp + specular dot | `src/ui/flux/{Iris,Pearl,HoldLiquid,ElasticString}.tsx`, `src/ui/Toggle.tsx`, `src/ui/glass/Lens.tsx`, `src/ui/Bubble.tsx`, `src/ui/PlusBubble.tsx` | DONE (`look/v3/compare/*`) |
| 10 | Chips: selected = small lens with iris rim (oversize lens); others clear pane chips (paneFill + rim) | `src/ui/Bubble.tsx` | DONE (Checking type row, Books chips; filter-list choice rows untouched) |
| 11 | Pills: every LiquidFill pill (Sign in, Apply, Save, Check, Prepare, Prepare again, Open book, Try again) gets the iris rim; squish on press for Sign in, Apply, Save, Prepare, Prepare again; Reject / Sign out stay rose | `src/ui/Liquid.tsx`, `src/ui/Press.tsx` (`squish`), `src/auth/Field.tsx`, `src/filters/FilterPanel.tsx`, `app/(shell)/master/[key]/form.tsx`, `app/(shell)/book/make.tsx`, `app/(shell)/book/[id]/index.tsx` | DONE (Check is a plain Pressable in DecisionBar: rim yes, squish not added) |
| 12 | Sheets: hairline iridescent top edge; form panes a very faint rim; list / register / Checking cards untouched (REQ-311) | `src/ui/Sheet.tsx`, `src/ui/flux/Iris.tsx` (`IrisEdge`), `src/auth/Field.tsx` | DONE |
| 13 | Flux Dark: ground #05060A (`surface`), the tab's own silk at 12 % + a near-black veil (measured ground ≈ rgb 18,21,29), rims glow; dark silk images no longer bundled; text tokens on the ground / panes ≥ 5.9:1 (muted 6.07, roseInk 6.74, onSurface 11.86) | `src/theme.ts`, `src/ui/glass/Silk.tsx`, `src/ui/glass/Lens.tsx` (copy follows the faint ground) | DONE |
| 14 | Light tuning: deeper rim hues at 0.92, dark under-edge, pearl specular | `src/ui/flux/Iris.tsx`, `src/ui/flux/Pearl.tsx` | DONE |
| 15 | Reduce-motion pass: switch jumps (useLiquid.still), magnify jumps, "+" / pill squish off, string no spring, hold: nothing until 2 s, no wave / orbit | flux pieces | DONE (Part 1 check: basin opacity 0 at 1 s, Welcome at 2 s) |
| 16 | Low-end (Android 9–11, `REFRACT` false): no magnify copy (Lens), flat liquid surface (HoldLiquid) | `src/ui/glass/Lens.tsx`, `src/ui/flux/HoldLiquid.tsx` | DONE in code (device check = human) |
| 17 | D-29a: company code placeholder "AB1234" (Sign in + Join) | `src/auth/SignInForm.tsx`, `src/auth/JoinForm.tsx` | DONE |
| 18 | D-29b: 429 → website `detail` when present, else "Too many attempts. Please wait before trying again." | `src/auth/client.ts` (already so) | DONE (intercepted both) |
| 19 | Performance (web, 3 runs each, Light + Dark): switch 60/60/60; pull 60/60/60 + snap 60/60/60; hold 60/60/60; tab travel 36–61 (median ≈ 50; includes mounting the next screen). Release: JS +35.5 KB vs Phase 27, assets −19.7 KB (dark silks dropped) → net ≈ +15.9 KB | — | DONE |
| 20 | Before / after: 12 screens Light + Dark + toggle, "+", pull, Darshan hold; `look/v3/compare/` side by side with f_05; `look/v3/index.md` | `look/v3/` | DONE (sample answers) |
| 21 | Regression of the saved checks | — | 71 of 72 need the website (they sign in) → not run (website 404). `p26-fresh-hold-welcome-sheet` (no server) replayed: PASS |

### Phase 28 — fix round (independent check)

| # | Fix | Files | State |
|---|---|---|---|
| F-28a | Light contrast (tokens only; Dark untouched): tone teal #13857A → #0A6A61, tone rose #C2415B → #AD304B, muted #4F6878 → #465E6E. Measured against the brightest pixel behind the text in screenshots: Checking card type label 4.00 → 5.74, register amounts 4.32 → 6.21, Settings "Sign out" 4.95 → 6.30, Home Checking summary line 4.91 → 5.70 (rendered text pixels 5.70 / 6.30) | `src/theme.ts` | DONE (`look/v3/fixes/`) |
| F-28b | Plus sheet close: Escape on the web now closes every Sheet (document keydown), like Android Back and a scrim tap | `src/ui/Sheet.tsx` | DONE: live replay of `p27-plus-bubble-sheet` (Escape closes, Bill visible) and the scrim step of `settings-dark-theme-persists` (195,80 → closed); sample run: Escape, scrim (195,60), (195,80) all close |
| F-28c | No `transformOrigin` style any more: Sheet grows from its bottom centre and the wordmark shrinks from its left edge by translate compensation (same look) | `src/ui/Sheet.tsx`, `src/ui/Frame.tsx` (lint count unchanged: 1 known) | DONE: no transform-origin warning anywhere, Finance book Prepare clear (`fixes/finance-book-dark.png`) |
| F-28d | Bottom-bar lens: the lens spring kept wobbling ±40 px for ~2 s on the web, so mid-wobble readings were off; it now travels on a fixed 420 ms ease-out-back curve (one small overshoot) and ends exactly on the tab; `testID="tab-lens"` added | `src/ui/Bubble.tsx`, `src/ui/BottomBar.tsx` | DONE: 390 and 360 wide, every tab, fast round, Back, theme switch → lens centre within 0.8 px of the tab centre at ~0.5 s |
| F-28e | The "unique key" warning on the Finance book screen came only from the trimmed sample answers (their chapter list ends in a "… 11 more" placeholder with no key); on the website's real answers every Maker list is already keyed by `key` and no key warning appears. What broke `p56-light-dark-shots`: on a book chapter, the donut's `<G rotation origin>` made react-native-svg web emit an invalid `transform-origin` DOM prop; that warning's toast stayed and covered Prepare in the Dark pass. Now `transform="rotate(-90 64 64)"` (same picture) | `src/report/Charts.tsx` | DONE: live walk (Light + Dark: Home, Finance book, Prepare→progress, monthly outline, Dues chapter, Bill register, Checking, Settings): 0 React warnings, 0 console errors (only Metro's own "Disconnected from Metro" dev socket message once); `fixes/f28e-*.png` |
| F-28f | Light amber (tone gold, the Bills Register "Unchecked" figure): #9A6A12 → #895E10 (hue 38.8° → 38.7°, only darker; Dark untouched). Brightest pixel behind it: register figure 4.63 → 5.61 (pure white 4.73 → 5.72); same token elsewhere: Checking card type label (Expense / Roznamcha / Loan) 4.40 → 5.32 over its brightest pixel, 4.04 → 4.86 over its darkest; ToneBubble icons (Labour, Quick & Full, Real Stock, masters) on their own pastel ≥ 4.3 | `src/theme.ts` | DONE: `fixes/f28f-{register,checking,home}-light.png` (sample answers) |
| F-28g | Light green (tone green: Checking "Payment" / "Other Income" type labels, Footer "checked" line, Report check title, green report figures, party / site master icons): #1B7F4B → #187243 (hue 148.8° → 148.7°, only darker; Dark untouched). Checking "Payment" label: over its card's brightest pixel 4.62 → 5.45 (darkest pixel 4.22 → 4.98); the offline check's mean-of-box reading was 4.37–4.39. Register "Payable now" figure 4.89 → 5.80; pure white 5.02 → 5.95; ToneBubble icon on its own pastel ≥ 4.45 | `src/theme.ts` | DONE: `fixes/f28g-{checking,register,home}-light.png` (sample answers, no website, saved checks not run) |
Phones: `GET /api/owner-app-links` listed 1 phone (linked 21:27 by another session) → unlinked → `phones: []`.

## Offline batch (preview test website down; sample / recorded answers only)

| # | Pocket | Files | State |
|---|---|---|---|
| O-1 | "Functions are not valid as a React child" toast: **test sample only**. The guide's `samples/register.bills.json` is cut short (`blocks[1].items[6] = "... 5 more"`). `TileCard` (`src/report/Tiles.tsx`) got that string as a tile, and `tile.sub` on a string is `String.prototype.sub` (a function, truthy), rendered as `{tile.sub}`; React printed `<%s>{%s}</%s> … sub`, and the toast stayed into the Checking shot. A real answer cannot carry it: JSON has no functions, and the recorded live Bills Register answer has 11 tile objects and no placeholder (the F-28e live walk of the register: 0 errors). Fix = the test: `scripts/offline-checks/samples.mjs` (and the scratch sample helper) drop `"... N more"` strings; rerun: 0 console errors, no toast (`look/v3/fixes/f28f-register-light.png` retaken) | `scripts/offline-checks/samples.mjs` (test-side) | DONE |
| O-2 | The 8 React-compiler lint errors: **all advisory, none fixed** (no app file changed): see the list below | — | DONE (8 left, justified) |
| O-3 | Store / privacy docs for Phase 26 + 28: accounts (sign in, new company, join company); kept on the phone = company code + phone in the keystore (+ a link-code phone's device key, the theme), never the PIN or token; Data safety = Name + Phone number, sent to the website, not shared, encrypted in transit, account creation yes; deletion **pending W-26, needed before public listing**; 46 new app-made words (Welcome sheet, forms, Sign out) in WORDS.md | `STORE.md`, `HANDOVER.md`, `WORDS.md` | DONE |
| O-4 | `PHONE-TEST.md`: 16 numbered Hinglish steps with "kya dikhna chahiye" and OK / Not OK boxes + how to send a screen recording | `PHONE-TEST.md` | DONE |
| O-5 | Release readiness (no build, no publish): see below | — | DONE |
| O-6 | Offline regression of the saved checks: 81 checks, **42 PASS**, 30 fail on sample data, 9 need the website (list below). Runner: `node scripts/offline-checks/run.mjs [names]` | `scripts/offline-checks/run.mjs`, `samples.mjs`, `recorded/` | DONE |

### O-2: the 8 lint errors (React-compiler rules)
- `app/(shell)/master/[key]/form.tsx:112` and `:118` (react-hooks/immutability, `held.stale = true`): advisory. This sets a module-level flag (`src/masters/held.ts`) in the async save handler after the answer arrives, never during render; the list reads it in its focus effect.
- `app/(shell)/master/[key]/index.tsx:79` (set-state-in-effect, `setGot(busy)`): advisory. It marks the list busy just before its read starts: one extra render, no stale value (the answer is applied behind the `live` guard).
- `app/(shell)/master/[key]/index.tsx:98` ×3 (preserve-manual-memoization, the `useFocusEffect` callback): advisory. The compiler skips memoising because the callback reads the module-level `held`; it uses only stable setters, so `[]` is right and there is no stale closure.
- `src/checking/EntrySheet.tsx:45` (set-state-in-effect, `void open()`): advisory. `open()` is async, so its setState runs after the `/open` answer, not synchronously. `open` is stable (its deps are module, id, session and the stable `start` from `useCountdown`), so it runs once per sheet.
- `src/ui/Frame.tsx:79` (set-state-in-effect, `if (!busy) setPulled(false)`): advisory. It resets the pull state when the re-read ends (one extra render). Rewriting it as derived state could change the tested pull / snap timing, so it is not surely behaviour-neutral and is left.
- Related saved checks (baseline, no code changed): Frame pull `p28-elastic-pull` PASS in 2 of 4 offline runs (see O-6, timing flake); masters `p8-unit-only-name-rose-rims` PASS; the masters 409 / resend checks and the decision-ring checks need the website's rows / a decidable entry (O-6).

### Release readiness
- `scripts/release_check.sh`: exit 0, "OK Live base present" (`https://sitepe.app` + `/api/owner-app/v1`), "OK preview host absent"; JS 5.4 MB, assets 5.3 MB (export only, no build).
- `app.json`: version **1.0.0**, Android `versionCode` **1**, package **`com.dharm.darshan`**, `allowBackup: false` in place (`android.allowBackup`). The `ios.bundleIdentifier` is still the template's `com.emergent.dharmapp.hg0xd8` (Android-only release; change it before any iOS build).
- Icons: `icon.png` 1024², `adaptive-icon.png` 1024² on `#E3F6F7`, `monochrome-icon.png` 1024² (diya alpha inside 334–728 px, within the safe zone). Notes: the adaptive foreground is opaque, with a slightly lighter inner square whose edges (162 / 862 px) sit just outside the 66 % safe zone; on square / squircle masks a faint edge may show, so look at it on the phone (PHONE-TEST 1). The splash is **400 px drawn at 200 dp = 2×**, so on 3× / 4× phones it is upscaled and may look soft; an 800 px splash would be crisp (not changed: look only, and nothing was asked).
- Permissions (merged from the libraries): **INTERNET, ACCESS_NETWORK_STATE, ACCESS_WIFI_STATE** only. Blocked in `app.json`: CAMERA, RECORD_AUDIO, ACCESS_FINE / COARSE_LOCATION, READ_CONTACTS, SYSTEM_ALERT_WINDOW, VIBRATE, READ / WRITE_EXTERNAL_STORAGE (those last two come from expo-file-system / expo-image and are removed).
- Not built, not published.

### O-6: offline regression (sample + recorded answers; nothing sent anywhere)
- **PASS (42):** books-bar-plus-profile, darshan-hidden-keypad, door-503-offline-lines, door-alive-451-hosts, home-header-stories-grid, p23-bill-tab-paging-recent-files, p23-drilldown-breadcrumb-back, p23-register-row-entry-read-only, p26-fresh-hold-welcome-sheet, p26-new-company-ui-and-te3200, p26-refusals-401-429, p26-signin-quickpin-signout, p27-bottombar-lens-silk-tabs, p27-phase11-fixes-fdbg-scroll-wrap, p27-plus-bubble-sheet, p27-readability-light-dark, p27-reduce-motion-tabs-toggle, p27-segmented-chips-toggles-apply, p27-settings-theme-toggle-morph, p28-darshan-hold-liquid, p28-fixes-placeholder-429, p28-lens-centre-on-tab, p28-lens-tabs-plus, p28-liquid-switch-apply, p28-reduce-motion, p28-sheets-close-escape-scrim, p4-choice-flag-chip-jump, p4-parity-reports-1-5, p4-parity-reports-6-10, p4-parity-reports-11-15, p5-all-reports-search, p5-rings-reset-after-darshan, p5-story-viewer, p56-light-dark-shots, p6-book-maker-estimate, p6-custom-compare-blocks, p6-monthly-pages-404, p6-other-books-render, p6-prepare-429-and-again, p7-checker-no-master-rights, p8-unit-only-name-rose-rims, settings-dark-theme-persists.
- **Need the live website: they call it directly (9), not run:** door-open-errors-and-away, link-and-open-pin, p26-linkcode-path-session-rules, p27-darshan-glass-keypad-link, p7-item-409-then-status-fresh, p7-item-add-resend-change-409-band, p8-keypad-link-privacy-fontscale, settings-unlink-no-yes, website-unlink-returns-darshan.
- **Need the website's own data (28), fail on samples:**
  - specific live rows / entries / ids: p23-checking-decision-intercepts-offline-photos, p23-checking-ring-check-flag-own, p23-dark-theme-shots, p8-smoke-checking-filter-404 (a decidable non-own entry), p4-checking-filters-owner-checker, p4-company-panel-multi-sites, p4-dark-filter-shots, p4-memory-cleared-after-away (site id), p4-party-dues-reset-concurrent-choices, p23-payment-bankbook-gate-paging (lists), p6-subcontract-file-block, p23-home-company-report, p23-report-check-errors-unknown-block (report answers), p7-dark-confirm-shot, p7-item-band-chalu, p7-masters-home-items-list, p7-offline-451-dark-shots, p7-party-bank-account-add, p7-plus-unit-add-nostatus-delete, p8-409-back-fresh-stamp (master rows);
  - paging cursors (the samples are one page): p23-checking-list-switch-chips-paging, p23-global-history-cursor-paging;
  - the website's own refusals / jobs: p4-dates-400-and-drill-params, p6-prepare-outline-chapter-files, p26-join-intercepted-pending-rejected;
  - role answers (supervisor / checker): p23-supervisor-only-his-reports, p26-roles-via-sheet, p56-supervisor-stories-no-books.
- **App findings (2), not fixed here (no pocket):**
  - `p28-chips-calm-contrast`: in Light, the Checking card type label **"Payment"** (tone green `#1B7F4B`) measures **4.37–4.39:1** over its card (< 4.5). Suggested next pocket F-28g: deepen the Light green tone like F-28a / F-28f.
  - `p28-elastic-pull`: the "idle" probe on Checking sometimes catches the string still fading (opacity 0.045 → over 0.05) right after the dev pull hook ran on Home; PASS in 2 of 4 runs. Web dev hook only, a timing flake, not a phone behaviour.
- **Side effect, repaired where possible:** the first offline runs let the checks save their screenshots to `/app/e1_test_reports/` as they do live, so 59 real-data shots were overwritten with sample-data ones. 43 tracked files were restored from git (`git checkout HEAD`). The 16 untracked `phase28_shots/*.png` (from the Dec 14 independent check, including `light-register.png`) cannot be restored: re-take them on the next live run. The runner now sends every check screenshot to `/tmp/offline-shots/` (checked: 0 files written under `e1_test_reports`).

## Phase 12 — report-by-report verification, part 2 of 10 (24 reports)

| # | Item | State |
|---|---|---|
| 1–24 | All 24 reports run on the preview test website (ST7301): **0 FAIL**. Every R-line is PASS or N/A with a reason; **26,121 values compared, 0 differ**. Rows in `REPORTS-CHECK.md` → Phase 12, screenshots in `reports-check/<id>.png` | DONE |
| 25 | Wrap-up: no app bug found, so no F-12 fixes; no website finding (every `/check` line OK, so `pending.md` is unchanged); R-9 Supervisor: none of the 24 in his catalog (forced 403 + the app line). R-9 Checker: 3 in his catalog (lender-statements, lender-statements.loan, salary-tds-pending → drawn), 21 not (403 + the line) | DONE |

Harness changes (test-side only, `scripts/verify/`):
- `core.py`: signs in like the app (a remembered sign-in, Darshan hold, the quick PIN; credentials read at run time), so no phone link. Direct reads now go through curl (Cloudflare 1010 refuses urllib). Signs out at the end of each role.
- `harness.py`:
  - "more" groups now carry report objects, not ids (Phase 11 shape), so the All-reports "more" lines are found again.
  - A file block's `about` is read from its own `-about` testID.
  - The story page gets 2.5 s to slide in before a card is tapped.
  - A required value kept from the first place counts as opening the report.
  - A level with no parent row can be opened directly (`VERIFY_DIRECT`, R-1 N/A).
  - A fresh report screen is used for a direct level.
  - REPORTS-CHECK.md rows are written after every report.
- Data notes:
  - **Cash Day Book:** the default day (16 Dec) has no cash entries, so the site level was opened from Cash Day Book with 01–15 Dec.
  - **PC reports:** ST7301 has no PC entries at all, so they compare their empty answers, and `pc.group` was opened directly with kind=site-wise + a site.
  - **Subcontractor:** its statement PDF file block was tapped in the app and downloaded (R-8 PASS).
- Phones: `GET /api/owner-app-links` → `phones: []`; Owner, Supervisor and Checker signed out. No writes (every non-GET is answered by the harness; blocked writes: none asked).

## Phase 29 — Website snapshot (offline copy of the preview's READ answers)

| Item | State |
|---|---|
| `.snapshot/` in `.gitignore` (`git check-ignore` confirms) and in the Metro `blockList` (`metro.config.js`: the default list plus `/[\/\\]\.snapshot[\/\\].*/`); Metro restarted, app loads | DONE |
| Recorder `scripts/offline-checks/record.py` (GET only + `/api/auth/login` for tokens, reused; curl; written as it goes; stops at the first sleeping answers) and `SNAPSHOT.md` (layout, refresh, test data only) | DONE |
| Recorded ~21:55–22:20 UTC (about 25 min, until the preview fell asleep): **2,134 answers, 42 MB**. ST7301 Owner 1,805 (catalog, 17 lists, every report default 215 + /check, levels to depth 3 with 3 rows per open target + up to 5 next pages: 1,057 report answers, 428 /check; Checking 158 incl. every type tab × 2 pages × both views, 10 entries + photos lists; masters 60 incl. rows and bank accounts; 80 entry pages; error answers 400 / 404). ST7301 Checker 204, Site Supervisor 19 (both with catalog, their reports, Checking, 3 forced 403). WA2606 Owner 63 (catalog, 20 report defaults + /check). TE3200 Owner 43 (catalog, 10 report defaults + /check, the empty-state answers) | DONE |
| Offline runner reads the snapshot first: the exact `path?query` per company + role from the mocked sign-in, then the guide samples. POST `/checking/…/open` is built from the recorded entry plus a recorded review clock (never recorded). Snapshot answers get a 250 ms network-like delay so a check's `waitForResponse` after a click is not missed. **Offline suite: 55 of 81 PASS (was 42), 0 lost**, 17 fail, 9 call the website directly | DONE |
| Not recorded (site asleep at 22:20): master rows beyond the first 50 (cursor pages, so the 6 masters checks that use a row id past them fail), binaries (no files by order), universal book outlines (no monthly books in options). Data changed since some checks were written (KR00063, the `kiraya_register` chip, the totals the paging check compares), so those checks fail on any fresh data | NOTE |

## Phase 13 — report-by-report verification, part 3 (24 reports) — SNAPSHOT run

Preview asleep (`POST /api/auth/login {}` → 404), so all 24 reports were run on the Phase 29 recording (`.snapshot/ST7301`). Results are labelled `S` (passed on the recording) or `live pending` in `REPORTS-CHECK.md` → Phase 13; nothing is a live result yet.

| Item | State |
|---|---|
| Harness snapshot mode (`VERIFY_SNAPSHOT=1`, `scripts/verify/core.py`): the app's GETs and the harness's direct reads are answered from `.snapshot/<company>/<role>`; sign-in answered test-side; anything else to the website aborted. An unrecorded address answers 404 and is noted per R-step. `snap_labels` in `harness.py`: PASS → `S`; a step that needed an unrecorded answer → `live pending` (R-2 / R-3 keep their result when only later pages are missing); the raw results are kept in each result file (`R_raw`) | DONE |
| 24 reports: **73,908 values compared, 0 differ**; **no real FAIL** (every raw FAIL was a step with an unrecorded answer); 0 page errors; 0 writes asked. R-1 / R-2 / R-3 / R-7 `S` on 23 (Activity: no recorded day opens it → all `live pending`). Checks opened from the recorded 14 Dec day (the default 16 Dec day has no Checks open) | DONE (snapshot) |
| No app bug found → no F-13 fixes; no website finding → `pending.md` unchanged | DONE |
| **Live pending** (run live when the preview is awake): R-4 on 21 (the filter tries ask addresses that were not recorded; N/A on day and checks); R-8 on all 12 registers (files are binaries, not recorded); R-9 on 20 (forced answers for Checker / Supervisor were recorded for only 3 reports; `S` on employee-tracking.me, employee-tracking.score, checking); R-6 on 11 (later pages past those recorded); R-5 on team, govt-receipts, trip; R-7 on checking, payments, labour (one address each); everything on employee-tracking.activity | PENDING (live) |
| Phones: no live call and no sign-in were made in this run (the snapshot answered everything), so nothing to unlink; the last live check (Phase 29) left `phones: []` | — |

## Phase 14 — report-by-report verification, part 4 (24 reports) — SNAPSHOT run

Preview asleep (`POST /api/auth/login {}` → 404); method as Phase 13 (`VERIFY_SNAPSHOT=1`, `S` / `live pending`), rows in `REPORTS-CHECK.md` → Phase 14. Three harness lanes in parallel (rows rewritten at the end).

| Item | State |
|---|---|
| 24 reports: **151,231 values compared, 0 differ**; 0 page errors; 0 writes. R-1 / R-2 / R-3 / R-10 `S` 24 / 24; R-6 `S` 6, LP 15, N/A 3; R-7 `S` 11, LP 13; R-5 `S` 1, LP 1, N/A 22; R-8 LP 8, N/A 16; R-4 LP 24; R-9 LP 24 | DONE (snapshot) |
| Harness fix (test-side): the page-duplicate check counted identical rows with no id as duplicates. Register · Loans has 69 repeated payment / reversal rows with no id, two of them on page 2. Only rows with an open / id now count; Loans re-run → R-6 `S` | DONE |
| No app bug → no F-14 fixes; no website finding | DONE |

## Phase 15 — report-by-report verification, part 5 (24 reports) — SNAPSHOT run

Preview asleep; same method (`S` / `live pending`), rows in `REPORTS-CHECK.md` → Phase 15.

| Item | State |
|---|---|
| 24 reports: **70,871 values compared, 0 differ**; 0 page errors; 0 writes. R-1 / R-2 / R-3 / R-7 `S` 24 / 24; R-10 `S` 23, N/A 1; R-6 `S` 14, LP 1, N/A 9; R-5 N/A 24; R-8 N/A 24; R-4 LP 24; R-9 LP 24 | DONE (snapshot) |
| The first lanes ran before the page-duplicate fix (Phase 14), so 11 reports showed id-less repeated "sources" rows as duplicates (transfer.register: 49 identical rows, no id; wallet-balances: 117). Re-run with the fix → R-6 `S` on all 11 | DONE |
| No app bug → no F-15 fixes; no website finding | DONE |

## Phase 16 — report-by-report verification, part 6 (24 reports) — SNAPSHOT run

Preview asleep; same method, rows in `REPORTS-CHECK.md` → Phase 16.

| Item | State |
|---|---|
| 24 reports: **71,429 values compared, 0 differ**; 0 page errors; 0 writes. R-1 / R-2 / R-3 `S` 24 / 24; R-10 `S` 23, N/A 1; R-7 `S` 19, LP 5; R-6 `S` 9, LP 5, N/A 10; R-5 N/A 24; R-8 N/A 24; R-4 LP 24; R-9 LP 24 | DONE (snapshot) |
| Harness fix (test-side): R-3 placed each block where it was first seen. In GRN Register the 58-row "By Supplier" table was still growing when "By Site" was first seen, so the harness reported "By Site" after "Monthly Trend". The app's DOM order is right (checked). The harness now keeps the latest place; re-run → R-3 `S` | DONE |
| No app bug → no F-16 fixes; no website finding | DONE |

## Phase 17 — report-by-report verification, part 7 (24 reports) — SNAPSHOT run

Preview asleep at the start (`POST /api/auth/login {}` → 404); method as Phases 13–16 (`S` / `live pending`), rows in `REPORTS-CHECK.md` → Phase 17.

| Item | State |
|---|---|
| 24 reports: **75,605 values compared, 0 differ**; 0 page errors; 0 writes. R-1 / R-2 / R-3 `S` 24; R-10 `S` 20, N/A 4; R-7 `S` 17, LP 7; R-6 `S` 7, LP 6, N/A 11; R-5 / R-8 N/A 24; R-4 LP 24; R-9 LP 24 | DONE (snapshot) |
| No app bug → no F-17 fixes; no website finding | DONE |

## Phase 18 — report-by-report verification, part 8 (24 reports) — SNAPSHOT run

Preview asleep at the start (404); same method, rows in `REPORTS-CHECK.md` → Phase 18.

| Item | State |
|---|---|
| 24 reports: **144,593 values compared, 0 differ**; 0 page errors; 0 writes. R-1 / R-2 / R-3 / R-10 `S` 24; R-7 `S` 14, LP 10; R-6 `S` 5, LP 13, N/A 6; R-5 / R-8 N/A 24; R-4 LP 24; R-9 LP 24 | DONE (snapshot) |
| No app bug → no F-18 fixes; no website finding | DONE |

## Phase 19 — report-by-report verification, part 9 (24 reports) — SNAPSHOT run

Preview asleep at the start (404); same method, rows in `REPORTS-CHECK.md` → Phase 19.

| Item | State |
|---|---|
| 24 reports: **127,092 values compared, 0 differ**; 0 page errors; 0 writes. R-1 `S` 24; R-2 `S` 23, LP 1; R-3 `S` 23, LP 1; R-10 `S` 22, LP 1, N/A 1; R-7 `S` 9, LP 15; R-6 `S` 3, LP 15, N/A 6; R-5 / R-8 N/A 23, LP 1; R-4 LP 24; R-9 LP 24 | DONE (snapshot) |
| Party Transactions (`quick.people.transactions`): the default ask is the website's own **400** "Select a party type or up to 200 parties…", though the catalog marks no filter required. The app shows the line as sent (correct by the rules) → website finding **W-27**; its R-2…R-10 are `live pending` (no recorded answer with a party type) | W-27 |
| No app bug → no F-19 fixes | DONE |

## Phase 20 — report-by-report verification, part 10 (24 reports) + levels sweep — SNAPSHOT run

Preview asleep at the start (404); same method, rows in `REPORTS-CHECK.md` → Phase 20.

| Item | State |
|---|---|
| 24 reports: **40,085 values compared, 0 differ**; 0 page errors; 0 writes. R-1 / R-2 / R-3 `S` 24; R-10 `S` 14, N/A 10; R-7 `S` 22, LP 2; R-6 `S` 5, LP 4, N/A 15; R-5 `S` 3, LP 1, N/A 20; R-8 N/A 24; R-4 LP 23, N/A 1; R-9 LP 24 | DONE (snapshot) |
| Harness (test-side): Reports Hub has 100 open targets. The R-5 walk of all of them ran for more than an hour and was stopped, so R-5 now walks a sample of the first 15 targets and says so in the notes (`VERIFY_MAX_WALKS`). Hub re-run in 12 min (R-5 `live pending`: one of the 15 walks reaches an unrecorded level) | DONE |
| **Levels sweep** (`scripts/verify/sweep.py`): 240 report ids in the recorded ST7301 catalogs (Owner 240, Checker 31, Supervisor 4; the last two are subsets). 176 ids are reached through `open` in the recorded answers, all of them catalog ids (0 level-only ids). **240 / 240 have a REPORTS-CHECK row in Phases 11–20; 0 not covered** | DONE |
| No app bug → no F-20 fixes; no website finding | DONE |

## Phase 30 — Offline suite (test-side only)

| Pocket | Item | State |
|---|---|---|
| 1–3 | The 26 not-passing checks (Phase 29: 55 PASS, 17 FAIL, 9 call the website) classified: 9 call the website themselves, 4 assert website answers to writes, 9 need unrecorded answers (masters past page 1, list searches, `/open`, KR00063, site-filtered asks, `/check` with filters, the 400 line), 2 job / binary, 1 live totals, 1 timing (`p28-elastic-pull`) | DONE |
| 4–8 | The 9 that call the website directly (`request` fixture: link codes, unlink, row stamps) cannot be re-pointed without changing what they prove → `live only` with that reason | DONE (`live only`) |
| 9–13 | Data selection by `fixture` instead of check edits: master lists from the recorded pages with search, status and cursors, plus the 3 rows the checks name by id (labelled `_fixture`); list searches from the recorded list | DONE |
| 14–17 | Refusal fixture: the rejected join → 403 "Your account has been rejected" (seen live 2026-12-14). 400 dates / 409 stamps / write answers have no recorded or guide-verbatim answer → `live only` | DONE |
| 18–20 | Masters past 50 → fixture (above); book-preparation job → `live only` (never recorded; the guide gives no progress sequence verbatim) | DONE |
| 21–22 | `p28-elastic-pull` timing-safe: the idle probe looks once more after 1.5 s (same assertion) — the only check edit | DONE |
| 23 | Whole suite 3×: **59 PASS / 0 FAIL / 22 `live only`, identical in all 3 runs → flake 0** | DONE |
| 24 | `scripts/offline-checks/OFFLINE-SUITE.md` (how to run, every fixture and its source, the `live only` list) | DONE |
| 25 | **Before → after: 55 → 59 PASS; 17 → 0 FAIL; Q-700 Offline.Pass = 59 / 59 = 100 % (excluding `live only`); Q-701 flake = 0** | DONE |

## Phase 31: unit tests (dev-only)
Runner: `npx jest` / `npx jest --coverage` (`jest.config.js`, `tests/unit/`). Dev dependencies only (`jest-expo ~58.0.16`, `jest ^29`, `@types/jest ^29`, `@react-native/jest-preset ~0.88.2`); nothing under `tests/` is imported by the app, so **release bundle growth = 0** (no file under `app/` or `src/` changed in this phase).

| Pocket | What | Evidence | Status |
|---|---|---|---|
| 1-2 | Runner + config, `@/` alias, test base URL in `setup.js` | 5 suites run | DONE |
| 3-6 | `door.ts`: calls, refusal lines (401/403/404/409/422/423/429/451/5xx/offline), quiet 401 sign-out, share-in-flight reads | `door.test.ts` | DONE |
| 7-10 | `format.ts` against the harness `fmt.py` cases (generated from fmt.py, all kinds) + lakh grouping/negatives | `format.test.ts` | DONE |
| 11-13 | `filters/model.ts` (defaults, current, changed count, ids, keep/forget) and `masters/held.ts` (row + stale flag) | `filters-masters.test.ts` | DONE |
| 14-15 | `checking/decide.ts` body shapes; `useDecision`: same Idempotency-Key on Retry, busy double-tap ignored, ok:false errors, missing errors list, wait seconds, quiet/gone | `decision.test.ts` | DONE |
| 16-19 | `auth/client.ts`: sign-in body, only `{code, phone}` kept (never PIN/token), refusal details, sign-out | `auth.test.ts` | DONE |
| 20 | Bug fixes proven by a test | none: no test proved an app bug, so **no F-31 fix** | DONE |
| 21 | npm audit | `yarn audit`: 133 (125 moderate, 8 high), all transitive in tooling: `ws` ×7 (via `expo` / `react-native` dev server: pong-flood DoS), `zod` ×1 (via `eslint-config-expo`). None reaches the release bundle's runtime path; no forced resolutions (they would change Expo-pinned versions) | DONE (recorded) |
| 22 | Lint advisories | the same 8 React-compiler advisories as O-2 (form.tsx 112/118, master index 79/98×3, EntrySheet 45, Frame 79): kept, justified there; `held.ts` behaviour is now proved by unit tests. Test files: `import/first` disabled (jest.mock must precede imports), one `react-hooks/globals` disable on the test slot store | DONE |

**77 tests, 5 suites, all pass.** Line coverage: door 86.2 %, format 86.2 %, auth/client 97.3 %, filters/model 100 %, masters/held 100 %, brand 100 %, checking/decide 100 %, checking/useDecision 100 % (all files 92.1 %). tsc 0.

## Phase 37: guide 5.1.0 (the first 50 reports + दिखाओ)
Preview awake at the start (401): the snapshot was refreshed under 5.1.0 first (pocket 13), then the live journeys ran. Phones `[]` at the end.

| Pocket | What | Evidence | Status |
|---|---|---|---|
| 1 | `GUIDE = "5.1.0"` (`src/pipeline.ts`); Settings line | JRN-379 live: website 5.1.0, app "Guide 5.1.0 · owner-app/v1" | DONE |
| 2 | `Report.dikhao` + tolerant `viewsOf`, `specIndex` (`src/content.ts`) | `tests/unit/dikhao.test.ts` | DONE |
| 3 | All Reports / Aur reports only from catalog reports (`all-reports.tsx`) | JRN-370 live: 0 outside the catalog, Aur reports 23, search works | DONE |
| 4 | MAPPING audit (`scripts/verify/mapping_audit.py`), MAPPING.md section | 68 targets, 45 shown, 23 hidden (2 are now views) | DONE |
| 5 | दिखाओ chip row (`src/report/Dikhao.tsx`, Flux LiquidTabs, tablist + tab/selected, 44 pt targets) | shots `reports-check/dikhao-{light,dark}-{360,390}*.png` | DONE |
| 6 | View switch in place (`app/(shell)/report/[id].tsx`, `key={view}`) | JRN-371/372 live | DONE |
| 7 | Filter carry D-31 (`src/report/views.ts` `carry`), per-view panel (view's own filters via `specIndex`) | JRN-372 live: date range + site carried, 63/63 values = pipeline | DONE |
| 8 | Levels inside a view, Back keeps the view | live: no view answer has a level (0 / 28); offline `fixture` check `p37-dikhao-chooser` (Back keeps the chosen chip) | DONE (live N/A by data) |
| 9 | Files per view | follows `id` = view; no view lists files (W-28) | DONE |
| 10 | Report check per view | JRN-374 live: `/check/quick.payments.summary` | DONE |
| 11 | Check everything (`src/report/CheckAllSheet.tsx`, entry at the end of All Reports) + `nothing_to_check` | JRN-377 live: Owner 78 / 78 drawn; Supervisor real `nothing_to_check` + intercepted → "Aapke liye abhi koi report nahi" | DONE |
| 12 | Rights | JRN-376 live: Checker 7 reports, chooser = its views; Supervisor 0; forced hidden → 403 line | DONE |
| 13 | Snapshot under 5.1.0 (`record.py` FORCE=1 + views + `/check`) | Owner / Checker / Supervisor / WA2606 / TE3200 | DONE |
| 14 | Offline fixtures + suite for the smaller catalog | `p37-dikhao-chooser` (labelled `fixture`) | DONE |
| 15 | Saved checks that assumed the old catalog | `p6-other-books-render` (Loan & Interest hidden), `p23-global-history-cursor-paging` (now: not offered) | DONE |
| 16 | Unit tests | 84 (7 new) | DONE |
| 17 | Live JRN-370…379 | `reports-check/p37-live37-run.log`, `p37-live37.json`, `p37-*.png` | DONE (373 N/A by data) |
| 18 | Look shots | 8 shots | DONE |
| 19 | Contrast / a11y of the chooser | label muted 6.6:1 / 9.27:1; chips tab + selected | DONE |
| 20 | Offline suite + unit tests | offline 60 PASS / 0 FAIL / 22 live only (82 checks); unit 84; tsc 0; lint = the 8 known advisories | DONE |
| 21 | Live regression | JRN-378: grid 6 (none outside), stories, Checking, masters, Universal | DONE |
| 22 | release_check.sh | exit 0, Live base only | DONE |
| 23 | PROGRESS / MAPPING / WORDS | this section | DONE |
| 24 | Website findings | W-28, W-29 (info) | DONE |
| 25 | Wrap-up | phones `[]` | DONE |

## Phase 38: guide 5.2.0 (75 reports, Naye reports, Important story, form_of)
Preview awake: the snapshot was refreshed under 5.2.0 first (pocket 9), then the live journeys and the Phase 38 harness run. Phones `[]` at the end.

| Pocket | What | Evidence | Status |
|---|---|---|---|
| 1 | `GUIDE = "5.2.0"`; D-41 `newerMinor`; Settings shows the website's guide + info dot (`settings-guide-newer`) if newer, warning only for another pipeline | JRN-386 live (5.2.0, no dot; intercepted 5.3.0 → dot, app works) | DONE |
| 2 | `Catalog.naye` types + tolerant `nayeOf` (`src/content.ts`, `src/pipeline.ts`) | `tests/unit/naye.test.ts` | DONE |
| 3 | Home "Naye reports" (`src/home/Naye.tsx`: glass Track + Pane + flux Iris rim cards, plain lines) | JRN-380 live: 7 groups in order, 8 cards, 17 lines, 0 outside the catalog | DONE |
| 4 | Important story at `naye.story.place` (`shownStories`) | JRN-381 live: row wallet, important, p2…; 8 reports in order | DONE |
| 5 | `form_of` line opens `/reports/{report}` alone | JRN-384 live (intercepted naye; no live form_of line, W-30) | DONE |
| 6 | `more` दिखाओ | JRN-383 live: Subcontract Report → Subcontract cards, Labour / Subcontract Summary | DONE |
| 7 | Grid / stories follow the catalog; MAPPING.md | loan-interest, salary-tds-pending, tax-summary back; 19 hidden | DONE |
| 8 | D-42 All Reports "Aapke liye abhi koi report nahi" | JRN-385 live (Supervisor) | DONE |
| 9 | Snapshot under 5.2.0 (Owner, Checker, Supervisor, WA2606, TE3200; 75 + views + /check) | `.snapshot/` | DONE |
| 10 | Offline fixtures: naye empty / Important only / form_of (`p38-naye-fixtures`, labelled `fixture`) | offline PASS | DONE |
| 11 | Unit tests | 90 (6 new) | DONE |
| 12 | Live JRN-380…387 | all PASS (`reports-check/p38-live-run2.log`, `p38-live38.json`) | DONE |
| 13 | Shots | `reports-check/naye-{light,dark}-{360,390}.png`, `naye-important-*.png`, `important-story-*.png` | DONE |
| 14 | Contrast + a11y | card text onSurface 14.99 / 18.13:1, group labels muted 6.6 / 9.27:1; cards 92 pt, lines 52 pt, buttons with labels | DONE |
| 15 | Offline suite + unit tests | offline 67 PASS / 0 FAIL / 25 live only (92 checks; `home-header-stories-grid` now opens P2 by id, Important is 2nd); unit 90; tsc 0; lint = the 8 known advisories | DONE |
| 16 | Live regression | JRN-387: Home lines 35, grid 7 (loan-interest back), Checking, masters, Universal | DONE |
| 17 | release_check.sh | exit 0 | DONE |
| 18 | PROGRESS / MAPPING / WORDS | here | DONE |
| 19 | Findings | W-30, W-29 update | DONE |
| 20–24 | The 25 new reports + 6 views, harness live | REPORTS-CHECK "Phase 38": 31 rows, 0 FAIL; 100,986 values, 0 differ; R-9 62 / 62 | DONE |
| 25 | Wrap-up | phones `[]` | DONE |

Saved checks the tester flagged, changed to follow the catalog / the website's version (checks only): `p37-live-grid-catalog-tiles` (live PASS: catalog 5.2.0, 0 tiles outside), `p37-live-settings-guide-version` (live PASS: Guide 5.2.0 = website). Three `p37-live-*` checks call the website themselves → listed `live only` in the offline runner.

## Phase 33: Speed and weight. Pocket 1 done, then stopped (preview awake)
- The 2026-12-16 check (`POST /api/auth/login {}`) answered 401, so the preview is awake. As instructed, the work stopped after pocket 1 and no live work was started.
- Pocket 1, baseline (SPEED.md): `scripts/speed/measure.mjs` on snapshot answers; nothing escaped to the website.
  - prod web export, CPU 1×: cold → Darshan 828 ms, PIN → Home ready 412 ms, Home → report 638 ms, Bank Book first row 292 ms, scroll 60 fps with 0 long frames, heap 20.9 → 25.4 MB.
  - CPU 4×: cold 1,663 ms, Home ready 924 ms, report 899 ms, scroll still 60 fps.
  - Release (Android export): JS 5,600,884 B (1,005,352 B gzip), assets 5,330,576 B, 59 files.
- No app code changed. tsc is clean and the unit tests pass. Pockets 2–25 of Phase 33 and all of Phase 34 are not started.

## Phase 33: Speed and weight, pockets 2–25 (offline, snapshot) — DONE
- 3 fixes (SPEED.md):
  - **F-33-1:** icons are imported from their own lucide files (`src/icons.ts`; 43 importers). JS −2.26 MB, heap −5.1 MB.
  - **F-33-2:** the Latin Noto fonts are cut to Latin + symbols. Assets −1.45 MB.
  - **F-33-3:** the book maker asks for its first estimate at once (548 → 69 ms, still 1 request).
- Measured, before → after (prod web, CPU 4×):
  - cold start → Darshan 1,668 → 1,247 ms
  - PIN → Home 920 → 905 ms
  - Home → report 892 → 888 ms
  - scroll 60 fps (unchanged)
  - heap 20.8 → 15.7 MB
- Release: 10,931,460 → 7,218,287 B (−34 %); only https://sitepe.app is called; the preview host is absent.
- 16 screens, Light and Dark, are pixel-identical (0.000 %).
- Offline suite 67 / 0 / 25 live only of 92 after every fix; unit tests 90 / 90; tsc clean; lint = the 8 known O-2 advisories.
- Left for a real phone: cold start and memory PSS on a low-end Android.

## Phase 34: Security and privacy audit, pockets 1–25 (offline, snapshot) — DONE
- SECURITY.md: 7 findings, 0 critical / 0 high / 0 open.
  - **S-1 (medium), fixed (F-34-1):** NetInfo's iPhone internet check would call clients3.google.com; it is now off (`src/checking/online.ts`).
  - **S-2 (low), fixed (F-34-2):** an export file name from the website could act as a path; it is now a name only (`src/report/files.ts`).
  - **S-3:** FLAG_SECURE, written up as an owner decision; not changed.
  - **S-4 / S-5 / S-6 / S-7:** info or low; no change.
- Audit run (`scripts/security/audit.mjs` → `audit-run.json`):
  - The token is in no storage and not in the DOM.
  - Storage holds `sign_in {code, phone}` plus `theme`; sign-out leaves `theme` only.
  - The cover is up while away; 2-min away → Darshan; a 401 → Darshan; no token requests after a lock.
  - Console: no leaks.
- Manifest: only `INTERNET`, `allowBackup=false`, `dharm` scheme only, no cleartext, not debuggable.
- Licences: 57 MIT + 3 ISC in the bundle; fonts OFL.
- Unit tests 93 / 93 (+3 in `security.test.ts`); offline suite 67 / 0 / 25 live only of 92; tsc clean; lint = the 8 known O-2 advisories.
- Release: JS 3,339,058 B, assets 3,879,480 B (+251 B for the fixes). Live base present, preview host absent.
- 16 screens, Light and Dark, are still pixel-identical.

## Phase 55: Checking dashboard deep pass (offline, 2026-12-16)
- 25 of 25 pockets done; details in CHECKING.md.
- `scripts/checking/deep.mjs`: 74 checks over 6 groups, all passing. Covered:
  - list, filters, search, all 29 modules, paging
  - sheet facts / photos / history
  - ring + every decision answer (intercepted)
  - roles, empty / slow / error, Light/Dark 360/390, reduce motion, a11y
- **F-55-1:** `src/ui/Press.tsx`. A shut Flag / Reject now carries aria-disabled on web.
- **F-55-2:** `src/door.ts`. A 5xx with a website `detail` shows that line, not the app's.
- W-33 (website): `other_income` facts are all `kind: "text"`.
- Unit tests 99 / 99 (+1 door test); offline suite 70 / 0 / 25 live only of 95; tsc clean.

## Phase 35: Flux polish 2 (offline, 2026-12-16)
Looks and motion only. Lists and Checking cards stay calm.
- **Shots:** `look/v4/before/` and `look/v4/after/`, made by `scripts/look/v4.mjs before|after`.
  - 16 surfaces × Light/Dark = 32 pairs, at rest, with reduce motion.
  - The after shots are pixel-identical to the before shots (0.00 % changed), so nothing moved at rest.

| # | Pocket | Result |
|---|---|---|
| 1 | Check pill squish | done: `decision-check` is now `Press squish` with the same testID, disabled while counting / shut, and the same liquid fill (`src/checking/DecisionBar.tsx`) |
| 2 | Filter option rows | v4 05: lens chips as Phase 27; no change |
| 3 | Report headers | v4 03; no change |
| 4 | Story viewer chrome | v4 07; no change |
| 5 | Books screen | v4 08; no change |
| 6 | Masters list + form fields | v4 09 / 10. **F-35-1:** master row "Chalu" was 2.37:1 in Light; it now uses the deep tone teal: 0 flags (`app/(shell)/master/[key]/index.tsx`) |
| 7 | Entry sheet chrome | v4 12; no change |
| 8 | Toast / status lines | the toast exit now uses `motion.fast` (P20) |
| 9 | Empty states | v4 14; no change |
| 10 | Error states | v4 13 (website line + liquid Try again); no change |
| 11 | Picker sheet | v4 05; no change |
| 12 | Date picker | v4 06; no change |
| 13 | All Reports search bar | v4 02; no change |
| 14 | Home strip + tiles rim | v4 01; no change |
| 15 | Darshan keypad | v4 15; no change |
| 16 | Welcome sheet | v4 16; no change |
| 17 | Dark per-tab tints | v4 dark set; no change |
| 18 | Light silk | v4 light set; no change |
| 19 | Icon set | all 74 icons come from `src/icons.ts` (lucide per-icon); no stray icon imports |
| 20 | One motion config | `motion.snap` added for the elastic pull's overshoot. Off-scale timings moved to `motion.fast` / `motion.base`: Photos, confirm box, toast, toggle, story drop, pull (Frame + Checking). Designed effects keep their own timings: ring 1 s, shimmer, hold liquid, Darshan rise, bubble travel |
| 21 | Haptics hints | not added: `expo-haptics` is not installed; it is a new native dependency, needs an off switch in Settings and a release build → owner decision |
| 22 | Before / after | look/v4 |
| 23 | Contrast sweep | `scripts/a11y/contrast.mjs` Light + Dark. One real flag, fixed (F-35-1). Left as known sampler cases: text on the liquid / selected bubble (tab-bill, story ring, book-prepare on its fill) and inactive glass tab labels at 3.01:1 (`#465E6E` on the chip; Phase 28 muted token) |
| 24 | Regression | deep.mjs sheet 22 / 22 after P1; offline suite + unit tests green |
| 25 | Wrap-up | release JS 3,339,526 B (+468 B since Phase 34), assets 3,879,480 B; Live base present, preview host absent |

## Phase 36: error, empty and slow states (offline, 2026-12-16)
- 25 of 25 pockets done or justified; details in STATES.md.
- `scripts/states/states.mjs`: 34 fixture checks over 6 groups, all passing.
- **F-36-1:** `src/door.ts`. A screen mounting again joined an aborted shared read and stayed loading; Settings showed "Guide 5.2.0" instead of the website's 5.3.0.
- **F-36-2:** `app/(shell)/book/[id]/index.tsx` and `src/books/BookFile.tsx`. A failed book or file with no `error` now gets the app's line.
- **P5:** the offline line asks again by itself when the phone is back online (`src/ui/Problem.tsx`).
- **P6:** "Thoda waqt lag raha hai…" under the skeletons after 3 s (`src/ui/SlowLine.tsx`).
- Unit tests 100 / 100; offline suite 70 / 0 / 25 live only of 95; tsc clean. Release JS 3,340,711 B; Live only.

## Phase 39: Release readiness + version rule D-43 (offline, 2026-12-16)
Nothing was built or published. Only the config and files were checked.

| # | Pocket | Result |
|---|---|---|
| 1 | Version compare util | `partsOf` + `needsNewApp` (`src/pipeline.ts`); unit tests `tests/unit/version.test.ts` 4 / 4 |
| 2 | "Naya app chahiye" screen + wiring | `src/ui/NewAppNeeded.tsx`: Flux glass on Silk, the website's `detail` if any, liquid "Phir se dekho" that re-asks /version. `VersionGate` in `app/(shell)/_layout.tsx` waits for the first /version, so no report is asked before the rule is known. A failed /version keeps the app as today |
| 3 | Fixture checks | `scripts/release/d43.mjs`: 16 / 16, results below |
| 4 | app.json identity | name धर्म, version 1.0.0, versionCode 1, package `com.dharm.darshan`: unchanged ✓ |
| 5 | Adaptive icon safe zone / monochrome | diya + bubble inside the 66 dp safe circle (max radius 0.21 W ≤ 0.31 W) ✓; monochrome = 1 colour + alpha ✓ |
| 6 | Splash | 400×400 square, `contain`, 200 dp wide: no stretch ✓. **R-1 done** (CTO): a dark splash, see "Pocket R-1" below |
| 7 | Permissions | config: INTERNET only; CAMERA / RECORD_AUDIO / LOCATION / CONTACTS / SYSTEM_ALERT_WINDOW / VIBRATE / READ+WRITE_EXTERNAL_STORAGE blocked (`tools:node="remove"`). Library manifests also add ACCESS_NETWORK_STATE (expo-image, NetInfo). **R-2 accepted** (CTO): REQ-392 now reads **"INTERNET + network state (no prompt)"**; network state is what the "Internet nahi hai" line needs |
| 8 | allowBackup / cleartext / debuggable | `allowBackup=false` + secure-store backup / data-extraction rules ✓; cleartext and debuggable are on only in debug builds (Expo / Gradle release defaults) ✓ |
| 9 | Hermes / R8 | Hermes = SDK 54 default (no `jsEngine` override) ✓. R8 / ProGuard minify is **off** (Expo default; turning it on needs expo-build-properties). **R-3** (CTO): R8 stays off until the owner's first phone test passes |
| 10 | release_check.sh | Live base present, preview host absent; release JS 3,342,922 B (+2,211 B: D-43 screen + gate), assets 3,879,480 B |
| 11 | STORE.md | final for the private build; ContractPe listing kept separate; permissions line for Data safety |
| 12 | PHONE-TEST.md | new section D: Naye section, Important story, दिखाओ, Check everything, Guide line / dot |
| 13 | HANDOVER.md | "Make the APK and install it": Publish → Play store build → AAB internal testing or APK → feedback |
| 14–24 | Fix pockets | none needed. R-1, R-2 and R-3 are owner decisions (config / native package) |
| 25 | Wrap-up | unit tests 104 / 104; offline suite 70 / 0 / 25 live only of 95; tsc and eslint clean |

**D-43 fixture results** (`/tmp/d43.json`, shots `reports-check/p39/new-app-{light,dark}[-detail].png`):

| /version answer | Result |
|---|---|
| 5.2.0 | app works, no dot ✓ |
| 5.3.0 / 5.9.0 | app works + info dot ✓ |
| 6.0.0 (Light + Dark) | "Naya app chahiye"; a report opened by address stays shut, 0 report asks ✓ |
| 4.9.0 (Light + Dark) | stop, 0 report asks ✓ |
| pipeline `owner-app/v2` (Light + Dark) | stop, 0 report asks ✓ |
| 6.0.0 with `detail` | the website's own line shown ✓ |
| "Phir se dekho" → website back on 5.2.0 | /version asked again; the report asked by address opens ✓ |
| `{}` (missing fields) / 404 | app works as today, no dot ✓ |

## Phase 43: Brand isolation for ContractPe (offline, 2026-12-16)

| # | Pocket | Result |
|---|---|---|
| 1 | Audit | BRAND.md, "Brand audit" table |
| 2 | Move hard-coded values | wordmark type, "Back to Darshan", front photos + cover, धर्म comments moved / reworded; Dharm unchanged (pixel-identical) |
| 3 | `darshan: false` mode | `app/index.tsx`: opens straight to the Welcome sheet; a remembered sign-in → quick PIN on a plain lock screen (`front-plain`); no hold, no photo |
| 4 | Brand folders | `brands/dharm/brand.ts` (art stays where app.json points), `brands/contractpe/brand.ts` + neutral "CP" placeholder art (icon, adaptive, monochrome, splash, favicon) |
| 5 | app.config.js | no BRAND → app.json exactly (unit-tested); `BRAND=contractpe` → name / slug / scheme / package / iOS id / icons / splash / favicon from the brand, and `src/brand.active.ts` → contractpe |
| 6 | release_check per brand | Dharm: Live base present, preview host absent, JS 3,344,041 B. ContractPe: same two OK (server placeholder https://sitepe.app), JS 3,337,680 B |
| 7 | Suites in both brands | Dharm: offline suite 70 / 0 / 25 live only of 95. ContractPe: `scripts/brand/contractpe.mjs` 16 / 16 (Darshan checks skipped, plain-lock checks added; Light + Dark) |
| 8 | Unit tests | `tests/unit/brand.test.ts` 4 / 4 |
| 9 | BRAND.md | how ContractPe becomes its own Emergent project from GitHub; never change list |
| 10–24 | Fix pockets | F-43-1: the ContractPe wordmark fell back to a serif (Devanagari font for Latin). It now uses the brand's `wordmark: "latin"` |
| 25 | Wrap-up | Dharm Darshan photo / keypad / Welcome, Light + Dark: 6 / 6 pixel-identical (`look/brand/before` vs `after`); unit tests 108 / 108; tsc and eslint clean |

**Leak grep (Q-430):** ContractPe web export (prod and dev) and the Android release JS have 0 × "धर्म" (also 0 as
`\u0927…`), 0 darshan photo files, 0 "Back to Darshan", 0 "com.dharm". What is left is 12 internal names
(`darshan` property, `darshan-*` testIDs, module path), none of them shown. Screens show no धर्म / deity word or image.

**Shots:** `look/brand/contractpe/welcome-{light,dark}.png`, `lock-screen-{light,dark}.png`, `home-light.png`.

## Pocket R-1: dark splash (CTO decisions on R-1 / R-2 / R-3, offline, 2026-12-16)
- **R-1:** app.json, splash keys only. The `expo-splash-screen` plugin gets
  `"dark": { "image": "./assets/images/splash-image.png", "backgroundColor": "#05060A" }`. `#05060A` is the Flux Dark
  ground (`dark.surface`, D-27); the same lamp image is used, since there is no dark variant. Name, package, version,
  icons and everything else are unchanged.
  - Config check (`expo config --type introspect`, nothing built): Dharm's `splashscreen_background` is #E3F6F7 in
    `colors` and #05060A in `colorsNight`.
  - `BRAND=contractpe`: app.config.js now also points the dark splash at the ContractPe image. Night colour #05060A,
    day #F4F6F8, package com.contractpe.app. Afterwards `src/brand.active.ts` was back on Dharm.
- **R-2:** accepted. REQ-392 reads "INTERNET + network state (no prompt)" (Phase 39 row 7, STORE.md).
- **R-3:** R8 stays off until the owner's first phone test passes (Phase 39 row 9).
- **HANDOVER.md:** the Play Store build gives an APK (install on the phone directly) and an AAB (Play Store only).

## Phase 56: guides 5.3.0 + 5.4.0 (reports, Checking, account) — live window

Website awake at the start (guide 5.4.0, later 5.4.1 — W-37): the snapshot was refreshed first (pocket 17), then each part was built and its live journey run straight away. The website went to sleep near the end (after the live journeys); the wrap-up checks ran on the snapshot / fixtures. Entry forms stay locked: the 5.3 Create `days` box and the Jaanch old-day line are only noted in MAPPING ("for entry phase").

| # | Pocket | Evidence | State |
|---|---|---|---|
| 1 | `GUIDE = "5.4.0"`; same-major tolerance kept (5.4.1 on the website → info dot only) | unit `version`, `p56`; d43 17/17 | DONE |
| 2 | `above` columns (D-45) | `src/report/above.ts`, `Rows.tsx`; unit 5; JRN-560 live | DONE |
| 3 | Checking `late` tag (D-46), India time | `LateTag.tsx`, `indiaTime`; unit; JRN-561 live | DONE |
| 4 | Company name + `closes_at` (D-50) | Home sub + rose line, Profile; JRN-566 live (Owner, Checker); `closes_at` fixture | DONE |
| 5 | `either` gate (D-48) | `EitherGate`, panel line, no request until chosen; fixture 4 checks | DONE (fixture) · JRN-564 **live pending** (W-34) |
| 6 | `empty` catalog (D-49) | Home + All Reports text + fix; JRN-565 live (challan-only Site Supervisor) | DONE |
| 7 | Jobs client (start, 3 s poll, pause / resume, 404 / failed / 423) | `src/report/jobs.ts` `Poller`; unit 6 | DONE |
| 8 | Check everything via jobs + liquid progress (D-47) | JRN-562 live: progress moved 0 → 109 / 109, no poll while hidden 10 s, resumed, 109 drawn; fixtures done / failed / 404 / 423 | DONE |
| 9 | Files via jobs for big files (D-47) | 409 / 413 / 504 / too slow → `POST /jobs/files/…` → `GET /jobs/{id}/file` → share; live (direct answer forced 413) + curl (409 before done, old id 404 after a new start) | DONE |
| 10 | Files on the new 25 + views | live: register.bills + Simple Gross Profit Excel and PDF made and shared | DONE |
| 11 | Sign out → `POST /sign-out` (D-51) | JRN-567 live (TE3200): sent, Darshan, sign-in forgotten, other session 401 at once; offline: failing call still signs out quietly | DONE |
| 12 | Account close — staff (D-52) | JRN-568 live with ONE TEST user (ask → Cancel → ask → Owner approve) | DONE |
| 13 | Account close — Owner + Staff ki maang (D-52) | JRN-569 live (TE3200, request + Cancel in the same second); approve from the Owner app (JRN-568); company code box (W-36) | DONE |
| 14 | Closed account / company 403 lines; quick PIN silent | live: quick PIN on the closed TEST user silent; fresh phone sign-in sheet shows "Aapka account band ho chuka hai (Owner ne manzoori di). …" | DONE |
| 15 | Wallet ledger rejected rows (D-53) | live + snapshot: credit / debit `null` drawn "—" | DONE |
| 16 | `/alive` 401 (D-54) | live: 2nd app at Darshan 48 s after sign-out; closed TEST user's app 32 s after approve | DONE |
| 17 | Snapshot refresh under 5.4.0 + samples as fixtures | `record.py` (FORCE + SINCE + LANES + 502 wait) for ST7301 Owner / Checker / Supervisor, WA2606, TE3200; + `/account/close`, `/account/close/requests`, `/alive`, `/version` | DONE |
| 18 | Offline fixtures + checks | `scripts/p56/p56.mjs` 49 checks | DONE |
| 19 | Live journeys JRN-560 … 569 | `scripts/verify/live56.py` (owner, checker, supervisor, api, staff, closedsheet, te3200, regress) | DONE (JRN-564 live pending) |
| 20 | Look shots Light / Dark | `look/p56/{light,dark}/`, live shots `look/p56/live/` | DONE |
| 21 | Contrast + a11y | `scripts/a11y/contrast.mjs` + account + wallet ledger: 0 flags Light / Dark on the new screens (disabled send no longer faded); late tag and progress bar have labels / values | DONE |
| 22 | Offline suite + unit + live regression | see the run line below; live spot: grid 7, Checking 12 cards (total 4,455), 5 reports open 200 with their first tile | DONE |
| 23 | release_check; STORE delete-account link; MAPPING / WORDS | STORE.md: https://sitepe.app/delete-account; MAPPING + WORDS Phase 56 | DONE |
| 24 | Website findings | W-34 … W-37 in `pending.md` | DONE |
| 25 | Wrap-up | phones `[]` ST7301 + WA2606 (live); TE3200 and the TEST user signed out with `POST /sign-out` / closed | DONE |

- Account test log (Q-561 = 0 real closes): `/tmp/p56/account-test-log.md`, copied into the report. Only "TEST APP Staff 0249" (ST7301, made for this run) was closed, by the Owner's approve, as its clean-up. TE3200 (TEST company) close was requested and cancelled in the same second; the company still opens. No close of ST7301, WA2606 or any of their Owners was asked or approved.
- POST `/sign-out` was only sent for TE3200's Owner and the closed TEST user (it ends every session of that person). ST7301 / WA2606 people were signed out in the app only (the guard kept their `/sign-out` from the website), so their website sessions were not cut.
- Run line (end of phase, offline): tsc 0 · unit 123 / 123 (12 suites) · lint = the 8 known advisories (none in Phase 56 files) · offline suite **70 PASS / 0 FAIL / 25 live-only** (of 95) · `scripts/p56/p56.mjs` 49 / 0 · d43 17 / 0 · Checking deep 74 / 0 · states (empty, version re-run) green · contrast 0 new flags Light / Dark · `release_check.sh` exit 0 (Live base present, preview host absent; Android JS 3,365,828 B, +21.8 KB for the account screen, jobs and gates).
- Checks brought to 5.4 (Check everything is a job now; app guide 5.4.0): checks folder `p37-dikhao-chooser`, `p37-live-check-everything-owner`, `p37-live-roles-supervisor`, `p38-live-version530-visual-supervisor` (newer minor = 5.5.0); `scripts/states/states.mjs` P9 (website `empty.text`) and P16 (5.5.0 dot; 6.0.0 → D-43 screen); `scripts/release/d43.mjs` (5.4.0 / 5.3.0 / 5.5.0 cases). The offline runner answers `POST /jobs/check` as a done job holding the recorded `/check`.

## Phase 25: final verification, 75 reports + दिखाओ views + Checking (live window, 2026-12-17)

The website was awake at the start (guide 5.4.1). It slept 07:44–08:08 UTC (W-41); the work went on on the snapshot and was redone live after it woke. At the end every one of the 128 rows was judged on live answers. Some answers said 5.4.2 (W-43).

| # | Pocket | Evidence | State |
|---|---|---|---|
| 1 | Snapshot refresh (5.4.1) | `record.py` FORCE + SINCE: ST7301 Owner 1,869 answers fresh, Checker 308, Supervisor 159, WA2606 46, TE3200 33 | DONE |
| 2–16 | 75 reports, R-1…R-10 | REPORTS-CHECK.md "Phase 25" (`scripts/verify/final25.py`) | DONE |
| 17–19 | 19 levels + 34 दिखाओ views | same table. Views R-1 = reached through their report's chip (`views_r1.py`, live) | DONE |
| 20 | R-9 roles | `rights_api.py` 256 asks, all right (Checker 19 in his catalog, 237 forced 403 with the line). `rights_app.py` Owner / Checker / challan-only Supervisor: Home, All Reports, Masters and plus sheet all inside their catalog | DONE |
| 21 | Checking dashboard live | CHECKING.md "Phase 25": API 33 / 33, app 5 / 5 | DONE |
| 22 | Check everything ×3 | `live25.py jobs`: 3 / 3 ended 109 / 109 in 41–47 s; no poll while hidden 10 s | DONE |
| 23 | Files on 10 reports | `live25.py files`: 20 / 20. Reports: Bills, Payments, Challans, Stock ledger, Salary, Loan & Interest, Net Profit, Cost Analysis, Expense by site (view), FD ledger (view). Big-file route 2 / 2 after **F-25-2**. API side: 144 / 144 catalog files | DONE |
| 24 | SIGN-OFF.md | owner summary in Hinglish | DONE |
| 25 | Wrap-up | phones `[]` ST7301 / WA2606 / TE3200; no `POST /sign-out` sent (it would end the owner's own website sessions) | DONE |

**Totals (live), by R-line (PASS / N/A, 128 rows):**

| R-line | PASS | N/A | Notes |
|---|---|---|---|
| R-1 | 128 | — | |
| R-2 | 128 | — | 616,858 values, 0 differ; 58,479 rows drawn |
| R-3 | 128 | — | |
| R-4 | 123 | 5 | 681 filter asks |
| R-5 | 31 | 97 | 57 level asks |
| R-6 | 73 | 55 | 264 next pages API side, plus scroll paging in the app |
| R-7 | 128 | — | |
| R-8 | 72 | 56 | |
| R-9 | 128 | — | |
| R-10 | 106 | 22 | N/A = nothing to compare |

0 FAIL on every line.

**Phase 21–23 spot (live):**
- **Separation:** 466 cross-company asks, 0 leaks.
- **Parity:** drill 21 / 24 match, 3 differ on the website (W-32 still open); 185 view labels, 165 equal.

**Fixes:**
- **F-25-1** (`src/report/useReport.ts`): a page that does not move forward is not appended. The table stops with "Website ne aage ki rows nahi bheji: N of T dikh rahi hain." Salary Register's second table had repeated 100 rows ×20 (W-38).
- **F-25-2** (`src/report/fileRuns.ts`, `Footer.tsx`): an Excel / PDF run lives outside its button. On a long report the footer is redrawn while rows keep paging; before, that stopped the background job (Payments PDF never shared).
- **F-25-3** (`src/home/CheckingStrip.tsx`): while `/checking?limit=1` is on its way, the Home strip is drawn only for someone whose catalog has Checking. The challan-only Site Supervisor briefly saw an empty "Checking me baaki" strip until the website's 403 came; the full offline suite caught it once under load (`p26-roles-via-sheet`). `scripts/verify/strip25.py` (6 s slow count): Supervisor 0 strips, Owner / Checker the strip, then 4,455 / 4,454.
- Unit tests: `tests/unit/p25.test.ts`.

**Test-side updates:**
- Harness `row_strings` follows D-45 `above` (wallet-ledger) and `grow` follows F-25-1.
- `rights_app.py` ignores `masters-none-line`.
- `views_r1.py`: a view with a gate counts as reached; snapshot results are marked S.
- Offline runner: the 17 Phase 24 web-sync checks are `live-only`.

**Findings:** W-38 … W-43, plus updates to W-32 and W-35 (`pending.md`).
- **Run line (end of phase):**
  - tsc 0.
  - Unit tests 127 / 127 (13 suites).
  - Offline suite **70 PASS / 0 FAIL / 42 live-only** (of 112). The 25 known live-only checks are joined by the 17 Phase 24 web-sync checks.
  - `release_check` EXIT 0: Live base present, preview host absent; Android bundle 3,366,772 bytes.
  - `expo lint`: the 8 known errors (master form / index, older files), none in Phase 25 files.
  - phones `[]` for ST7301, WA2606 and TE3200 (read at the end).

## Phase 57: the next 30 reports (guide 5.5.0), 2026-12-17

The preview answered guide **5.5.0** from the first catalog read: the 30 were already listed. So the work went straight from recordings to a **live** R-1…R-10 run, plus the offline pockets on the recordings. The app's guide is now 5.5.0 (`GUIDE`); 5.6.0 is the "newer minor" in the tests.

| # | Pocket | Evidence | State |
|---|---|---|---|
| 1 | Recordings | `scripts/verify/batch30.py` → `.snapshot/batch30/` (outside git): Owner 154 answers (30 + 8 roop: default, Party Transactions 400 / `party_types` / `parties`, `/check`, 2 next pages per paged table, lists), Checker 39, Supervisor 39, catalog 5.5.0; guide 5.5.0 zip from `/api/owner-app-links/guide` → `.snapshot/guide/5.5.0/` | DONE |
| 2 | Block-kind inventory | `scripts/verify/inventory30.py` → `.snapshot/batch30/inventory.json`: 202 blocks (table 100, note 62, tiles 40); kinds money2 / count / text / date; no chart, no `above`, no tile open; 96 paged tables (91 with `table`). Nothing the renderer does not know, except one undocumented open (path-only `_open`, W-44) | DONE |
| 3–8 | Renderer pockets | D-57a `box` heading (Home); D-57b direct 409 line; D-57c All Reports lists the naye groups; F-57-3 path-only `_open` = plain row | DONE |
| 9 | Offline render of the 38 | harness `VERIFY_SNAPSHOT=1` + Q-570 scan (no raw JSON / NaN / undefined / null / [object Object]); Light shots `reports-check/<id>.png` | see READY-30.md |
| 10 | Values | live: 216,143 values, **0 differ** (REPORTS-CHECK.md "Phase 57") | DONE |
| 11 | `either` rehearsal | real data, live: Quick story + Naye line → panel → Supplier → `party_types=supplier` 200 → 6,819 values equal; offline `p57 either` | DONE |
| 12 | Naye with 30 lines | `p57 naye30` (Light / Dark): 30 lines, 6 groups, one "Aur kaam ki reports" heading, every line ≥ 44 px, a labelled button; last line opens | DONE |
| 13 | Search 75 + 30 | `p57 search`: all 30 found by name; Home redraw (Profile → Home) 190 ms | DONE |
| 14 | Check everything 105+ | live 3 / 3: 147 / 147 in 43–50 s; offline fixture 111 / 143 on one line | DONE |
| 15 | Files | live app 8 / 8 (Roznamcha, Stock Movement, Credit Analysis, PC Summary roop); API 74 / 76 + Audit Trail 409 by design; offline 409 → the line, no job | DONE |
| 16 | Harness config | `scripts/verify/batch30.json` | DONE |
| 17 | tsc / unit / offline suite | see the run line below | DONE |
| 18 | Findings | W-44 … W-46 in `pending.md` + a note in `website-batch-30.md` | DONE |
| 19–24 | Fixes | F-57-1 not-listed address; F-57-2 report waits for the catalog; F-57-3 path-only open; F-57-4 either panel on a real tap | DONE |
| 25 | READY-30.md | | DONE |

**Phase 57 final checks (17 Dec 2026):** TSC clean · unit 14 suites / 129 tests · offline suite 70 pass / 0 fail (42 live-only) after updating 3 checks to the new D-33 address rule (F-57-1) and 5.5 catalog (Loan & Interest etc. are now listed) · p57 26/26 · d43 green with GUIDE 5.5.0 · live: 38 rows, 216,143 values, 0 differ, 0 R-line FAIL · offline render 38/38 clean, 188,079 values, 0 differ · Check everything live 147/147 ×3 · phones: no link call this phase; live re-read pending (website asleep 19:58 UTC).

## Phase 58: elegance pass (look only), 2026-12-18

Mode S (snapshot answers, offline runner; the website was not used). Light + Dark, 360 / 390. LOOK ONLY: no words, figures,
order, rights, requests or flows changed; every testID kept (new ones only for new things: `report-files-pill`,
`files-sheet*`, `report-sticky-head`, `report-tagline-more`). Lists and Checking cards stay calm (no lens / rim added).

| # | Pocket | What changed | Files | Status |
|---|---|---|---|---|
| 1 | Type scale (D-55) | Display 28/34 · Title 20/26 (−0.2) · Heading 16/22 semibold · Body 15/21 · Caption 12.5/17 · Micro 11/14; old names mapped (card → Heading, label → Body medium, small / caption → Caption, number → Display); largest step +2 px (Body / label 13 → 15), checked at 360 and 200 % | `src/ui/Txt.tsx` | DONE |
| 2 | Tabular numbers (D-56) | tabular figures on every Txt (kept); a leading "₹" (after a minus) in the regular weight inside the same string; table amounts right-aligned (kept) | `src/ui/Txt.tsx`, `tests/unit/p58.test.ts` | DONE |
| 3 | Spacing (D-57) | `space.xlg` 20, `space.section` 24; `gutter` 16 / 20 (≥ 390 wide) for every screen's sides; Home sections 24 apart | `src/theme.ts`, `src/ui/Frame.tsx`, `src/report/ReportBody.tsx`, `src/report/ReportScreen.tsx`, `src/report/Dikhao.tsx`, `src/home/Stories.tsx`, `src/home/Books.tsx`, `src/Hub.tsx`, `src/ui/NewAppNeeded.tsx`, `app/(shell)/all-reports.tsx`, `app/(shell)/(tabs)/checking.tsx`, `app/(shell)/(tabs)/home.tsx`, `app/(shell)/master/[key]/{index,form,banks}.tsx` | DONE |
| 4 | Home header + section labels (D-58) | wordmark at Display 28; person · company Caption semibold over the date Caption; `SectionLabel` = small-caps Caption + hairline (Books, Other books) | `src/ui/Frame.tsx`, `src/ui/SectionLabel.tsx`, `src/ui/Txt.tsx` (`caps`), `src/home/Books.tsx` | DONE |
| 5 | Naye rhythm | groups 16 apart, box headings ("Aur kaam ki reports") Heading, group names `SectionLabel`, Important cards 96 high | `src/home/Naye.tsx` | DONE |
| 6 | Story covers | cover title Display with a soft ground halo over the art, count Caption; rings 8 apart | `src/stories/StoryPage.tsx`, `src/ui/StoryRing.tsx`, `src/home/Stories.tsx` | DONE |
| 7 | Report title bar + about | title bar Title (kept) + period Caption; the about line Caption, folded to 2 lines only when it is taller, "aur" opens the rest | `src/report/ReportBody.tsx` (`About`) | DONE |
| 7b | Files in the title bar | "Files" pill (44 high) in the report title bar → sheet with the same FileButtons (same `fileAsk` address, same `runFile` / job path and lines); footer buttons kept; shown only when the catalog lists excel / pdf | `src/report/FilesPill.tsx`, `src/report/fileAsk.ts`, `src/report/Footer.tsx`, `app/(shell)/report/[id].tsx`, `scripts/look/files7b.mjs` | DONE |
| 8 | Tables (D-59) | the table on top keeps its name + count pinned under the title bar on a frosted pane (draw only, taps pass through); zebra 2 %; rows ≥ 44; first column semibold (kept); totals under a top hairline; right-edge fade on wider chip / file rows; table head wraps at large fonts | `src/report/ReportBody.tsx`, `src/report/Rows.tsx`, `src/ui/HScroll.tsx`, `src/theme.ts` (`zebra`, `frost`) | DONE |
| 9 | Tiles / headline | tiles 14 inside, value 18/24 tabular −0.2; headline gap 4 | `src/report/Tiles.tsx`, `src/report/Simple.tsx` | DONE |
| 10 | Filter sheet | rows 12 apart, 14 inside, inputs Body 15 | `src/filters/FilterPanel.tsx` | DONE |
| 11 | Checking list (calm) | typography only: search input Body; tab / segment words Caption (semibold when chosen) | `app/(shell)/(tabs)/checking.tsx`, `src/ui/Bubble.tsx` | DONE |
| 12 | Entry sheet | decision note Body; icon strokes D-62 | `src/checking/DecisionBar.tsx`, `src/checking/EntryCard.tsx` | DONE |
| 13 | Masters list + forms | field labels Caption (onSurfaceSecondary), 6 to the box; Naya jodo label semibold Body | `src/masters/MasterField.tsx`, `app/(shell)/master/[key]/index.tsx` | DONE |
| 14 | Settings + Account | section words as `SectionLabel` | `app/(shell)/profile.tsx`, `app/(shell)/account.tsx` | DONE |
| 15 | Welcome + lock | sign-in labels Caption; keypad chevron 24 | `src/auth/Field.tsx`, `src/Keypad.tsx` | DONE |
| 16 | Skeletons (D-60) | report: about line, 2 rows of tiles, table name, 3 rows; Home: the grid's tiles | `src/report/ReportBody.tsx`, `app/(shell)/(tabs)/home.tsx` | DONE |
| 17 | Empty / error set (D-61) | one line-art set: Dharm lotus (empty) + diya (error), ContractPe neutral shapes (`BRAND.art`); line = Title, fix = Body, action pill as before; 2.0 KB source | `src/ui/Illustration.tsx`, `src/ui/Empty.tsx`, `src/ui/Problem.tsx`, `brands/{dharm,contractpe}/brand.ts` | DONE |
| 18 | Icon strokes (D-62) | every icon stroke 1.75 (`src/icons.ts` wraps each icon file; heavier overrides removed); tab / back / plus / strip chevron 24; inactive tab icons 60 % | `src/icons.ts`, `src/ui/BottomBar.tsx`, `src/ui/Frame.tsx`, `src/ui/PlusBubble.tsx`, `src/ui/ToneBubble.tsx`, `src/home/CheckingStrip.tsx`, `app/(shell)/story/[key].tsx`, `src/filters/MultiPicker.tsx`, `app/(shell)/book/make.tsx`, `src/checking/{LateTag,EntryCard,DecisionBar}.tsx`, `src/Keypad.tsx` | DONE |
| 19 | Dark pass | Dark tokens for zebra / frost / inactive; every look/v5 screen shot in Dark; contrast sweep Dark | `src/theme.ts` | DONE |
| 20 | 200 % font | audit at 360 × 2.0 (Light + Dark): clipped text 0; overlaps 8 → 5 (Light); fixes F-58-3 / F-58-4 / F-58-6 | `src/ui/BottomBar.tsx`, `src/report/Rows.tsx`, `src/report/ReportBody.tsx`, `src/ui/Frame.tsx`, `scripts/a11y/audit.mjs` | DONE |
| 21 | Contrast ≥ 4.5 | 20 screens × Light / Dark, 461 texts each, 0 below 4.5:1; fixes F-58-2 / F-58-5 | `src/theme.ts` (`inactive`), `src/ui/Bubble.tsx`, `src/ui/BottomBar.tsx`, `app/(shell)/book/make.tsx`, `scripts/a11y/contrast.mjs` | DONE |
| 22 | look/v5 | 16 screens + 2 extras × Light / Dark, before + after, `look/v5/index.md`; 7b and sticky-head shots | `scripts/look/v5.mjs`, `look/v5/` | DONE |
| 23 | Suite + size | see the run line below | — | DONE |
| 24 | Fix pockets | F-58-1 … F-58-6 below | — | DONE |
| 25 | Wrap-up | this section, MAPPING rows, PHONE-TEST §G, memory | — | DONE |

Fix pockets:
- F-58-1: the illustration's native-only a11y props reached the DOM on web (React warning toast) → removed (decorative SVG, no text).
- F-58-2: Dark "Prepare book" before a book is chosen: ink on the bare (unfilled) button measured 1.34:1 → the screen's own text colour until the fill shows.
- F-58-3: at 200 % the "aur" under a folded about line overlapped its last line → "aur" starts under the line, its 44-high tap area hangs below.
- F-58-4: at 200 % the bottom bar labels ran into each other ("Payment × Checking") → each label shrinks to its tab on one line.
- F-58-5: inactive tab / segment words (muted on glass, 2.4–3.0:1) → token `inactive` (#33505F Light, unchanged in Dark).
- F-58-7: at Body size the Checking search input's own width squeezed its search icon to nothing (the master list's
  search icon was already squeezed before this phase) → the inputs take `minWidth: 0` (Checking, master list, All reports).
- F-58-6: at 200 % Body-size tab / segment words overflowed their 36-high pills onto the Checking title, and a screen's sub line pushed past its 64-high bar → tab words at Caption, a screen's sub line at Micro size (11 / 14).

Measuring notes (test-side): `scripts/a11y/contrast.mjs` now samples only the on-screen part of a text box (outside the
screen `getImageData` returns transparent black: the old 1.33:1 cases), skips a text more than half off the screen (scroll
content cut by the edge), ignores glyph pixels when finding the background, and prints each screen's minimum.
`scripts/a11y/audit.mjs` counts a self-clipping text (line clamp) only inside its own box, and adds the long report, the
Files sheet, a tiles report and the account screen. Left as by design: rows scrolling under the floating "Naya jodo" button
(master list) and the grid passing under the bottom bar badge (Home).

**Phase 58 run line (2026-12-18, offline):** tsc 0 · unit 135 / 135 (15 suites; +`p58.test.ts` 6) · lint: the 7 known
React-compiler advisories in `master/[key]/{form,index}.tsx` and `Frame.tsx` (none new; new files clean) · offline suite
**70 PASS / 0 FAIL / 42 live-only / 3 needs-website** (of 115) after each pocket batch (1–18, 19–21, F-58-6, F-58-7) ·
`scripts/look/files7b.mjs` 12 / 0 · contrast 20 screens × 462 texts, 0 below 4.5:1, minimum **4.68 Light** (Checking card
"UNCHECKED") / **4.74 Dark** (Home checking types) · 200 % at 360: clipped 0 (Light + Dark), overlaps 8 → 5 Light (5 Dark;
the 5 are the floating "Naya jodo" button over rows and the grid under the bar badge) · 100 % at 360: clipped 0, overlaps 0 ·
release JS 3,367,943 → 3,377,124 B (**+9,181 B ≈ +9.0 KB**, ≤ 40 KB must / ≤ 20 KB plan), assets 3,879,480 B unchanged ·
live tidy-up: WA2606 and TE3200 `GET /api/owner-app-links` → phones `[]` (read only, nothing unlinked).

## Phase 59: motion & transitions (look + motion only), 2026-12-18

Mode S (snapshot answers, offline runner; the website was not used). No request, flow, order, word or figure changed;
every testID kept. Reanimated on the UI thread (native); reduce-motion = instant; Android 9–11 (`LITE`) = fades only.

| # | Pocket | What | Files | Status |
|---|---|---|---|---|
| 1 | Motion tokens (D-63) | spring A 18/220, spring B 22/180, fade 180 ms ease-out, max 280, stagger 20, press 0.98, `LITE` | `src/theme.ts`, `src/motion.tsx` | DONE |
| 2 | Screen push / pop (D-64) | router's own animation: Android + web `fade` 220 ms + the Frame's 24 px slide-in (`useEnter`), Back = mirrored fade; iOS native push kept; reduce-motion `none` | `app/(shell)/_layout.tsx`, `src/ui/Frame.tsx`, `src/motion.tsx` | DONE (simpler, see below) |
| 3 | Open morph (D-65) + fallback | tile / line / card title measured at press-in, confirmed on press, flies into the title bar (260 ms); else the slide | `src/ui/Morph.tsx`, `src/home/Grid.tsx`, `src/home/Naye.tsx`, `src/ui/Frame.tsx` | DONE |
| 4 | List stagger (D-66) | first 8 items, 20 ms apart, first paint only | `src/motion.tsx` (`Stagger`), `src/home/Grid.tsx`, `app/(shell)/all-reports.tsx`, `app/(shell)/(tabs)/checking.tsx` | DONE |
| 5 | Sheets drag (D-68) | spring B rise, follows the finger, rubber band up ≤ 24 px, scrim fades with the drag — one `Sheet` for plus, filter, files, entry, picker, … | `src/ui/Sheet.tsx` | DONE |
| 6 | Press feedback (D-70) | scale 0.98 + light sheen on glowing cards / Naye lines; table rows `flat` | `src/ui/Press.tsx`, `src/report/Rows.tsx`, `src/home/Naye.tsx` | DONE |
| 7 | Story open from ring | grows from the tapped ring (260 ms); close = the router's fade | `src/ui/StoryRing.tsx`, `src/ui/Morph.tsx`, `app/(shell)/story/[key].tsx` | DONE (close kept simpler) |
| 8 | Tab crossfade | 140 ms (`transitionSpec`), reduce-motion none | `app/(shell)/(tabs)/_layout.tsx` | DONE |
| 9 | Skeleton → content | 0.4 → 1 opacity, 180 ms (shapes already match, D-60) | `src/report/ReportBody.tsx` | DONE |
| 10 | Toast | slides up in 180 ms, down out 150 ms | `src/ui/Toast.tsx` | DONE |
| 11 | दिखाओ chip change | the new view's body fades in (180 ms) | `src/report/ReportBody.tsx` | DONE |
| 12 | Check everything progress | the fill glides on spring B between polls; count words never animate (D-67); reduce-motion instant | `src/books/LiquidProgress.tsx` | DONE |
| 13 | Welcome tab change | the chosen form fades in | `src/auth/Welcome.tsx` | DONE |
| 14 | Theme switch crossfade | the old ground fades over the new theme (200 ms), taps pass | `src/ui/ThemeFade.tsx`, `app/_layout.tsx` | DONE |
| 15 | Reduce-motion pass | every new motion checks it (router `none`, no morph / stagger / zoom / pane, sheets in place, fill set) | all of the above, `scripts/look/input59.mjs` | DONE |
| 16 | Low-end pass | `LITE`: slide → fade; no morph, stagger, sheen, zoom | `src/theme.ts`, `src/motion.tsx`, `src/ui/Press.tsx`, story | DONE |
| 17 | fps (web perf) | `scripts/look/fps59.mjs` (see the run line) | `scripts/look/fps59.mjs` | DONE |
| 18 | Input never blocked | double tap = one screen (`useOpenOnce`), taps during push / sheet rise land | `src/openOnce.ts`, `scripts/look/input59.mjs` | DONE |
| 19 | Back during transition | Back mid-push → Home, pushed screen gone, opens again | `scripts/look/input59.mjs` | DONE |
| 20 | Suite + unit | see the run line | `tests/unit/p59.test.ts` | DONE |
| 21 | Size | see the run line | — | DONE |
| 22 | look/v6 | frames at 0/60/120/200/300/500 ms + a strip per motion, Light + Dark | `scripts/look/v6.mjs`, `look/v6/` | DONE |
| 23–24 | Fix pockets | F-59-1, F-59-2, F-59-3 below | — | DONE |
| 25 | Wrap-up | this section, MAPPING rows, memory | — | DONE |

Fix pockets:
- F-59-1: a layout-animation (`entering`) stagger on Home broke Home's layout after Back on web (a screen the router hides
  and shows again) → every new motion is a plain animated style played once on mount (`useEnter`, `Stagger`).
- F-59-2: an animated style that returned `{}` when done left the last frame's opacity (≈ 0.98) on web: whole screens were
  faintly see-through (dark Settings "Sign out" measured 4.21:1 / 3.69:1 in p28-chips-calm-contrast) → the full style always.
- F-59-3: a double tap on a Home tile opened the report twice (pre-existing) → a second push of the same address within
  500 ms is dropped (any other address opens as before: p38-live-naye-section-story).

Kept simpler, and why:
- Push / pop: the router's own fade (Android + web) under a 24 px slide-in; Back is the mirrored fade, not a 24 px slide out —
  a JS exit hook on pop would sit in the Back path (gesture, hardware Back, keptPlace scroll restore). iOS keeps its native
  push so the edge-swipe Back stays exactly as tested.
- Story close: the router's fade, not a zoom back into the ring (same reason: close runs through `router.back()`).
- Theme crossfade: a fade of the old ground over the new theme (no screenshot of the old theme is possible in RN).
- F-59-4: the theme pane started fading in the same frame as the app-wide re-render, so it was gone before it was drawn
  (pane at 0.016 opacity after 20 ms) → the fade starts one frame after the pane is drawn (1 → 0.43 → 0.07 → 0 over 300 ms).
- F-59-5: Frame's pull-to-refresh reset was a setState inside an effect (React Compiler lint) → reset while rendering when
  `busy` changes (same behaviour).
- Web on-device numbers are JS-thread numbers: on web Reanimated has no UI thread, and this is the dev bundle, so the
  screen mount shares the thread with the motion. Native runs the same styles on the UI thread. A human phone check
  (Android 9 phone + a recent iPhone) is still needed for Q-590 on hardware.

Frame rate (scripts/look/fps59.mjs, Chromium, 390×844, median of 3; "window" = 400 ms after the tap incl. the mount,
"motion" = only frames while the moving screen is between 0 and 1 opacity):

| Motion | 1× window fps / worst | 1× motion fps / worst | 4× window fps / worst | 4× motion |
|---|---|---|---|---|
| Push (All reports) | 32.5 / 133 ms | 60 / 17 ms | 15 / 293 ms | done in < 2 frames |
| Tile → title morph (report) | 50 / 50 ms | 40 / 83 ms | 15 / 295 ms | done in < 2 frames |
| Sheet drag (filter) | 60 / 17 ms | 60 | 60 / 17 ms | 60 |
| Story open (zoom) | 50 / 83 ms | n/a | 17.5 / 277 ms | n/a |

Release size: 3,387,024 B vs 3,377,124 B at end of Phase 58 → +9,900 B (≤ 20 KB).
Look: `look/v6/` (12 strips × 6 frames, Light and Dark: push+morph, back, sheet open, sheet drag, story open, theme switch).

## Phase 60: finishing pockets (offline, snapshot answers), 2026-12-19

No word, figure, flow or right changed; every testID kept (two new: `morph-ghost`; `theme-fade` was added and went
away with the pane in pocket 3). Offline suite 74 pass / 0 fail (42 live-only, 3 needs-website, 119 checks), unit
138 / 138 (16 suites), tsc clean, every touched file lint-clean. Release JS 3,386,515 B vs 3,387,024 B → **−509 B**.

| # | Pocket | Result | Files |
|---|---|---|---|
| 1 | Morph / open smoothness | the report body waits for the title to land (`Flying` context); the ghost starts one frame after it is drawn | `src/ui/Morph.tsx`, `src/ui/Frame.tsx`, `src/report/ReportScreen.tsx`, `scripts/look/fps59.mjs` (+ flight, request time), `scripts/look/req60.mjs` |
| 2 | Welcome + lock contrast | 3 lows fixed (tokens / a resting ripple); min now 5.61:1 Light and Dark | `src/Keypad.tsx`, `src/auth/Field.tsx`, `scripts/a11y/contrast.mjs --door` |
| 3 | Theme-switch frames | 0 in-between figures; the crossfade pane made text unreadable → instant switch | `app/_layout.tsx` (`src/ui/ThemeFade.tsx` removed), `scripts/look/theme60.mjs` |
| 4 | Deep-link note + tester check | documented in MAPPING.md (cold start → Darshan → PIN → Home); `p59-nav-safety` in-app + not-listed step: PASS | `MAPPING.md`, `/app/.emergent/scripts/checks/p59-nav-safety.mjs` |
| 5 | Safe lint debt | 3 fixed (form ×2, index memo), 2 left with reasons | `src/masters/held.ts`, `app/(shell)/master/[key]/form.tsx`, `app/(shell)/master/[key]/index.tsx`, `scripts/checking/masters60.mjs` |

### 1. Open smoothness (fps59, Chromium dev bundle, 390×844, median of 3)

"flight" = frames while the flying title (`morph-ghost`) is drawn; "window" = 400 ms after the tap; "motion" = frames
while anything in the report screen (root + 2 levels) is between 0 and 1 opacity — this includes the skeleton's
pulse, so it also counts the body's mount right after the landing.

| Tile → title | before (Phase 59 code) | after |
|---|---|---|
| normal · flight | 60 fps (worst 17 ms), single runs down to 47 when the body mounted mid-flight | **60 fps (worst 17 ms)** |
| normal · window | 50 fps (worst 50 ms) | **52.5–55 fps (worst 33–50 ms)** |
| normal · motion | 40 fps (worst 83 ms) | 43 fps (worst 100 ms) — the body mount after landing, see below |
| CPU 4× · flight | 40 fps (worst 33 ms) | **48–51 fps (worst 33 ms)** |
| CPU 4× · window | 15 fps (worst 295 ms) | 17.5–25 fps (worst 229–283 ms) |

Timeline (trace, normal): tap → screen in the DOM at ~70 ms → request leaves at ~105 ms → answer at ~370 ms; the ghost
flies ~170 → ~455 ms at 60 fps; the body mounts at ~470 ms (before: at ~400 ms, inside the flight: the 50–83 ms frames).
Goal ≥ 50 fps normal: met for the flight and the 400 ms window. The "motion" figure stays at 43 because it is
held open by the skeleton pulse until the body mounts (one 50–100 ms dev-bundle frame for register.payments); that frame
is now after the flight. Making the body mount itself cheaper (chunked rows) would be a renderer change, not done.

Request timing unchanged (`scripts/look/req60.mjs`, page clock / resource timing, 8 opens per rate, median; "before" =
the same build with the gate and the one-frame defer switched off):

| | tap → request | screen first frame → request | requests per open |
|---|---|---|---|
| normal, before | 103 ms | 35 ms | 1 |
| normal, after | 104 ms | 36 ms | 1 |
| CPU 4×, before | 338 ms | 217 ms | 1 |
| CPU 4×, after | 343 ms | 216 ms | 1 |

The request still leaves from `useReport` in `Loaded` on mount (the same effect); only `ReportBody` waits.

### 2. Welcome sheet + lock screen contrast (`node scripts/a11y/contrast.mjs --door [--dark]`)

New `--door` mode: signed out, Welcome (Sign in / New company / Join company), link-code keypad, PIN lock (empty and
2 digits typed); the background is read from a shot with all text hidden.

| Before (same sampler) | Light | Dark |
|---|---|---|
| keypad digits (lock + link code, 10 of 10 keys) | 1.57–2.9:1 (needs 3, large) | 1.57–2.9:1 (the photo, same in both) |
| Sign in / Send request (not ready yet) | 3.29:1 | 2.26:1 |

Fixes (tokens only): key glass white 14 % → navy `rgba(10,22,38,0.46)`, its highlight gradient 30→6 % → 10→0 %; the
press ripple now rests spent (`wave` starts at 1 — at 0 it left a 45 % white disc behind every digit, which was most of
the low reading); a not-ready send pill dims to 85 % (was 55 %). After: **min 5.61:1** in both Light and Dark (keypad digit "2");
Welcome min 6.19:1 Light ("Same company code…" line) / 6.00:1 Dark ("Send request") — nothing under 4.5.

### 3. Theme-switch frames (`node scripts/look/theme60.mjs`, 30 ms in-page sampling, Home / a report / Settings, both ways)

- Figures: 7 (Home), 46 (register.payments), 4 (Settings) on screen; **0 in-between values** in every sample, with
  and without the pane.
- Readability with the Phase 59 crossfade: the pane of the old ground starts at opacity 1 over the new theme, so for
  the first ~60–100 ms every text is at ~1:1; the highest pane opacity that keeps every text ≥ 4.5:1 is 0.02–0.20
  (muted lines sit at 4.7–5.0:1). A crossfade that keeps text readable is not possible this way → **the switch is
  now instant** (as reduce-motion already was): worst text 4.74:1 (Dark Home "Checking me baaki") … 7.29:1 at every
  sample. Frames: `look/v6/theme60-*.png`; `look/v6/strip-theme-switch-*.png` re-recorded.

### 4. Deep links — see MAPPING.md "Deep links on a cold start". Not changed (security rule): a fresh load of
`/report/<id>` → `/` Darshan → PIN → **Home**. `p59-nav-safety`: deep link now via in-app navigation + the not-listed
id ("Yeh report abhi aapki list me nahi hai") → PASS (`NAV … deeplink ok; not-listed ok`).

### 5. Lint debt

Fixed (behaviour-neutral by construction):
- `form.tsx` 112, 118 "value cannot be modified": `held.stale = true` → `markStale()` (the same assignment, in
  `src/masters/held.ts`).
- `index.tsx` 98 memo skipped: `held.stale` read+clear → `takeStale()` (same read, same clear), `held.row = open` →
  `holdRow(open)`, and the focus callback lists its state setters (React keeps setters identical, so it is the same
  callback).
- Proof: `scripts/checking/masters60.mjs` 5 / 5 (change form opens with the row; refused save keeps the form; 409 →
  line, Back → list read again 1 → 2; good save → toast + list read again 2 → 3; plain Back → not read again 3 → 3).
  The suite's own masters checks are live-only (they need the website).
Left:
- `index.tsx` 79 (setState in effect): the busy flag is set in the same effect that sends the list request and owns its
  `live` cleanup; moving it changes which frame shows the spinner and the race guard.
- `EntrySheet.tsx` 46 (setState in effect): `open()` sets state only after its awaited request; any restructure moves
  when the open request leaves.
- Not app code: `scripts/cmd-guard/vendor/wildcard-match.js` (vendored), `scripts/p56/p56.mjs` (`Buffer` global).

## Phase 41 brief: Play Console pack (offline, test-side and docs only), 2026-12-19

No app behaviour changed (no file under src/ or app/ touched; `src/brand.active.ts` written back to धर्म after the
ContractPe web export). Nothing built for release, uploaded or published.

| # | Pocket | Result | Files |
|---|---|---|---|
| 1 | Demo company `fixture` | 21 recorded ST7301 Owner answers → `.snapshot/demo/owner/` (gitignored), 455 names via one mapping, test tags swapped, 0 phones found to scramble, figures identical | `scripts/store/demo-fixture.mjs`, `.snapshot/demo/mapping.json` |
| 2 | Store screenshots 1080×1920 | 10 per brand (8 Light + Home / Register Dark) from production web exports through the offline answers; old test-company shots moved to `store/old/` | `scripts/store/shots.mjs`, `store/contractpe/`, `store/dharm/`, `store/old/` |
| 3 | Feature graphic 1024×500 + icon 512 | silk ground, lens chips, wordmark, the brand's own Home shot; no deity | `scripts/store/graphics.mjs`, `store/*/feature-graphic.png`, `store/*/icon-512.png` |
| 4 | Listing text | EN + Hinglish, Business, Data safety, content rating, privacy draft | `STORE.md` (old one → `store/old/STORE-phase39.md`), `PRIVACY.md` |
| 5 | Owner checklist | Hinglish steps for धर्म internal testing | `PLAY-CHECKLIST.md` |
| 6 | Leak check | 0 leaks in 20 shots, 0 deity images in the ContractPe set | `store/*/leak-check.json`, `STORE.md` "Leak check" |

## Phase 61 — adapt to guide 5.5.1 (LIVE window, 2026-12-18)
1. Guide ZIP fetched with the ST7301 Owner token → `.snapshot/guide/5.5.1/` (gitignored); `18-CHANGES-5.5.md §6` read. Snapshot refreshed (`scripts/verify/rec61.py`): version, catalog ×3 roles, 13 Full Reports, Category Kharch — all guide 5.5.1. `/home` is 404 live, and it was 404 in the older recordings too.
2. W-44 Category Kharch rows: these open `/entry` (Daily Kharch, and a reversal → the original entry) or `wallet-ledger` filtered to the wallet and day. Rows that only have a website page, or point to a report the catalog does not list, stay non-tappable (Rows.tsx `drillable` + a catalog check). Live: WA2606 — EXP00039 opens the entry, REV00040 opens original EXP00039, a Wallet Spend line opens "Wallet ledger · WK Staff Wallet" for that day. p57 `pathOnly` now uses a labelled fixture: 4/4.
3. W-47: the chips use the website names, and the roop shows the caption `<report> ka roop` (`dikhao-form-of`) from `form_of`. live61: 4/4.
4. 13 Full Reports: the panels list exactly the catalog's filters, D-31 drops keys the target view does not have, and no stale chips show. live61 24/24 overall.
5. `GUIDE = "5.5.1"`; Settings shows "Guide 5.5.1 · owner-app/v1".
6. Harness R-1…R-10 as Owner: 18 ids (Category Kharch, the 13, and the 4 roop), **0 values differ**. The R-1 "FAIL" on the roop is the harness looking for them in stories, but by design you reach them through the chip. R-6 credit-analysis had one website 500 that was 200 on re-ask. R-8 document-aging timed out in the harness, but a probe downloads the xlsx fine (242 KB). R-9: Checker and Supervisor have none of the 18, all 403, and the UI shows "not in your access". Check everything ×1 (Owner): 147/147 done, 0 mismatches.
7. Saved live checks: 7/7 pass. `p37-live-dikhao-carry-check` now reads the file buttons from the catalog's `files`. Offline suite 74/0, p57 29/29, units 138/138, TSC 0.
8. Findings W-48…W-51 are in `/app/memory/product/pending.md`. W-51: the preview now answers **5.6.0**.
Phones (07:35): ST7301 `[]`, WA2606 `[]`, TE3200 `[]`.

### Phase 61b — Site-box correction (LIVE, 2026-12-18)
- `/version` (Owner, Checker and Supervisor; 07:36 and 08:07) answers **5.6.0**. The guide ZIP was 503 at 07:36 and 200 at 07:54, as `dharm-app-guide-5.6.0`. It is saved in `.snapshot/guide/5.6.0/`, and the same ZIP is in `5.5.1b/`, because the server only serves the current guide. `GUIDE` stays 5.5.1.
- The corrected §6 matches the website's message. The catalog snapshot is refreshed for all three roles. Compared with the Phase 61 catalog, the only changes are Site added back to 10 Full Reports, a new top-level `pinned` (5.6 §3) and `guide_version`.
- live61b: 34/34. The panel equals the catalog for all 29 Full Reports. D-31: Site Performance (site + From/To) → Project Overview asks only `site`, and back again asks only `site`.
- values61b: 7 + 5 reports × (one site, all sites) = **28,933 values, 0 differ**. bank-reconciliation hit one website 502 and was 200 on re-ask.
- live61 expectations now use the website's corrected list (test-side): 24/24. Offline 74/0, p57 29/29, units 138/138, TSC 0. Phones `[]` ×3 at 08:07.

## Phase 62 — guide 5.6.0 (LIVE, 2026-12-18)
1. `GUIDE = "5.6.0"`. Settings shows "Guide 5.6.0 · owner-app/v1" and no newer-guide dot (live and offline).
2. Multi-site: `query()` keeps the comma plain, so the panel's Site picker sends `site=a,b`.
   - Live, Site Performance with S1 Site + Lock Test Site: total sites 2; chip "Sites: S1 Site, Lock Test Site"; values = the website's (54/0).
   - D-31 carries `site=a,b` to Project Overview (20/0).
   - A one-site link asks `site=a` as before (33/0). The drill-down from Current Status with one site is unchanged (167 + 167 / 0).
3. Reverse line (WA2606 REV00040) opens its own entry, `/entries/expenses/6c7d…`. The "Asli entry" pill (`entry-original`) opens EXP00039 through the same entry route, and has no pill itself. Back returns to the reverse. Live 4/4.
4. Pins (`src/pins.ts`, `src/home/Pinned.tsx`, `src/report/PinToggle.tsx`):
   - "Pinned" is the first section on Home, with up to `most` reports; no pins → no section.
   - The title-bar toggle (`report-pin`, labelled "Pin to Home" / "Unpin from Home", aria-pressed) changes only after the website answers `PUT /pins` with the whole list. Proved with the answer held back 2.5 s.
   - Website refusals show the website's own line.
   - Live: ST7301 Owner (pin, Home first, 8-limit line, unpin), ST7301 Checker and TE3200 Owner (pin + unpin). All restored to `[]`.
5. Snapshot refreshed under 5.6.0 (`scripts/verify/rec62.py`): version / catalog / pins ×3 roles, the multi-site and one-site answers, and the recorded WA2606 reverse/original (`scripts/p62/recorded-wa2606.json`). Offline `scripts/p62/p62.mjs`: 28/28.
6. Units `tests/unit/p62.test.ts` (pins state, the `site=a,b` ask, the pill rule): 145/145 total.
7. Saved live checks: 10/10. `p4-party-dues-reset-concurrent-choices` failed once (the suppliers picker was slow) and passed on rerun. `p38-live-version530-visual-supervisor` now expects no dot.
- Live values: 548 compared, 0 differ. Phones `[]` ×3 and pins `[]` ×3 at 08:43.

### F-62-1 — pin / unpin keeps pins made elsewhere (offline, 2026-12-18)
- The guide (19-CHANGES-5.6.md §3) has no add-one or remove-one call, only `GET /pins` and the whole-list `PUT /pins`. So `setPin` now reads `GET /pins` fresh, adds or removes only this report id, and then PUTs. If the read fails, its line shows and nothing is sent. The new state still shows only after the website's PUT answer.
- Units: 148/148, including "another phone pinned x in between → kept", "unpin removes only this id", and "read fails → line, no PUT". Offline p62: 31/31, including the new `freshPins` fixture check. TSC 0. Offline suite: 74 pass / 0 fail; live-only 43, needs-website 7, 124 in all.
- Runner: the checker's new `p62-live-ck-reverse-asli-wa2606` needs WA2606's live answers, so it is now marked live-only. The same flow runs offline in `scripts/p62` on the recorded WA2606 entries.

### F-62-2 — deep link kept across sign-in; All Reports finds every catalog report (2026-12-18)
1. Deep link: `src/deepLink.ts` keeps a `/report/<id>[?…]` address the app was opened with (`Linking.getInitialURL`, memory only, given once). `OpenWanted` in `app/(shell)/_layout.tsx` opens it over Home once the catalog has answered, and Back returns Home. An id the catalog does not list gets the existing clean line "Yeh report abhi aapki list me nahi hai". Any other address still lands on Home. Live: a cold load of `/report/full.projects.overview` → Darshan → PIN → Project Overview.
2. All Reports search (`app/(shell)/all-reports.tsx`): after home + more + naye, every other report the catalog lets the person open is listed under its catalog group, including Full Reports' views such as Project Overview. Levels are never listed. Search also reads the catalog name behind a Home line ("Universal Report (paanchon books)"). Only catalog names are used.
3. Offline `scripts/p62`: `deepLink` 3/3 (linked report, Back → Home, not-listed line) and `searchAll` 2/2 (all 147 openable names found; "Project Overview" opens it). Units: `tests/unit/f622.test.ts` 2/2.
4. Tester check `p62-live-filter-panels-catalog` (from iteration 21) rewritten to move between reports with All Reports search + Back. Run live, read-only, 41 s: all 8 OK. Bills Analysis has period/site/date_from/date_to; the 6 inert reports have site + date_to; Project Overview has site only. In each case UI = catalog = spec.
5. Note: the website now sends `applied.period` on a single-day wallet ledger (W-48); the app already shows it. Phones `[]` ×3 and pins `[]` (ST7301 Owner/Checker, TE3200, WA2606) at 15:12.
6. Runner: the checker's new `p62-live-wallet-day-label-wa2606` needs WA2606's live answers, so it is marked live-only. I tried it live at 15:3x, but the website had gone to sleep (`/auth/login` and `/version` gave "404 page not found"), so it is still to run. Final offline run: 74 pass / 0 fail (live-only 44, needs-website 8, 126 checks). p62 36/36, units 150/150, TSC 0, eslint clean on the changed files.

### F-62-3 — guide 5.6.0 update (19-CHANGES-5.6 §6–§7), LIVE 2026-12-18
- Guide ZIP fetched again (200, 33.6 MB) into `.snapshot/guide/5.6.0b/`. New in the guide: §6 W-48 (`applied.period` for one day) and §7 W-49…W-54 answers (pins 403 / 400, a passing 500 / 502 is asked once, site 403 for FU1750 site_a_viewer, sign-out route, Category Kharch choices). Also, Inactive Parties and Data Quality now take To only; this comes from the catalog, so nothing in the app changed.
1. One re-ask (`src/door.ts`): a GET that meets 500 / 502 / 504, or a bare 404 with no detail (the preview restarting), is asked once more after 1 s. If it is still broken, the website's detail shows, else "Thodi der baad dobara kholiye". 4xx refusals with a reason and saves are never asked again. 503 maintenance keeps its own REQ-219 steps. Live (a 502 made test-side): one break → asked twice, then drawn; two breaks → 2 asks, then the line.
2. Pins: live, ST7301 Checker `PUT` of a report with no right → 403 "Is report ka haq aapke paas nahi: …"; a report not on the phone → 400; 9 → 400. The app shows the website's line for both (403 rule → line). Home now never draws more than 8, even if `most` says more (`shownPins`, display only).
3. Category Kharch (WA2606): the picker lists the website's 4 choices (Diesel, Food, Labour Work WK, Petty; ids = website keys, incl. `name:labour work wk`). Food + Labour Work WK → `categories=c752…,name%3Alabour%20work%20wk`, 2 rows, 1,284 values, 0 differ. No app change was needed.
4. Site 403 (FU1750 site_a_viewer, read-only; PIN from the credentials file's TEST_LOGIN_PIN line): `full.financial.bills-analysis?site=<Full175 Office>` → 403 "This report is not in your access: You don't have access to this site". The app shows that line calmly, with no rows and no Try again. Own site (Full175 Site A) → 200.
5. Sign-out still uses `POST /owner-app/v1/sign-out` (`src/account/close.ts`), unchanged.
- Test-side expectations updated for the new break line: `tests/unit/door.test.ts`, checks `p8-smoke-checking-filter-404` and `p23-report-check-errors-unknown-block`, `scripts/states` P2 and P16 (the app is 5.6.0, so the newer minor is now 5.7.0). Units 151/151, TSC 0, offline 75/0 (128 checks), p62 36/36, states green. Phones `[]` ×3 and pins `[]` ×4 at 16:15. Scripts: `scripts/verify/live623.py`, `core.py` (FU1750-viewer login row).

## Phase 63 — Create foundation (built 2026-12-18; parked in Phase 64)
- One schema-driven form (`src/create/*`) from `GET /create/{type}`; Jaanch → Save with one save key per form. Live runs 2026-12-18 ~17:20 UTC wrote these TEST entries (₹1–₹2, remarks `TEST app phase63`); none deleted or reversed:

| company | type | number | amount | time (website `at`, UTC) | id |
|---|---|---|---|---|---|
| ST7301 | Daily Kharch | EXP00001/2026-27 | ₹1.00 | 2026-12-18 17:19:39 | 100d024a-36b9-4c7a-bfa7-7abfd9529cdd |
| ST7301 | Daily Kharch | EXP00002/2026-27 | ₹2.00 | 2026-12-18 17:19:53 | c9ef0d78-bfc6-4f07-b5e7-fc38d2e9c130 |
| WA2606 | Payment | PAY00173/2026-27 | ₹1.00 | 2026-12-18 17:20:50 | 4ff9487b-b700-474a-a15d-082b491cf9c1 |

  Found read-only in each company's `GET /checking` (status unchecked, by the company Owner). Individual Bill was never saved (ST7301 has direct New Bill off; WA2606 has no bill items) — see WEBSITE-FINAL P63-1.

## Phase 64 — report audit + "Entry coming soon" (2026-12-18/19; zero writes)
1. "+" sheet (REQ-940…944): the bubble and the masters "Naya jodo" rows are unchanged. The entry-form rows are replaced by one muted row "Entry — coming soon" (`src/create/Soon.tsx` `EntrySoon`, testID `plus-entry-soon`). It is not a button, takes the tap and does nothing, and makes no `/create` call. The Phase 63 form screen moved to `src/create/FormScreen.tsx`; nothing imports it. `app/(shell)/create/[type].tsx` now only shows "Entry coming soon" (`create-soon`) and fetches nothing. Code is kept, not deleted. Sheet fix: the rising "+" sheet now stays inside 80 % of the screen and scrolls (`src/ui/Sheet.tsx`, same lines). Before, the taller list pushed its top under y = 80, and `settings-dark-theme-persists` failed. `scripts/verify/check64.py`: JRN-940, JRN-941 and Q-941 all pass (3/3) on the snapshot.
2. Test entries from Phase 63: see the table in "Phase 63" above (3 entries: ST7301 EXP00001 and EXP00002, WA2606 PAY00173).
3. Audit (REQ-945…947), live, read-only, ST7301 Owner, 390×844, light + dark: `scripts/verify/audit64.py` (+ `audit64.js` measure). It covered all 105 main reports, all 42 दिखाओ views and 25 first drill levels; the other 80 main reports give no card an `open`. That is 172 screens, with 344 pictures in `reports-check/audit64/{light,dark}/`. The harness request log shows 0 writes and 0 blocked. Report → `CARDS-AUDIT.md` (rule, findings, worst 10, every screen), built by `scripts/p64/audit_md.py`. 8 reports need a choice first (staff-ledger, work-programme, quick.people.transactions, ledger, wallet-ledger, bank-book, site-cost, and the view subcontract.cards). Their picture is the filter prompt. Auditing their cards with the first list item is coded (`FILL=`) but still has to run live: the preview went to sleep (404 on /version) before it could.
4. `WEBSITE-FINAL.md` (draft, not sent) is now the one list for the whole programme. It has a new section "needs open target" with 148 report lines (report id + card labels; rows counted per table).
5. Card anatomy (REQ-949): one label · one hero figure (never cut; the type shrinks) · at most one secondary line · optional chip · a chevron only with a website `open`, and a flat card without one. Mocks are test-side only (`scripts/p64/mock.py` + `mock.css`; live screens unchanged), in `reports-check/audit64/mocks/*.before-after.png`. Clutter before → after, same rule: current-status 13.0 → 12.0 (live answer), full.projects.site-performance 33.0 → 10.2, and register.other-income 19.0 → 13.9. The last two use the recorded answer on both sides because the preview was asleep.
6. Checks: TSC 0 · units 159/159 · offline suite 76 pass / 0 fail (46 live-only, 10 need the website, of 132) · `check64.py` 3/3 on the snapshot · lint: no new problems; the 2 existing errors are in files this phase did not touch. Writes this phase: 0. The audit used the app's website sign-in only; every non-GET was blocked by the harness, and the log shows none sent.
7. Still to do when the preview wakes: the live `FILL=` audit of the 8 choice-first reports, and the phones `[]` / pins `[]` check for ST7301, WA2606 and TE3200. This phase linked no phone and changed no pins.

## Phase 65 — one card anatomy in the shared renderer + facts sheet (offline, snapshot answers; preview asleep, 404)
1. Anatomy (REQ-960…962, 966, 967, 970), in the shared renderer only, so every report and view benefits:
   - Tiles: label (≤ 2 lines) · one hero figure in ink · ≤ 1 secondary line. The hero is never cut: on web it shrinks down to 0.45 with 4 % slack (`Txt` fit). A card with no value has no hero slot. There is a teal chevron only when the website sends an `open` (and it is not locked).
   - Rows: title + hero + chevron on one line, plus one secondary line. Hero = first money column in website order, else the first other figure. Secondary = the website's D-45 "below", else the next filled column.
   - Rows are `memo`, so the sticky table name no longer redraws every row.
   - New files: `src/report/anatomy.ts`, `src/report/FactsSheet.tsx`. Changed (none grew): `Tiles.tsx`, `Rows.tsx` (194 → 152 lines), `ReportBody.tsx` (gap), `Press.tsx` (`onLongPress`), `Txt.tsx` (fit floor).
2. No figure lost (REQ-963, 964, 971): tapping a card or row without a website open, or long-pressing any card, opens the glass facts sheet. It shows every field the website sent, in website labels and order, formatted as today. A card with an open still drills (REQ-965). The sheet closes on swipe down, Back and tap outside, and the report keeps its place.
3. Accents (REQ-968, 969): the material, silk, depth, per-tab palette and light + dark are unchanged. The 8 website tones fold into 5 accents (green, rose, gold, teal, and the neutral edge). Hero figures are ink, not tone.
4. Clutter: the audit64 script was re-run with the same rule on the same recorded answers (`TAG=p65b` before, `p65v3` after):
   - Median 14.22 → 8.00, 44 % lower (Must 40 %, Plan 60 %). The live Phase-64 median was 14.25.
   - Worst 66.5 → 10.8 (`subcontract.report`; Must ≤ 20, Plan ≤ 12). Site Performance 33.0 → 6.2 (JRN-960).
   - Worst-10 before/after pictures are in `reports-check/audit65/<id>.before-after.png`, with light + dark of every screen in `audit65/{before-snap,after-snap}/`. The table is in CARDS-AUDIT.md "Phase 65 re-run".
5. Harness (`scripts/verify/check65.py`, `anatomy65.py`; `harness.py` now expects the anatomy), run on all 105 + 42 screens:
   - Screens: 139 answered. The 8 choice-first screens have no recorded answer.
   - Values: 19,090 cards, 18,906 drawn, 71,953 strings and values checked, **0 differ** (Q-961).
   - Fields: 177,306 fields, **0 unreachable** (Q-960). 660 facts sheets were really opened (tap, or a long press on drill cards) and all equal the website's fields.
   - Scroll kept: 658 of 660. The 2 misses are both at the very end of very long lists, where the list was still re-measuring.
   - `check65b.py` 12/12 (JRN-963 chevrons + drill, JRN-964 ₹99,99,99,99,999.99 drawn whole, JRN-966 three ways to close with scroll kept, JRN-965 ≤ 5 accents in dark and light on 5 reports). Writes: 0.
6. Speed (`scripts/look/fps65.mjs`, 500-row Payments Register, mouse-wheel scroll): CPU 1× 60 fps (worst frame 17 ms); CPU 4× 51.4 fps (worst 183 ms; Must 50, Plan 60). Before the memo it was 49.3 at 4×, both with the old and the new cards.
7. `WEBSITE-FINAL.md` (draft, not sent) has a new "needs hero hint" section: 132 report lines (table → column the app chose), alongside "needs open target".
8. Checks: TSC 0 · units 166/166 (`tests/unit/p65.test.ts` 7) · lint: the same 2 old errors in untouched files · offline suite 75 pass / 1 fail of 132. The fail is `p59-nav-safety`, by design: it taps the first row of a level report and then the header back-button. That row has no website open, so it now opens the facts sheet (REQ-963), whose scrim covers the back-button. The check needs Escape (or a tap outside) before Back. The tester's check is read-only, so it is left as is.
9. Pending live (preview asleep, `/version` 404): the same audit and check65 on live answers, the 8 choice-first reports (`FILL=`), and the end-state check of phones `[]` / pins `[]` (this phase made no sign-in to the website, linked no phone and changed no pins).

## Phase 66 — every tap answers; every website `open` kind; no invented links (offline, snapshot + fixtures; preview asleep, 404)
1. Open kinds (REQ-981, 982; `src/report/route.ts`): one resolver for every kind the guide names, used by cards, rows, chips (tab tiles) and facts-sheet link lines.
   - report + params, including the ledger views (only a report the catalog lists);
   - entry (`/entries/…` path);
   - Checking entry (`{checking:{module,id}}` or a `/checking/` path, opened read-only);
   - master row (`{master:{key,id}}`, opens that master).
   - Anything else stays on the report and says "Yeh rasta abhi phone par nahi hai". A card with a website open that does not lead anywhere here gets no chevron; a tap opens its facts sheet, whose first line is the link.
   - Params are carried exactly as the website sent them (D-31, REQ-986).
2. Feel (REQ-980): every card and row glows and scales (0.98) on press. Press → visible feedback is 81 ms median and 82 ms worst over 17 taps (`scripts/verify/tap66.py`; Must 150, Plan 80). RN-web holds a press for its 50 ms scroll guard first.
3. Facts sheet (REQ-983…985):
   - The card's own open is a tappable "Aage" line with a chevron.
   - Ids (an `_id(s)` key or a uuid value, e.g. Staff Salary & Advance "source ids") go in a collapsed "Technical (n)" section at the bottom.
   - A long press on any line copies the website-formatted value and shows "Copy ho gaya".
4. Header (REQ-988): "N cards open aage" under the report name (`report-open-count`), counting tiles, whole tile blocks and rows that open here. Reports with none show nothing (e.g. Total Party Dues: "12 cards open aage").
5. Harness:
   - `check66.py` (100 drills from 11 reports: 73 report, 27 entry): **100/100 traced** to the open in the answer (report + exact params, only paging keys added, or the entry path) — Q-981 **0 invented**. **100/100** Back to the same card ± 1 row (Q-983); scrollTop is the same in 96. 46 taps on cards without a drill all opened the facts sheet with no report or entry request.
   - `check66b.py` 21/21: each of the 5 kinds on a card, a chip, a row and a facts-sheet field. Unknown says the line and stays.
   - `check65b.py` 13/13, including JRN-984: the site-filtered Current Status tile drill asks exactly the open's params, and Back returns to the same tile. The website leaves `sites` out of those opens; see WEBSITE-FINAL P66-1.
   - `check65.py` on all screens: 139 answered, 71,949 values, **0 differ**; 179,016 fields, **0 unreachable**; 629 sheets opened and equal to the website (links + Technical included).
   - fps65 4× 52 fps, 1× 60 fps.
6. `WEBSITE-FINAL.md` (draft): "needs open target" regenerated by `scripts/p66/needs_open.py`. It has 148 report lines, 31 of them with a suggested target taken only from catalogue report names (≥ 2 shared words). A new section "open shapes and params" has P66-1…3.
7. Checks: TSC 0 · units 176/176 (`tests/unit/p66.test.ts` 10: every kind, params as sent, unknown, header count, Technical, locked tile) · lint: the same 2 old errors · offline suite 75 pass / 1 fail of 132.
   - The fail is again only `p59-nav-safety`, by design since Phase 65. The check taps a row without a website open, which now opens the facts sheet over the header back-button. The saved check is the tester's and is left alone. It would need an Escape before Back.
   - Existing files did not grow (Rows 194 → 145, Tiles, ReportBody, drill.ts, Press, ReportScreen unchanged in size).
8. Pending live (`/version` 404): the drill and value harness on live answers, the live press timing, and phones `[]` / pins `[]` for ST7301, WA2606 and TE3200. This phase made no website sign-in, linked no phone and changed no pins.

## Phase 67 — tables & long lists (offline, snapshot answers; preview asleep, `/version` 404)
1. Panel tables (REQ-1004): a report table is one frosted panel. The column line is its top, every line a part split by a hairline (no box per line, 2 % zebra kept), and the last line or the website total closes it. Lines keep the Phase 65 anatomy (title · hero · one secondary) and the Phase 66 taps. Entry lines outside reports keep their card.
2. Figures (REQ-1000, 1006): right-aligned tabular digits. A table with any website open keeps the chevron's room on every line, so heroes share one right edge. Figures stay in ink: the website sends no column tone for debit / credit or in / out, so the app adds none (WEBSITE-FINAL P67-2).
3. Head (REQ-1001, 1002, 1008): the table head and the sticky head show the column names (cards: the title column and the hero column; Table view: every column), "N of M lines" (lines received of the website's `page.total`), the Table view pill, and the pinned group. The website sends no group rows, so the pin is the top line's own website date (interpreted; P67-1). The sticky head redraws alone (`pin.ts` store), never the list.
4. Website totals (REQ-1003) are in a quieter style: a muted caption title, a softer figure with the same metrics, and a stronger hairline. The app computes no total.
5. Table view (REQ-1005): appears when there are more than 3 shown columns. It is a full grid, the first column frozen at 120 px, the rest sliding together (one shared offset per table, the head and sticky head included). A sideways drag is not a tap. Switching keeps the line under the sticky head at the same y, both ways. A cell the website did not send is blank (P67-4).
6. Paging (REQ-1007): the next page loads under the last line with a small quiet spinner, and the line on screen stays put.
7. Empty (REQ-1009): the website's note, else "Is filter me kuch nahi", with the active filter chips (each opens the filter panel at that filter).
8. Measures:
   - Q-1000 Audit Trail, 2,000 loaded lines, web export: **60 fps at 4×** (60 at 1×; worst frame 17 ms). The dev preview gives 46 fps at 4× and 60 at 1×; that is FlashList's own holder rendering in dev React.
   - Q-1001 heap after 5,000 lines: **25.9 MB** on the web export (42.5 MB dev). Must ≤ 120.
   - Q-1002: `check65.py` on all screens: 139 answered, 72,181 values, **0 differ**; 179,016 fields, 0 unreachable. Table view: 20,910 cells in 29 tables, **0 differ**.
   - Q-1003: over 21 registers (29 card figure columns + 29 Table view tables) **0 misaligned** (decimal point x spread ≤ 1 px).
   - JRN-1002: 8 inline pages: the line on screen moved 0 px; the head read "2,000 / 5,000 of 51,861 lines".
9. Checks:
   - `check67.py` 14/14 · `check66.py` 100/100 traced, back 100, invented 0 · `check66b.py` 21/21 · `check65b.py` 13/13 · `tap66.py` median 81 / worst 82 ms.
   - Units 184/184 (`p67.test.ts` 8) · TSC 0 · lint: the same 2 old errors.
   - Offline suite 75 pass / 1 fail of 132. The fail is again only `p59-nav-safety`, by design since Phase 65: a row without an open now opens the facts sheet over Back. The tester's saved check is left alone.
   - Writes: 0.
10. Files:
    - New: `src/report/{grid.ts,segment.ts,Grid.tsx,TableParts.tsx,Sticky.tsx,pin.ts,keepToggle.ts,rowTap.ts,ReportParts.tsx}`, `tests/unit/p67.test.ts`, `scripts/verify/check67.py`, `scripts/p67/{fps67,prof67,shots67}.mjs`.
    - Changed: `Rows.tsx` (145 → 62), `ReportBody.tsx` (366 → 273; its main function 116 → 111).
    - Pictures: `reports-check/audit67/{before,after}/` (Bank Book, Salary Register cards + Table view + slid, Audit Trail, 2 empty states; light + dark).
11. Pending live (`/version` 404):
    - Bank Book with a real bank choice, and the value / alignment harness on live answers;
    - phones `[]` / pins `[]` for ST7301, WA2606 and TE3200. This phase made no website sign-in, linked no phone and changed no pins.

## Phase 68 — headline, facts, notes, headings + website-% bars (offline, snapshot answers; preview asleep, `/version` 404)
1. No charts of the app's own (REQ-1026): the recordings carry only table / tiles / facts / headline / note / heading blocks. The app draws no chart, ratio or bar from other figures. WEBSITE-FINAL has a new section "charts and percents" (P68-1 chart block, optional, website decides; P68-2…5).
2. Report explanation (REQ-1021): the about line (tagline) and the website notes before the first figure sit behind a collapsed "ⓘ Yeh report kya batata hai" row (`report-about`, texts `report-about-text-<i>`), on the Filters line; tapping it shows the website words whole, in order. Notes after the first figure stay in place. A report without any figure keeps its notes in place (`src/report/lead.ts`).
3. Long notes (REQ-1020): note blocks, tile-block notes and table notes show 2 lines + "aur padho" and open in place (`src/report/Clamp.tsx`; the old about-line "aur" fold is gone).
4. Headline (REQ-1022): one hero + label + the website sub line; no app colour. Facts (REQ-1023): a 2-column list with values on one right edge; more than 6 facts show 6 + "sab dekho" (`src/report/FactList.tsx`). Heading (REQ-1024): a quiet semibold title in the secondary ink with 24 px above.
5. Percent bars (REQ-1025, 1028; `src/report/pct.ts`, `Bar.tsx`): a thin bar only for kind `pct`, or a "4.55%"-style text under a label ending in "%". The number is unchanged; the bar is capped 0–100 with a marker for negative / over 100. "Biggest 5%" (a count) gets none (P68-3). Bars are on tiles, headlines, facts, row heroes and Table view cells.
6. Line `_note` (e.g. "Reverse hui entry"): it was drawn nowhere; it is now the last plain line of that line's facts sheet (`anatomy.ts`, mirrored in `anatomy65.py`; P68-5).
7. Calmer spacing (for Q-1021): tiles min 120 px with 18 px padding and 16 px between rows; table lines min 68 px with 16 px padding.
8. Measures (147 screens, 139 answered):
   - Q-1020 explanation text above the first figure (`fold68.py`, union of text lines, cards / chips / buttons left out): median **17 px**. 146 screens are ≤ 60. Company Insights is **76 px**: the ⓘ row and "67 cards open aage" (34 px) plus two website section titles ("Financials · 31", "Revenue"). Explanation lines alone are ≤ 60 on all 147.
   - Q-1021 median clutter (same rule, `scripts/p68/clutter68.py`): **8.00** (Must ≤ 8.0 met; Plan 6.5 not met; worst 12.0). Hiding the notes first raised it to 9.00, because more cards now fit above the fold. The calmer spacing brought it back to 8.00.
   - Q-1022 `check65.py`: 72,181 values, **0 differ**; 179,144 fields (128 new `_note` lines), 0 unreachable, 629 sheets.
   - Q-1023 expand-all: 387 website texts, **0 unreachable** after opening ⓘ, "aur padho" and "sab dekho" (151 opened).
   - Bars: 4 drawn, **0 on non-percent fields**, 0 missing.
9. Checks:
   - `check68.py` 8/8: JRN-1020 light + dark, 2 notes hidden, 56 px of explanation text (the header → first-row distance is 179 px: the filter line, the table name and the column names); JRN-1021 34 → 153 px; JRN-1022 6 → 8 facts on one edge; JRN-1023 45 % / capped markers / none on count or money.
   - Regression: `check67.py` 14/14 · `check66b.py` 21/21 · `check65b.py` 13/13 · Audit Trail fps (web export) 60 at 4×, heap 25.8 MB · offline suite 75 pass / 1 fail of 132 (only `p59-nav-safety`, by design since Phase 65; the tester's saved check is left alone).
   - Units 191/191 (`p68.test.ts` 7) · TSC 0 · lint: the same 2 old errors · writes 0.
10. Files:
    - New: `src/report/{Clamp,Bar,Explain,FactList}.tsx`, `src/report/{pct,lead}.ts`, `tests/unit/p68.test.ts`, `scripts/verify/{fold68,check68}.py`, `scripts/p68/{sum68,clutter68}.py`, `scripts/p68/shot68.mjs`.
    - Changed: Tiles 118 → 116, Simple 95 → 77, ReportParts → 61 (About moved into the ⓘ row), ReportBody 273 → 272, Rows 62, Grid 124, anatomy 60, OpenCount 22.
    - Pictures: `reports-check/audit68/{light,dark}/` (every screen, from the audit), `audit68/journeys/` (Staff Salary & Advance closed / open, light + dark, long note, facts + bars), `audit68/company-insights.png`.
    - No git checkout / reset was used.
11. Pending live (`/version` 404): the same harnesses on live answers, and phones `[]` / pins `[]` for ST7301, WA2606 and TE3200. This phase made no website sign-in, linked no phone and changed no pins.

## Phase 69 — report page structure (offline, snapshot answers; preview asleep, `/version` 404)
1. Calm order (REQ-1041, 1043): every report draws, in order:
   - header (name, period once, pin, files);
   - the ⓘ / "N cards open aage" / Filters row;
   - one line of filter chips;
   - "Hisse" (when the report has sections);
   - the website's blocks in the website's own order. The app only adds spacing, chips and the jump row.
2. Chips (REQ-1040, `src/report/Chips.tsx`, `clear.ts`): the website's applied filters stay in one horizontal line, and a tap opens that filter's panel. × appears only where the rules allow: the person set the filter, it is not required or hidden, and it is not the last set one of an `either` group. × reads the report again without that filter, so the website's default shows. The chip text is unchanged ("Label: text"); the × testID is `report-chip-clear-<key>`.
3. Hisse (REQ-1042, `Hisse.tsx`): a report with 3+ website headings gets a jump row of those headings. A tap lands that heading under the title bar (Company Insights: 4 sections).
4. Skeleton (REQ-1044, `Skeleton.tsx`, `shape.ts`): the skeleton takes the report's last shape this session (headline / tile rows / facts / table rows / notes, in website order); the first open draws the plain shape.
5. Failure (REQ-1045): the website's line, else "Thodi der baad dobara kholiye", with a "Dobara kholiye" button. The Filters pill stays, and after the website comes back the button reads the report again.
6. "Abhi ka" (REQ-1046, `AsOf.tsx`): drawn at the end only from a website `as_of` / `generated_at`. No recorded answer carries one, so nothing is drawn today (WEBSITE-FINAL P69-1).
7. Compact header (REQ-1048, `src/ui/headShrink.ts`): scrolling down folds the period and lowers the bar by 12 px (name, pin and files stay); scrolling up restores it. The sticky table head moves with the bar, and Table view's own place-keeping scrolls do not flip it.
8. Measures:
   - Q-1040 DOM order on 147 screens at 360×740 (139 answered): **0 deviations**. This covers header < filter row < chips < Hisse < first block, the period drawn once, Hisse iff 3+ headings, and website block order over 564 blocks.
   - Q-1041 overlaps of back / title / period / pin / files / ⓘ / count / Filters / chips / × / दिखाओ / Hisse at 360×740: **0**.
   - Q-1042 `check65.py`: 72,181 values, **0 differ**; 179,144 fields, 0 unreachable.
   - Q-1043 first paint, 20 opens from All Reports with every answer held 1.5 s: median **73 ms**, worst 79 ms (Must 200, Plan 100).
9. Checks:
   - Offline suite (`node scripts/offline-checks/run.mjs`): **83 PASS / 0 FAIL** (live-only 46, needs-website 10, of 139). This includes p59-nav-safety (now passing with the tester's updated check) and the 7 new phase 64–68 checks (p64-plus-entry-soon, p65-calm-cards, p65-facts-sheet, p66-chevron-drill, p67-tables-sticky-grid, p68-notes-pct-bars, p68-dark-long-figures). None of the tester's checks were edited.
   - `check69.py` 6/6 · `check68.py` 8/8 · `check67.py` 14/14 · `paint69.mjs` (first paint + failure) ok.
   - Units 196/196 (`p69.test.ts` 5) · TSC 0 · lint: the same 2 old errors · writes 0.
10. Files:
    - New: `src/report/{Chips,Hisse,Skeleton,AsOf}.tsx`, `src/report/{clear,shape}.ts`, `src/ui/headShrink.ts`, `tests/unit/p69.test.ts`, `scripts/verify/{order69,check69}.py`, `scripts/p69/paint69.mjs`.
    - Changed: ReportBody 272 → 263, ReportParts 61 → 45, Sticky 56 → 54, ReportScreen 205, Frame 248, Problem 49 (`again` label), keepToggle 38 → 41 (it holds the header during its own scrolls).
    - Pictures (360×740): `reports-check/audit69/` (chips, Hisse jump, compact header, failure, Company Insights light + dark).
    - No git checkout / reset was used.
11. Pending live (`/version` 404):
    - a read-only snapshot refresh with `record.py`, so the catalogue includes full.operations.summary-dashboard and the 8 choice-first reports;
    - the same harnesses on live answers;
    - phones `[]` / pins `[]` for ST7301, WA2606 and TE3200. This phase made no website sign-in, linked no phone and changed no pins.

## Phase 70 — Finance reports one by one (offline, snapshot answers; preview asleep, `/version` 404)
1. Groups (REQ-1060, `REPORT-GROUPS.md`, made by `scripts/p70/snap70.py`): 105 main reports + 42 दिखाओ views = **147 screens**.
   - Finance 70: **30** (24 + 6) · Bills / Payments / Parties 71: **38** · Sites / Projects / Stock 72: **31** · Labour / Salary / Wallet / Kharch / P2 / Govt 73: **48**. 30 + 38 + 31 + 48 = 147.
   - Groups come from the catalogue's own sections. The mixed sections (Books, Registers, Full, Quick, Outstanding) are split by each report's own name. A view goes with its main report; levels go with their parent.
2. Review (REQ-1061/1062, `REPORTS-REVIEW.md` › Finance, made by `scripts/p70/review70.py`): one row per Finance screen (30/30 = 100 %). Each row gives the hero shown, why, whether the owner reads it first, the card hero per table and the fixes.
   - Page heroes are the website's own (headline, else the first tile in website order). 25 of 30 are what an owner reads first. "Partly": Current Status, Company Insights, Cash Day Book. "No": Lender Statements. n/a: Universal Report.
   - Card heroes (rule: first money column; the website sends no hint): 35 tables in 25 reports are weak. Examples: Bank Book entries show Money in (₹0.00 on 85 of 100 lines); By bank / wallets / bank-wise show Opening, not Closing; Party types show Bill, not Dues; profit tables show Revenue, not Profit. The rule is kept and every one is listed in WEBSITE-FINAL "needs hero hint" › **PRIORITY (Finance)**, with the exact column wanted. The app makes no business choice.
3. Sense checks (REQ-1063/1064; test-side only, never in the app; read-only): `scripts/p70/sense70.py` + `cross70.py` on every Finance report's recorded answer, and on every recorded choice for choice-first reports (2 banks, 4 ledgers).
   - Result: **102 pass · 11 fail · 5 skipped · 1 info · 1 n/a**.
   - Total = sum of lines: 59 pass; 5 skipped (only 600–700 of 797–2,478 lines recorded).
   - Opening + in − out = closing: rows, total lines and tiles; fails NC-1 Loans Register (10 loans: dated openings in no column), NC-2 FD positions (opening-balance FDs, Total −1,200.00) and NC-3 Ledger GST (Closing tile 300.00 without the sign; the proof says −300.00).
   - Same figure across reports: 27 pass, e.g. bank balance Bank Book = Bank Reconciliation = Money Summary, and Net / Gross profit and Total expense across 4–5 reports. Fails: NC-4 party dues 1,85,26,054.02 (Total Party Dues = Dues & Advance Book) vs 2,35,02,248.57 (Party Summary = Money Summary "You owe"); NC-5 loan principal 9,200 / 8,000 / 33,600; NC-6 active FDs 13,20,150 vs Company Insights 14,78,050.
   - n/a: Current Status sends no bank figure.
   - Everything is in WEBSITE-FINAL "numbers to check" with report, block, figures and difference. Nothing on screen changed.
4. Presentation fixes, shared renderer only (REQ-1065):
   - Tile rows draw both figures at one size (`src/report/tileFit.ts`).
   - Tile labels go to 3 lines (they were cut at 2).
   - A long title wraps to 2 lines (`src/ui/HeadTitle.tsx`) and the period line fits.
   - The Files pill is icon-only under 400 wide.
   - A long fact sits under its label.
   - "N cards open aage" is left-aligned when there is no ⓘ row.
   - `Txt` web-fit measures again when its start size changes.
5. Pictures (REQ-1066): `reports-check/review70/` has 31 screens × light + dark at 360×740 (`scripts/p70/shot70.mjs`). Probe: 0 hero figures cut, 0 elements past the right edge, 0 titles cut; no dark issue found.
6. Measures and checks:
   - Q-1060 Finance reviewed: 100 %.
   - Q-1061 sense checks: run on every Finance report with totals (recordings; live is blocked).
   - Q-1062 verify harness (`check65.py`, 147 screens): **72,181 values, 0 differ**; 179,144 fields, 0 unreachable. Facts sheets: 627 of 629 kept their place on close. `salary.staff-ledger-summary` total-b-5-total moved by one page (+13,868 px, a next page arrived while the sheet was open), with or without this phase's tile change (A/B). `quick.suppliers.unchecked` passed 7/7 on rerun.
   - `order69.py`: 0 deviations, 0 overlaps (139 answered, 564 blocks).
   - Offline suite: **83 PASS / 0 FAIL** (live-only 46, needs-website 10, of 139). p59-nav-safety and the 7 phase 64–68 checks pass; no tester check was edited.
   - check69 6/6 · check68 8/8 · check67 14/14.
   - Units 201/201 (`p70.test.ts` 5) · TSC 0 · lint `src app`: the same 2 old errors · writes 0.
7. Files:
   - New: `src/report/tileFit.ts`, `src/ui/HeadTitle.tsx`, `tests/unit/p70.test.ts`, `scripts/p70/{snap70,sense70,cross70,list70,review70}.py`, `scripts/p70/shot70.mjs`, `REPORT-GROUPS.md`, `REPORTS-REVIEW.md`.
   - Changed, no growth: Tiles 116 → 116, Txt 83 → 83, OpenCount 22 → 22, FilesPill 48 → 48, Frame 248 → 246, FactList 66 → 65.
   - No git checkout / reset was used.
8. Pending live (`/version` 404):
   - read-only `record.py` refresh (with full.operations.summary-dashboard and the 8 choice-first reports with a valid choice);
   - the sense checks on live answers (same scripts, the 5 skipped tables with every page);
   - phones `[]` / pins `[]` for ST7301, WA2606 and TE3200. No website sign-in, no phone linked, no PIN touched this phase.

## Phase 71 — Bills / Payments / Parties reports one by one (offline, snapshot answers; preview asleep, `/version` 404)
1. Review (REQ-1080/1081, `REPORTS-REVIEW.md` › Bills / Payments / Parties, `scripts/p71/review71.py`): 38 of 38 group-71 screens (100 %), each with hero, why, owner-first, card hero per table and fixes.
   - Page hero is what an owner reads first on 18; partly on 8 (registers open with Count; Credit Analysis has They owe us before We owe); no on 8 (the 6 position reports open with basis sentences and opening 0.00; Party Summary and Supplier Transactions likewise); n/a on 4.
   - 46 weak card heroes in 22 reports. Examples: payment tables show `paid_amount` (before reversals), not net `amount`; position tables show `opening_supplier_liability` / `invoice_amount`, not net position / outstanding; checking tables show `amount`, not `pending_amount`; Owner Alerts shows the old amount. The rule is kept; all are in WEBSITE-FINAL "needs hero hint" › PRIORITY (Phase 71).
2. Sense checks (REQ-1082/1083; test-side only; read-only): `scripts/p71/sense71.py` + `cross71.py`. Result: **148 pass · 10 fail · 13 skipped · 6 info**.
   - Pass: net paid 70,80,025.58 in 8 places; 14/14 banks; 263/263 party payments; 87/87 supplier dues (Total Party Dues › Supplier = Party Transactions); 3 ledgers = Credit Analysis; bill and payment tiles add up.
   - NC-7 Subcontract "Baaki (kimat − ab tak bill)" −4,141.91.
   - NC-8 Bills Analysis lines Invoice − Paid ≠ Outstanding by the TDS. **Likely by design**: the note says "TDS and held retention are shown separately".
   - NC-9 retention / TDS 6,438.86 / 2,601.00 vs 7,388.86 / 1,173.00. **Maybe by design**: period vs all history.
   - NC-10 Credit Analysis Net differs on 11 of 86 suppliers (S1 Supplier 33,299.62 vs 4,672.80). Possibly in part by design: the date is 18 Dec and Credit Analysis counts "gross positions".
   - Info: challans to bill 35,490.82 vs 34,447.62; supplier dues vs closing differ by exactly the Advance (by design: "never netted"); gross payables per party (partial lines).
   - Nothing on screen changed.
3. Shared-renderer fixes (REQ-1084):
   - A website sentence in a tile (kind text, over 24 letters) gets its own full-width row and wraps whole (`tileFit.ts` `tileRows`; it was cut).
   - The title width estimate is safer: "Recent Payments" and 2 others were cut.
   - Website asks P71-1 (count tiles sent as money) and P71-2 (send basis sentences as facts).
4. Pictures: `reports-check/review71/` has 38 screens × light + dark at 360×740. Probe: 0 heroes cut, 0 past the edge, 0 titles cut.
5. Measures and checks:
   - Q-1080: 100 %. Q-1081: sense checks on all group-71 reports with totals / dues (34; the other 4 are counts or lists). Q-1082: `check65.py` **72,181 values, 0 differ**, 0 unreachable, 628 of 629 kept (the known `salary.staff-ledger-summary` page-load case).
   - `order69.py`: 0 deviations, 0 overlaps.
   - Units 205/205 · TSC 0 · lint `src app`: the same 2 old errors · writes 0 · no git checkout / reset.
   - Offline suite: see 6.
6. Offline suite (`node scripts/offline-checks/run.mjs`): **83 PASS / 0 FAIL** (live-only 46, needs-website 10, of 139). It includes p59-nav-safety and the 7 phase 64–68 checks; no tester check was edited. check69 6/6 · check68 8/8 · check67 14/14.
7. Files:
   - New: `scripts/p71/{sense71,cross71,review71}.py`, `tests/unit/p71.test.ts`.
   - Changed: `src/report/tileFit.ts` (new in 70), `src/ui/HeadTitle.tsx` (new in 70), Tiles 116 → 116, `scripts/p70/shot70.mjs` (env LIST / DIR / SHOTS), `tests/unit/p70.test.ts` (floor case).
8. Pending live (`/version` 404):
   - read-only `record.py` refresh (with full.operations.summary-dashboard and the 8 choice-first reports);
   - the Phase 70 + 71 sense checks live, marking which NC still hold;
   - phones `[]` / pins `[]`. No sign-in, phone or PIN touched.

## Phase 72 — Sites / Projects / Stock reports one by one (offline, snapshot answers; preview asleep, `/version` 404)
1. Review (REQ-1100/1101, `REPORTS-REVIEW.md` › Sites / Projects / Stock, `scripts/p72/review72.py`): 31 of 31 group-72 screens (100 %).
   - Page hero is what an owner reads first on 5; partly on 15 (a count before the money); no on 10 (the 7 inventory reports open with "total positions"; Site Performance has no profit tile; Due Snapshot opens with sentences); n/a on 1.
   - 22 weak card heroes in 17 reports. Examples: Site Performance cards show revenue, not net profit; cost / money tables show material or bill cost, not the total; Material Summary shows opening, not closing value; consumption shows issued, not net. All are in WEBSITE-FINAL "needs hero hint" › PRIORITY (Phase 72); the rule is kept.
2. Sense checks (REQ-1102…1104; test-side only, never in the app; read-only): `scripts/p72/sense72.py` + `cross72.py`. Result: **133 pass · 8 fail · 4 skipped · 2 info**.
   - Pass:
     - stock value 78,25,528.33 in 10 places;
     - stock flows on tiles, all reconciliation lines and all 128 material positions;
     - consumed 986.09 in 3 reports;
     - revenue − expense = profit and the margins on all 7 sites;
     - total cost 98,98,407.27 in 6 reports (incl. Current Status and Company Insights);
     - per-site expense equal across 4 site reports;
     - per-site closing stock equal across 3 reports.
   - NC-11 Current Status site cards' Total Expense exceeds the site reports by exactly the "Site transfer kharcha" (115.42 / 159.90). Likely by design: "Transfers between the shown sites cancel on the Grand Total card".
   - NC-12 Stock Ledger "Value" 78,76,773.19 is in + out lines, not stock value. Likely by design; it needs a label.
   - NC-13 "other cost" / "bill cost" are grouped differently in Money Snapshot (labour + subcontract counted as other). By design; total cost is equal.
   - NC-14 Due Snapshot's 4 due columns add up to the total due minus exactly the withholding due. Likely by design.
   - Info: margin −25,877.4 % (S1 Site) and −87.1 %, and "0%" on 3 sites with no revenue, shown as sent. Also cost-analysis vs money-snapshot bill cost (different periods).
   - Nothing on screen changed.
3. Shared-renderer fix (REQ-1105): a table name over 22 letters takes its own line, with "N of M lines" and the pills under it (`TableParts.tsx`, 178 → 178 lines). Example: Stock Ledger "Item-wise: aaya, gaya, bacha (100)" was 3 narrow lines.
4. Pictures: `reports-check/review72/` has 31 screens × light + dark at 360×740. Probe: 0 heroes cut, 0 past the edge, 0 titles cut.
5. Measures:
   - Q-1100: 100 %. Q-1101: results on every group-72 report with totals / stock / site figures (26; the other 5 are a search list, a single-site book, a work programme, a counts register and a project list, and are covered by the cross checks).
   - Q-1102: `check65.py` **72,181 values, 0 differ**, 0 unreachable, 628 of 629 kept (the known `salary.staff-ledger-summary` page-load case).
   - `order69.py`: 0 deviations, 0 overlaps.
   - Offline suite: **83 PASS / 0 FAIL** (live-only 46, needs-website 10, of 139). It includes p59-nav-safety and the 7 phase 64–68 checks; no tester check was edited.
   - check69 6/6 · check68 8/8 · check67 14/14 · units 205/205 · TSC 0 · lint `src app`: the same 2 old errors · writes 0 · no git checkout / reset.
6. Pending live (`/version` 404):
   - read-only `record.py` refresh (with full.operations.summary-dashboard and the 8 choice-first reports);
   - the Phase 70–72 sense checks live, marking which of NC-1…14 still hold;
   - phones `[]` / pins `[]`. No sign-in, phone or PIN touched.

## Phase 73 — Labour / Salary / Wallet / Kharch / P2 / Govt reports one by one (+ live re-run: the preview woke at ~08:40 UTC)
1. Review (REQ-1120/1121, `REPORTS-REVIEW.md` › Labour / Salary / Wallet / Kharch / P2 / Govt, `scripts/p73/review73.py`): 48 of 48 group-73 screens (100 %).
   - Page hero is what an owner reads first on 26; partly on 20 (a count first); no on 1 (Staff Salary & Advance puts its tiles after a 481-line table); n/a on 1 (P2 Party Statement, choice-first).
   - **36 weak card heroes in 29 reports** were added to WEBSITE-FINAL "needs hero hint" › PRIORITY (Phase 73). Examples: kharcha by site / month / party / day show supplier bills, not the total; payslips show gross, not residual due; Wallet Balances show opening, not current balance; Kiraya / Trip show the katauti, not the amount.
2. Sense checks (REQ-1122/1123; test-side only, never in the app; read-only): `scripts/p73/sense73.py` + `cross73.py`. Recordings: **156 pass · 24 fail · 11 skipped · 4 info**.
   - Pass:
     - Staff Salary & Advance's own two formulas on every line;
     - payslips (net payable, residual) and CTC in 5 reports;
     - TDS lines (opening + TDS − deposited = to deposit);
     - wallet (opening + aaya − gaya = closing), one wallet equal in 2 reports;
     - total cost in 9 kharcha reports;
     - P2 commission / pending / received;
     - govt receipts;
     - Kiraya / Trip / Labour bill baaki;
     - "Category Kharch = Daily Kharch + Wallet Spend".
   - New findings NC-15…NC-22:
     - NC-15 kharcha "Staff advance" 65,400.00 is in Total cost but in no tile or column;
     - NC-16 salary paid 11,87,916.08 vs 11,87,516.08;
     - NC-17 advance outstanding 39,896.64 vs 41,096.64;
     - NC-18 Staff Ledger Summary Total line off by the 2,100.00 arrears;
     - NC-19 one staff 18,000.00 vs 54,000.00;
     - NC-20 P2 pending vs excess (likely by design);
     - NC-21 TDS to deposit includes an opening of 12,000.00 (by design: "Pehle ka ₹12,000.00 bhi shamil");
     - NC-22 closing salary due −1,700.00 = arrears (likely by design: "Carry-forward arrears are liabilities…").
   - Nothing on screen changed.
3. Pictures: `reports-check/review73/` has 48 × light + dark at 360×740. Probe: 0 heroes cut, 0 past the edge, 0 titles cut. No new presentation issue, so no app code changed this phase.
4. **Live** (`/version` 401 at the end of the phase):
   - The snapshot was refreshed read-only. owner-core re-recorded 316 answers; owner-deep re-recorded 1,010 answers to 19 Dec. Also recorded: full.operations.summary-dashboard (default and `period=year`, plus its /check), `quick.people.transactions?party_types=supplier` and `p2.party-statement`. The 8 choice-first reports were recorded with their first valid choice.
   - A recorder crash (manifest written while lanes added answers) cut `manifest.json` short. I rebuilt it from the answer files (`scripts/offline-checks/remanifest.py`: 3,652 answers, 0 lost; backup in `/tmp/p73/snapshot-before`). `record.py` `save()` now writes a copy atomically.
   - The Phase 70–73 sense checks were re-run live. **All of NC-1…NC-22 still hold, with the same figures** (NC-15 is now 65,403.00 after total cost moved +3.00). On the common 19 Dec end date, the challans difference becomes **NC-23** (35,490.82 vs 34,447.62). Live results: 70: 101 / 10 fail · 71: 148 / 13 · 72: 133 / 8 · 73: 155 / 26.
   - Phones: `GET /api/owner-app-links` → `phones: []` for ST7301, WA2606 and TE3200. Pins: `GET /pins` → `reports: []` for all three. No writes; FU1750 / JO2026 / LO2600 not touched.
5. Measures and checks (on the refreshed snapshot):
   - Q-1120: 100 %. Q-1121: results on every group-73 report with totals / ledgers (43; the other 5 are 3 P2 / roznamcha lists without a total line, a choice-first statement and an empty PC period — all covered by the cross checks), on recordings and live.
   - Q-1122: `check65.py` **72,314 values, 0 differ**, 179,300 fields, 0 unreachable, 632 of 633 kept (the known `salary.staff-ledger-summary` page-load case).
   - Units 205/205 · TSC 0 · lint `src app`: the same 2 old errors · no git checkout / reset · writes 0.
   - Offline suite and order69: see 6.

### Phase 73 — live follow-up corrections (19 Dec)
- My `remanifest.py` first pointed `/catalog` at the archived `catalog-5.5.0.json` (two files carry that path). Fixed: when files share a path, the newest answer wins; `/catalog` → `catalog.json` (5.6.0). All checks below were re-run after the fix.
- Two checks pin 17 Dec data, so these 17 Dec answers were put back (live copies kept in `/tmp/p73/live-kept/`): `full.operations.checking-status` default + `period=fy` (tester check p68-dark-long-figures looks for 3,90,77,572; live is 3,90,77,575.55, +3.00 cost on 19 Dec) and `register.daily-kharch` default (check67 REQ-1009 needs an empty day; live 19 Dec has 2 kharch lines). Every other answer is from 19 Dec.
- After refresh: check65 72,314 values / 0 differ · order69 147 screens, dev [] over [], 6 WRITES [] BLOCKED [] · offline suite **83 PASS / 0 FAIL** (46 live-only, 10 needs-website, of 139) · check67 14/14 · check68 8/8 · check69 6/6 · phones [] and pins [] for ST7301, WA2606, TE3200.

## F-73b — Privacy / Account delete links + 5.6 §6–7 live checks (19 Dec 2026, website awake)
- Guide ZIP fetched again (200, 33.6 MB) → `.snapshot/guide/5.6.0c/`; `19-CHANGES-5.6.md` §6–7 read.
- Settings (Profile): "Privacy Policy" → https://sitepe.app/privacy and "Account delete karein" → https://sitepe.app/delete-account, opened in the phone browser (`Linking.openURL`). URLs in one place: `LEGAL` in `src/brand.ts` (both brands). New `src/home/LegalLinks.tsx` (35 lines); `profile.tsx` +2 lines (import + use).
- `PRIVACY.md` marked superseded (kept); STORE.md: policy + deletion URLs, Data safety = no contacts / SMS / call log / location; app.json `android.permissions` [], those permissions are in `blockedPermissions`, iOS has no usage strings, app.config.js adds none → nothing contradicts. HANDOVER.md points to the URLs.
- Live, read-only (ST7301, WA2606): Category Kharch `categories` choices fill from `applied.choices` (ST7301 Food; WA2606 Diesel, Food), id = website category key; picking sends `categories=<key>` and the website answers 200 with the "Food" chip (app UI checked on the recorded live answer: choices, pick, apply request). Inactive Parties / Data Quality are "baad me" (not on the phone, not in the catalogue); the app hardcodes neither and draws From/To only from catalogue filters. From = To: `applied.period.text` "29 Nov 2026 (Sunday)" shown in the report. Pins: `most` 8, Home caps at 8 (`shownPins`); `/pins` reports [] for all three.
- 502 re-ask: the app re-asks at most once (1 s); a 502 whose line already says "Thodi der baad dobara kholiye" (the website re-asked itself) is now shown at once, no app re-ask on top (`door.ts`, one condition, 0 lines grown; unit case added).
- Noticed (not changed): a hand-made report URL with a non-JSON `p` shows the error screen (the app itself always writes JSON).
- Results: units 205/205 · TSC 0 · lint the same 2 old errors · offline suite **83 PASS / 0 FAIL** · phones [] and pins [] for ST7301, WA2606, TE3200 · writes 0 (GETs + sign-in only) · FU1750 / JO2026 / LO2600 not touched · no git checkout / reset.

## Phase 74 — logic & results wrap-up + the final website list (19 Dec 2026; website asleep, `/version` 404 → offline on the 19 Dec live recording)
1. `/app/memory/product/WEBSITE-FINAL.md` rewritten by `scripts/p74/final74.py` (items in `items74.py` / `asks74.py`): a 10-line Hindi-English summary to paste, then
   (1) **20** numbers that disagree (NC-1…NC-23 minus the 3 proven by-design; 7 high), each with report A / report B figures, difference, dates, the website's own words, live-confirmed 19 Dec 2026, priority, ask;
   (2) **149** hero hints (93 table columns + 56 page-hero tiles: 16 named + 40 reports whose first tile is a count);
   (3) **60** open targets (report → card → catalogue report); (4) **26** other asks P-1…P-26 (was P63–P72, P70-1 `hero: true`).
   Explained by website text (kept, no ask): **6** (NC-8, NC-11, NC-21, E-1…E-3); not compared (different periods): 5; done (not asks): **10** (W-49…W-54, Category Kharch choices, As-on reports, one-day period text, pins ≤ 8, legal links).
   The old Phase 63–73 list is kept whole as `WEBSITE-FINAL-sources-p63-73.md`; its full "no hero hint" and "no open" lists are appendices A / B.
   Q-1140 `scripts/p74/lint74.py`: 261 items, **0 missing** report id / figures-or-target / priority (a mutated copy with 2 removed fields → 2 found).
2. `CROSS-REPORT.md` (`scripts/p74/cross74.py` + `write74.py`, test-side): A — 54 shared figures × every report (value, period, recorded date, match, NC link; 11 differ, all linked: NC-4/5/6/9/12/13/16/17/22/23);
   A2 — 31 per-name pairs (8 differ: NC-10, NC-11, NC-19); B (Q-1141) — **149 of 149** money tile labels that show in 2+ reports listed with every report's value (100 %).
3. App fixes:
   - REQ-1143: a hand-typed `/report/<id>?p=…` that is not a JSON object of plain values (`date_from=…`, `{bad`, `[1]`, `%`, `%E0%A4`) opens with default filters and the line "Link me galti thi, default filter lagaye"; no error screen (`src/report/linkParams.ts`, 8 unit cases; rig check 5 / 5, a good link shows no line).
   - REQ-1144 / Q-1142: when the end of a list makes the next page load by itself, the first line below the title bar is noted and the list is put back so it stays where it was (`src/report/keepPlace.ts`; FlashList's built-in keep-position is off for the report list because it drifted about one line, 76–120 px, when a paged table sits above the place being read, e.g. Payments Register → By bank). Measured by `scripts/p74/jump74.py` on 6 lists × up to 3 load-mores (Staff Ledger Summary, Payments Register, Bills Register, Stock Ledger, Payment Status, Bank Book): see 5.
4. Sense checks re-run on the latest recordings (19 Dec): Finance (p70) 101 pass / 10 fail / 5 skip / 3 info / 1 n/a · Bills-Payments-Parties (p71) 148 / 13 / 13 / 3 · Sites-Projects-Stock (p72) 133 / 8 / 4 / 2 · Labour-Salary-Wallet-Kharch-P2-Govt (p73) 155 / 26 / 11 / 3. Same as the 19 Dec live run; every fail maps to an NC or an explained item.

## Phase 75 — dark, accessibility, speed, full regression, sign-off (started 19 Dec 2026; website asleep)
- Phase 74 load-more measure (jump74.py, 6 lists × up to 3 loads): 6 / 6, max 1.4 px.
- Fixes so far: chips' tap areas 44 tall (× 44 × 44; the 32 px pill looks the same) — `Chips.tsx` (REQ-1162); the facts sheet's scrim has role button + name "Close" — `Sheet.tsx` (REQ-1161); the header shrink is instant under reduce motion (`headShrink.ts`, `ReduceMotion.System`; press scale / glow already instant via `useReducedMotion`) (REQ-1164).
- Scanners: `scripts/a11y/contrast.mjs --reports k/N` (147 screens: top, one screen lower, facts sheet; light / dark); `scripts/p75/names75.mjs` (roles, names with the figure, 44 px targets, cut heroes, chip overlap; `--scale 1.3`).
- Note: the container restarted mid-run (all of /tmp wiped, runs killed); runs restarted.
- Q-1160 contrast (`contrast.mjs --reports`, 4 shards per theme, snapshot answers, 390 × 844): 147 screens × (top + one screen lower + facts sheet) = 441 views per theme, 6,677 texts each; **below AA: light 0, dark 0** (lowest light 4.96:1 "Advance to Supplier" on Current Status; dark 5.65:1).
- Q-1161 names / REQ-1162 targets (`names75.mjs`, 147 screens + facts sheet, light): tappables without role or name **0**; a card / line / chip whose name leaves out its shown figure **0**; under 44 px: "Yeh report kya batata hai" (189 × 32, 137 screens) and Table view (106 × 30, 95 tables) → fixed: `Explain.tsx` row 44 tall (line still 32: −6 margins), `TableParts.tsx` Table view pill inside a 44 tall tap area (+ name); chips' tap areas 44 (see above).
- REQ-1163 large text 1.3× (10 worst-clutter reports): hero figures were cut ("₹1,37,44,9…") because the web fit measured before the bigger text was drawn → `Txt.tsx` measures again on the next frame; Salary Register at 1.3×: every figure whole (scrollWidth = clientWidth).
- Regression found in Phase 74's keep-place (check65, 4 screens: facts sheet "never drawn" / place not kept): the putting-back fought the harness's own scrolling and pages loaded in a cascade at the end of a list. `keepPlace.ts` now: keeps the line in the middle of the screen (what is read), stops when the person scrolls, and one page per arrival at the end (the next waits for a scroll). check65 on the 4 screens: 3 / 4 at once, Payment Status line kept exactly (anchor 0 px).
- Harness after the fixes (`check65.py`, 6 shards, snapshot): 147 screens, 139 answered, **72,302 values, 0 differ**, 179,281 fields, sheets 631 / 631 kept place, 0 unreachable, 0 bad, writes [].
- Offline suite run 1 after the fixes: 82 / 1 — `p67-tables-sticky-grid` ("grid did not slide"): the pinned head's Table view tap area (44 px) hung over the first line, so the sideways drag started on the pill. Fixed: in the pinned head the extra area goes up (`hitUp`), never over the lines; the check passes alone.
- Order / overlap (`order69.py`, 6 shards): first run flagged the ⓘ row's new 44 px area over a wrapped "N cards open aage" on 6+ screens → `Explain.tsx` rowGap 12; re-run: 147 screens, 139 answered, **order deviations [] · overlaps []**, 564 blocks, 6 WRITES [] BLOCKED [].
- Q-1162 open speed (`scripts/p75/open75.mjs --prod`, the minified web export, CPU 4×, 20 reports, open → first figure drawn): **median 572 ms**, worst 994 ms (Must 900, Plan 500); Bank Book is choice-first (shows its bank prompt, no figure) so 19 counted. The dev preview at 4× is slower (median 1,693 ms; not a release measure).
- Q-1163 scroll (`scripts/p67/fps67.mjs`, Audit Trail 2,000 lines): CPU 1× 60 fps; **CPU 4× median 53.6 fps** (51.1 / 53.6 / 54.3; Must 50, Plan 58 not met); paging keeps the place (0 px on 8 pages); heap after 5,000 lines 43.1 MB. Its "heads" line said WRONG only because the script had the 17 Dec total (51,861) written in; the 19 Dec recording says 52,079 — the script now reads the total from the recording.
- REQ-1164 reduce motion (`scripts/p75/calm75.mjs`, Payments Register): header heights while folding — reduce motion **[52] (one step)** vs motion on 64 → 52 in 8 frames; a pressed line — reduce motion **2 states (1 → 0.98 at once)** vs 16 spring frames; the tap still opens the entry (/entry).
- Names / targets re-run on the final code (`names75.mjs`, 147 screens + facts sheets): 4,495 tappable elements; **without role or name 0 · name without its figure 0 · under 44 px 0 · hero cut 0 · chips overlapping 0**. Large text 1.3× on the 10 most cluttered reports: the same five all 0.
- REQ-1165 `SIGN-OFF-REPORTS.md` (`scripts/p75/signoff75.py`): 10 before / after pairs (the 10 most cluttered at Phase 64; light + dark; `reports-check/signoff75/{before,light,dark}`), clutter of those 10: median **20.0 → 8.7** (Staff Salary & Advance 66.5 → 12.0); what is tappable (facts sheet on every card / line; › with the website's `open`: 95 of 1,382 cards, 1,507 of 17,732 first-page lines); what waits for the website (WEBSITE-FINAL: 20 NC · 149 hero hints · 60 open targets · 26 asks; 6 explained, 10 done).
- Final checks on the final code: units **213 / 213**; TypeScript 0; lint the same 2 old errors; offline suite **83 PASS / 0 FAIL** (46 live-only, 10 needs-website, of 139; no tester check edited).
- Harness on the final code (`check65.py`): 147 screens, 139 answered, **72,302 values, 0 differ**, sheets 631 / 631 kept place, 0 unreachable, 0 bad, writes [].

## F-75b — website list by URL (DEV / preview only)
- `scripts/share_website_final.sh` copies WEBSITE-FINAL.md to `public/website-final.md` and zips it with CROSS-REPORT.md to `public/website-final.zip`; the Expo dev server serves both on the preview (curl: 200 text/markdown 145,821 B identical to source; 200 application/zip, 2 files).
- `scripts/release_check.sh` moves `public/website-final.*` aside for its Android export, restores after, and FAILS if "website-final" appears anywhere in the export (ran: OK; guard proven by a planted file). No app code changed.
- `/app/memory/product/WEBSITE-FINAL-PASTE.md` written (2,645 chars).

## Phase 77 — tabs segmentation, filters & results, LIVE (started 20 Dec 2026 02:15 IST; website awake, /version 401)
- Snapshot refreshed live: `record.py owner-core` (316 answers re-asked) + `wa2606`.
- `scripts/p77/web77.py` (curl GETs): 147 screens (105 main + 42 views), 784 shown filters; default + one strong non-default value (+ a second when the first changed nothing). Dates go as the period panel sends them (both ends; As-on only To). 780 / 784 tried (Universal: 18 filters go with POST /universal/books — the website refuses them on GET, by design; not sent). WA2606 Category Kharch 5 / 5.
- Lesson: the app's sign-out (POST /sign-out) ends every session of that person (the curl token turned 401) → phone runs do not sign out; one sign-out at the very end.
- The website's answers changed during the run (columns gained `hero`, tiles gained `open` — WEBSITE-FINAL items being done), so phone77 compares the phone's answer with a website answer read at the same moment.
- `scripts/p77/phone77.py` (live phone, 3 shards): per pair opens `/report/<id>?p=…`, checks asked params, answer = website's, first page drawn = answer, chip "Label: text"; per screen the panel rows = catalogue shown filters in order, gate card on choice-first reports.
- TABS-MAP (`scripts/p77/tabs77.py`, live catalogue): Home 82 lines, Bill 6, Payment 5, Checking 1, All Reports 156, 13 stories. Found 2 and fixed: Payment tab had lost Outstanding Receivables (now a दिखाओ view; `src/Hub.tsx` → `specIndex`), Ledgers story had lost Loans Register (`src/content.ts storyReports`: a view alone when its report is not in the story). Re-run: 0 differences, 0 duplicates. Live phone: Payment shows the 5th tab and asks `/reports/outstanding.receivables` (200); Ledgers story shows Loans Register. Units 213 / 213.
- Extra (`extra77.py`, live phone): 2 sites on 5 Site reports, period month / year / fy + a custom range on 5 dated reports (all match, chips "Period: This Month" …); panels: Project Overview only Site; As-on reports only To (+ their own filters).
- One-end dates (`oneend77.py`, 260 asks): stock-ledger with only To → website 500 "Internal server error"; cash-day-book only To → 400 "Invalid ledger date range"; company-insights one end → 400 "choose both dates".
- Phone pass (`phone77.py`, 3 shards live + WA2606): **785 of 789** (report, filter) pairs opened on the phone with a non-default value (99.5 %; not opened: Universal unit / sections / order and Roznamcha categories — no non-default value exists); **785 matched**: the phone asked exactly those params, its answer = the website's read at the same moment, first page drawn = answer (0 differ), chip = the website's "Label: text". 7 needed a second look: `outstanding.payables` and `full.operations.audit-trail` give lines of equal value / a row's site names in another order on every other read (the website's own order; 8 reads) → WEBSITE-FINAL P-55. Panels = catalogue on all 148 screens; 8 choice-first gates shown; 7 As-on reports only To.
- Inert filters (`web77.py`): 50 (report, filter) pairs on 25 reports gave the default answer for both strong values; 24 reports listed as "inert filter" P-27…P-50 (ledger "Newest first" left out: 1 line cannot show an order). Also P-51 stock-ledger only-To 500, P-52 cash-day-book only-To line, P-53 company-insights one end, P-54 Roznamcha categories without choices, P-55 unstable order. WEBSITE-FINAL 26 → 55 asks; item lint 0 missing fields; `share_website_final.sh` re-run (URL 200, same file); WEBSITE-FINAL-PASTE counts updated (2,759 chars).
- End: phones [] and pins [] on ST7301, WA2606, TE3200; every session of this phase signed out with POST /sign-out (all 4 tokens now 401).
- Badge (`badge77.py`, live phone): one filter typed / toggled in the panel then Apply, on 24 reports: badge "1", chip = website's, asked = value, answer = website's on 23; Universal Report has no Filters pill (its book maker sends them by POST) — expected.
- Offline suite (refreshed recording): 87 PASS, 1 FAIL, live-only + needs-website the rest; p74-bad-link-default not runnable (the tester's check has no .meta.json). FAIL p68-dark-long-figures looks for 3,90,77,572 on Checking Status; the refreshed recording has 3,90,77,575.55 (live data moved) — not an app change; tester check not edited.
- Harness on the refreshed recording (`check65.py`, 6 shards): 147 screens, 139 answered, **72,318 values, 0 differ**, sheets 633 / 633 kept, 0 unreachable, 0 bad, writes []. Units 213 / 213, tsc clean, lint 2 errors (the same 2 as before).
- End (again): phones [] and pins [] on ST7301 / WA2606 / TE3200; all sessions signed out (POST /sign-out 200).

## Phase 76 — visual hierarchy & finishing (presentation only), started 20 Dec 2026
- Before shots (snapshot, 390 × 844, light + dark): `reports-check/audit76/before/` via `scripts/p76/shots76.mjs` (10 reports + 7 tab screens + plus sheet, filter panel, facts sheet).
- Website tile tones are its 8-colour rotation (navy, teal, blue, green, purple, rose, gold, slate by position: 195 of 240 tile blocks exactly) → position, not meaning.
- Shared renderer: `src/report/tileLook.ts` (hero pick: website `hero` hint, else first money tile, in the page's first tiles block; count / number tiles → chip row; accent only by meaning: a website green / rose / gold that breaks the rotation, else negative → rose, else none; zero muted), `src/report/TileChips.tsx` (count chips, same testIDs and taps), `Tiles.tsx` (hero full width 34 px, no min height, figures level in a row, 4/8/12/16/24 spacing), `format.ts` (`deIso`, `cap`, `periodLine` "1 Apr – 20 Dec 2026"), header uses `periodLine`. Harness mirror: `fmt.py de_iso / cap`, anatomy65 tile label `cap`.
- (/tmp was wiped mid-phase; `scripts/p76/screens76.json` now keeps the 147-screen list.)
- DOM scan (`scan76.mjs` + `look76.py`, 147 screens, light): 136 screens with tiles; raw ISO dates 0 (also `deIso` on tile labels / subs, filter chips, facts blocks); accents not traceable to the answer 0 and negatives not toned 0 (count chips carry a small tone dot when they have meaning); hero not the largest figure above the fold: 1 — `quick.sites.unchecked-control`, where the website puts its tiles after the table (order kept).
- Capital first letter also on card column heads, Table-view heads and a card's second-line label ("Net receipts: …"); unit test p65 updated for it, new `tests/unit/p76.test.ts` (hero / chips / meaning / cap / deIso / periodLine): units 216 / 216.
- Dark DOM scan: same as light (0 ISO, 0 untraceable accents, 1 website-order hero case).
- No hero when a page's first tiles block has no money tile (a lone count is a chip; Site Performance read as an empty card). Only a negative figure is rose; a website rose / green / gold stays on the edge; a negative hero gets the rose glass. Tiles 12 / 16 padding; long table titles one step smaller.
- DOM scan on the final code (light): 147 screens, 136 with tiles — raw ISO 0, untraceable accents 0, negatives not toned 0, hero not largest 1 (`quick.sites.unchecked-control`: website tiles after its table → WEBSITE-FINAL P-57).
- Critique (`reports-check/audit76/CRITIQUE.md`, anchored rubric, vision review): 30 shots, all ≥ 7 (lowest 7.10), median 7.83 — Plan 8.5 not met; Bank book light 6.75 → 7.10 (H 5 → 10), dark 8.50; Party Summary 9.17 / 8.70.
- WEBSITE-FINAL: P-56 tile tones are a position rotation, P-57 unchecked-control tiles after table (57 asks, lint 0 missing); shared again.
- Hisse jump: the long jump lands on its heading again now that tiles are shorter (`useJump` re-aims once after 700 ms; p69-hisse-compact-header PASS, "JUMP 0->3570 sec=Cumulative").
- Final: harness 147 screens, 72,318 values, **0 differ**, sheets 633 / 633, writes []; DOM scan dark = light (0 ISO, 0 untraceable accents, 1 website-order hero case); units 216 / 216; tsc clean; lint 2 errors (unchanged); offline suite 87 PASS, 1 FAIL p68-dark-long-figures (data drift 3,90,77,572 → 3,90,77,575.55 in the recording, tester check not edited), p74-bad-link-default not runnable (the tester's own check has no .meta.json — not an app script, not created); phones [] / pins [] on ST7301 / WA2606 / TE3200, sessions signed out.

## Phase 78 — website's answers used, re-check (20 Dec 2026)
- Snapshot refreshed live first (owner-core + wa2606): answers now carry `as_of` (139 screens), 184 hero markers, 152 `open`s.
- as_of → "Abhi ka · 20 Dec 2026, 2:05 PM" (12-hour, the website's IST wall clock) once, under the filter chips (moved from the footer) — `AsOf.tsx asOfText`.
- Hero markers: `columns[i].hero` first in `anatomy.rowParts`; a tile `items[i].hero` wins in any tiles block (`tileLook`); harness mirror `anatomy65` uses the column marker.
- Opens: whole-table `block.open` → every line opens that report with the open's params (`ReportBody` rows; mirror in anatomy65). `scripts/p78/open78.mjs` (snapshot phone, 147 screens): **152 opens (143 tiles + 9 tables), 151 open the target with exactly the open's params**; 1 = Audit Book "Bank book" tile → bank-book without `bank` (bank-book needs a bank: its choose-first card shows) → WEBSITE-NEXT.
- expense.summary: the website's "Supplier advance — total me nahi (bill aane par kharcha banega)" table is its own section (a rule above, a "total me nahi" badge beside its name, `src/ui/Badge.tsx`); its `age_days` > 30 shows in the rose tone (table view); website order kept. `_note` is now the facts sheet's last line (after Technical); margin null → "—" and *_count chips already followed the website's kinds.
- Hero markers: 184 in the 20 Dec answers; tiles 52 / 52 drawn as the hero (DOM scan, 38 px), columns via the harness (row figure = the marked column).
- Live: the preview went to sleep (~14:40 IST, /version 404) during the cross-report source refresh; 121 of 128 cross-report sources already were 20 Dec answers. CROSS-REPORT regenerated: the same 11 places differ — each one the website explained. NC verdicts: resolved 4 (NC-1, 2, 15, 18 — arithmetic checked on the 20 Dec answers), explained 19; WEBSITE-FINAL gets an "Answered 20 Dec" state table (history kept); WEBSITE-NEXT.md: NC-24 (Audit Book → bank-book open without bank) + P-56 / P-57 still open + 2 not-checked 404s.
- Final: harness 147 screens, 72,440 values, **0 differ**, sheets 634 kept (7 screens re-run after the mirror skipped block.open on Total lines — the app never opens a Total line), writes []; units 216 / 216; tsc clean; lint 2 errors (unchanged); offline suite 86 PASS, 2 FAIL — both from the website's new answers, not the app: p68-dark-long-figures (3,90,77,572 → 3,90,77,575.55) and p66-chevron-drill (Total Party Dues tiles "TDS (to Govt)" and "Loan interest due" now carry website opens, so their chevrons are right); p74-bad-link-default not runnable (tester's check without .meta.json).
- Blocked: the preview went to sleep (/version 404) at ~14:40 IST → WA2606 Check everything and the p70–p77 live sense checks not re-run live; the record tokens (ST7301, WA2606) could not be signed out and phones / pins could not be read — run `python3 scripts/p77/end77.py --sign-out` when /version is 401 again.

## Phase 79 — liquid-glass segments, orbs & cards (20 Dec 2026)
- Live: preview asleep at start (`/version` = static preview page, 404 on the API) → no live step, no sign-in this phase.
- Pockets 1–12 (presentation only): `glass/Droplet` (raised clear droplet lens: thick-edge body, upper-left specular arc, highlight blob, glow crescent, iris rim — SVG once, no blur); `glass/Mag` (label magnified 1.1× under the lens, instant on reduce-motion); `SlidingBubble` = droplet, one 280 ms glide + soft stretch (no spring tail) — used by दिखाओ, period presets, Checking views / types, every `Segmented`, the tab bar (its local Magnify → `Mag`); `LiquidTabs` now sit on one glass track with hairline cuts; `LensSwitch` (2-choice lens control, one tap flips, keeps the old testIDs) for Settings Light / Dark and Cards / Table; `GlossPill` (glossy meaning-colour pill) for the Naye "★ Important" heading; `LiquidOrb` (glass sphere + liquid + wave + bubbles + glow, wave drifts once 1.2 s then static) on Home grid cards, All Reports group head cards (`home/GroupHead`, group palette / existing icons via `home/groupLook`) and website-percent tiles (`report/TileBar`, level = the website value capped 0–100, number unchanged); Pinned = clear glass bubble row (max 8, sideways). Dark ground = one pre-rendered aurora still (`assets/silk/aurora_dark.webp`); Light other screens on sky silk.
- Pockets 13–20: Naye Important cards get liquid orbs (palette / existing icons, 52 px); lens 12 px wider than its word; `useShown` (lens moves on the tap, the screen's change runs as a transition); droplet glint; dark aurora 0.6 under the 0.35 veil (p28 calm contrast back to ≥ 4.57); new testIDs never share an old prefix (`lens-<prefix>`, `orb-<id>`); Light / Dark = sun / moon segments (the "Light" / "Dark" word stays beside it, as p4 expects).
- Measured: harness (check65, 6 shards, snapshot) 147 screens, 139 answered, **72,440 values, 0 differ**, sheets 635 / 635, 0 unreachable, 0 bad, writes []; units 216 / 216; tsc clean; lint app + src 2 errors (the same 2); offline suite: full run 82 checks — 9 failed on the first build of this phase, all re-run after the fixes PASS (p28-chips-calm-contrast, p28-reduce-motion, p37-dikhao-chooser, p37-live-grid-catalog-tiles, p37-live-roles-checker, p38-live-naye-section-story, p38-naye-fixtures, p4-dark-filter-shots, p62-live-reask-transient); still failing = the 2 known website-data ones (p66-chevron-drill, p68-dark-long-figures), checks not edited.
- Contrast (contrast79.py on 30 word crops under the lens / on orb cards / glossy pill / group heads, light + dark): 0 below AA (lowest median 5.16).
- NOT MET / NOT DONE at the 40-min stop: All Reports fps at 4× CPU = **37 / 38** (light / dark, Must 50) — no before-number taken, cause not isolated; lens settle (20 taps on Checking types, 1×) median **490 ms** (Must 350; the glide itself is 280 ms — the screen's re-render after the tap holds frames; period-preset taps not measured, the filter panel locator did not open); vision critique of the 8 side-by-side pairs not run (pairs in `reports-check/audit79/pairs/`, made before the last orb / lens tweaks).

## F-79b — All Reports speed, lens settle, vision review (20 Dec 2026)
- Preview asleep (API 404) → no live step, no sign-in.
- fps at 4× CPU, scrolling All Reports (scripts/p79/measure79.mjs; flags were temporary, dev-only, `globalThis.__P79`, now removed): pre-79 rows + plain group words (the old look) **37**, Phase 79 **38** → the list was already below 50 before Phase 79. Cause found by elimination: the content of each cell (blank cells 59, one word per cell 57); group heads with the SVG orb cost ~6, line rows the rest; aurora, header blur, chevron, drawDistance ≈ 0.
- Fixes: `home/ReportItem` (memoised cell; a line = plain Pressable with a static press look, no per-row Reanimated styles; Stagger only on the first 8 at first paint; the repeated group tag dropped — the head card names the group); `GroupHead` memoised, no gradient layer; its orb = `ui/OrbImage` (one pre-rendered PNG per tone × theme, `assets/orbs/`, made by `scripts/p79/orbs79.mjs`) + the existing icon; `LiquidOrb` without wave = one SVG, no animated view, memoised; `Txt` flattens its style only when it must fit. all-reports.tsx 226 → 197 lines.
- **fps after: 47 light / 48 dark (Must 50 — not met).**
- Lens: glide 260 ms (+ stretch 100 + 160); selection shows at once (`useShown`); a `heavy` change (Checking types / views, दिखाओ) starts after the glide as a transition; a cheap one (filter panel draft) lands at once (Apply right after a tap — p6-custom-compare-blocks caught the deferred version). 15 taps: **period presets median 325 ms (p90 358) ✓; Checking types median 358 ms (p90 390) — Must 350 not met** (the Checking screen's work after the glide still lands on the last frames).
- Vision review (reports-check/audit79/CRITIQUE.md, 8 pairs): ref1 6.0 / 4.0, ref2 6.3 / 6.0, ref3 8.7 / 7.0, ref4 7.5 / 7.2 (dark / light) → **median 6.65; 4 of 8 ≥ 7** — Must / Plan not met; weakest = the light lens on pale silk and the ref2 pair (website percents negative → empty orbs). A small light-lens tweak (thicker cool edge, stronger shadow) went in after the review, not re-scored.
- Regression: harness 147 screens, 139 answered, **72,440 values, 0 differ**, sheets 635 / 635, writes []; units 216 / 216; tsc clean; lint app + src 2 errors (same 2); offline suite: full run under load had 8 FAIL — re-run alone all PASS except the 2 known website-drift ones (p66-chevron-drill, p68-dark-long-figures; checks not edited).

## F-79c — Phase 79 polish (20 Dec 2026)
- Preview asleep (API 404) → no live step, no sign-in.
- Lens (ref 1): Light segment track = cool teal-grey frost (`Track seg`); droplet = bright clear body, crisp white top highlight (+ soft shadow line under it in Light), inner refraction ring, white rim, stronger drop shadow, taller (58–60 over 42–44); Dark = thicker specular arc, white rim light, deeper shadow with a blue glow. Selected word 1.1× (Bold in fixed-width segments; every chip SemiBold in sliding rows so choosing never re-sizes a chip — that re-size was what held the Checking lens).
- Orb (ref 2): drawn level 10–88 % (empty stays empty) so a full / capped value still shows its wave top; lighter wave band; 5 bubbles; pre-rendered list orbs re-made (`scripts/p79/orbs79.mjs`). Ref 2 pair now on a positive website percent ("Bills as % of Net Receipt").
- All Reports rows: chevron = one view (no SVG), needs tag without its wrapper view. fps at 4× CPU: **45 light / 48 dark** (F-79b 47 / 48). Today's ceiling with every cell blank is only 47–49 (it was 59 in F-79b on the same code path) — the remaining cost is FlashList's own scroll work in the dev bundle (React dev `createElement`), not the rows; scrollEventThrottle, drawDistance, shadows, Pressable, chevron each ≈ 0. Must 50 not met.
- Lens settle (15 taps): **period presets median 294 ms (p90 311) ✓; Checking types median 305 ms (p90 510 — one chip still re-lays out when its list lands) ✓ median.**
- Vision review re-score (CRITIQUE.md): ref1 6.5 / 4.0, ref2 7.5 / 6.0, ref3 8.5 / 6.5, ref4 7.8 / 7.0 (dark / light) → **median 6.75, 4 of 8 ≥ 7** — Must / Plan not met; scorer drift ±0.5–2.5 on unchanged pairs.
- Regression: harness 147 screens, 139 answered, **72,440 values, 0 differ**, sheets 635 / 635, 0 unreachable, writes []; units 216 / 216; tsc clean; lint app + src 2 (same); offline suite run alone: 82 checks, FAIL = p66-chevron-drill + p68-dark-long-figures (website drift, left) + p28-elastic-pull (pull-string fade timing) which passes re-run alone.

## F-80 — website's 21-JAWAB answers, live (20 Dec 2026, ~10:13–10:45 UTC)
- Start: `end77.py --sign-out` → phones [] / pins [] for ST7301, WA2606, TE3200 (all 200); the 3 sessions signed out (200). The token cache `/tmp` was then emptied (its tokens were signed out) so the next read signs in afresh with the stored creds (never guessed).
- Guide ZIP 200 (33.6 MB) → `.snapshot/guide/5.6.0d/`; `21-JAWAB-5.6.md` read.
- Live (scripts/p80/live80.py, GETs only): NC-24 ✓ (Bank Book check → `full.financial.bank-reconciliation` 1 Apr – 20 Dec, 200); R-BUG-655 ✓ (Daily kharch 3.0 = 3.0, P2 commission 7,290 = 7,290 via date_from 1900-01-01); P-57 ✓ (note → tiles → table); company-insights.expenses / .loans 200 / 200; supplier advance 23 rows (oldest 22 days, so the exact-30-days rule is not observable).
- App (presentation only): `periodLine` — a 1900-01-01 start shows the website's text if it has no "1900", else "Shuru se – <to>" (header line + embedded period line now both use it); the filter panel's date field shows "Shuru se" for that date. Params sent unchanged. Unit test `tests/unit/f80.test.ts` (3). Screen check: `reports-check/p80/daily-kharch-1900.jpg` ("Shuru se – 20 Dec 2026", Daily kharch ₹3.00), `unchecked-control.jpg`.
- Check everything (job, read-only): ST7301 147 / 147 (31 s), WA2606 147 / 147 (6 s), both ok; not-ok lines only "nothing to compare".
- Snapshot refreshed live (FORCE, SINCE): owner-core 316 answers (non-200 = the known 3: quick.people.transactions 400 without a party, roznamcha-categories list 404, /home 404), wa2606, plus the 3 drill targets above. Test-side note: the rig answers an unrecorded ask with a nearby recorded answer (it showed Bills Register for an unrecorded Daily Kharch ask) — record a target before screenshotting it.
- Sense checks p70–p73: ST7301 same known items (NC-1/2/4/6/10/14/19/20…, all explained); WA2606 (`SNAPCO=WA2606`): 3 — 2 new on `lender-statements` (→ NC-26, sign of Repaid) + the known register.loans ↔ loan-interest basis. CROSS-REPORT (ST7301): 54 shared, 11 differ = unchanged.
- WEBSITE-NEXT.md rewritten: NC-24 resolved, P-57 resolved, P-56 unchanged; new NC-25 (target period text says 1900), NC-26 (Repaid sign, WA2606).
- Harness: 147 screens, 139 answered, **72,440 values, 0 differ**, sheets 635 / 635, writes []; units 219 / 219; tsc clean; lint app + src 2 (the F-79c unused `colors` warning removed).
- Offline suite run alone (152 checks; snapshot answers): PASS 91, FAIL 5, live-only 46, needs-website 10. p66-chevron-drill and p68-dark-long-figures now PASS on today's data. The 5 FAILs, checks not edited:
  - p65-facts-sheet, p67-tables-sticky-grid, p74-bad-link-default (`row-b-2-r0` on quick.people.staff-advance) and p68-notes-pct-bars (`block-b-3`): website block-order drift — the 21-JAWAB §4 change (note → tiles → table) moved staff-advance's table from block 2 to block 3 (blocks now note, note, tiles, table, table).
  - p77-home-bubbles-orbs (new tester check, 20 Dec 03:38): reads the ids the moment `home` is visible; Home shows its skeleton for ~0.2 s first (`scripts/p80/home80.mjs`: 0 orbs at 410 ms, 14 orbs / 7 grid / Naye at 603 ms). A race in the check, the orbs are there.
- END: the preview went to sleep at ~10:52 UTC (`/version` static page, API 502) before the closing sign-out. **Still open: ST7301 and WA2606 sessions from this pocket** (TE3200 not used after the opening sign-out). When `/version` answers 401 again: `python3 scripts/p77/end77.py --sign-out` → phones [] / pins []. The opening check (10:13) was phones [] / pins [] for all three.

## Phase 80 — light-theme lens + All Reports scroll speed (20 Dec 2026)
- Light lens (REQ-1260): new `ui/glass/DropletLight.tsx` (drawn once as SVG, no blur) — clear centre, milky thick edges, crisp white rim brightest on top, white gloss cap, top-left specular streak, inner refraction ring deepening toward the bottom, teal caustic, cool outer outline; soft drop shadow = the lens view's own shadow; `Droplet` hands Light to it (Dark branch unchanged, 71 → 61 lines). Light segment track `rgba(86,128,142,0.3)` (visibly darker than the silk). Label 1.1× + Bold (fixed segments) / SemiBold (sliding rows), as F-79c.
- Vision review, 3 runs each (`reports-check/audit80/CRITIQUE.md`): **Light 4.0 → 6.0 median** (6 / 6 / 5; Must 6.5 not met); **Dark 6.0 median** (3.7 / 6 / 8; ≥ phase 79).
- All Reports (REQ-1262): profile (`scripts/p79/prof79.mjs`, now prints inclusive time per component) → the remaining scroll cost is FlashList's own `ViewHolderCollection` re-render (React dev `createElement`), not the rows; maxItemsInRecyclePool and drawDistance ≈ 0. Rows: one shadow per card (OrbImage lost its own glow shadow), no per-row SVG (chevron = a view, head orb = PNG), memoised items. **fps at 4× CPU, 3-run median: start of phase 59 light / 58 dark (same code as F-79c's 45 / 48 — that run was on a slower machine) → after 56 light / 58 dark** (Must 50 ✓, Plan 55 ✓).
- Regression: harness 147 screens, 139 answered, **72,440 values, 0 differ**, sheets 635 / 635, writes []; units 219 / 219; tsc clean; lint 2 (same); **offline suite (155 checks, nohup, alone): PASS 99, FAIL 0**, live-only 46, needs-website 10.
- Website: the API answered 401 (awake) at the end → `end77.py --sign-out`: ST7301, WA2606, TE3200 phones [] / pins [], 3 sign-outs 200 (this closed the 2 sessions left open by F-80). No website sign-in was otherwise needed (all checks on snapshot answers).

## Phase 81 — delight moments (20 Dec 2026)
- New `src/delight/`: haptic (expo-haptics ~58.0.8, native only), greeting (+ Greeting on Home, name = website /version person, else sign-in answer), cheerStore + Celebrate (pending → 0: burst + "Sab check ho gaya", per company / website day, only a "had pending" flag + the day stored, no count), Splash (pull droplet splash) + ElasticString stretch, usePull (report pull to refresh = the report's own "Dobara" re-read, native), Ripple (file chip ready), Pop / Landing (pin pop in place on the report, bubble springs into Home's row), GlassArt (SVG glass droplet) + NoPins, DiyaGlow (Darshan → Home, 850 ms, once per sign-in).
- Home first paint baseline (before any change, 10 opens dev, app's own time): 477 ms median.
- Evidence so far: greeting 9/14/18/22 h ✓; cheer fixture open 1 (4,457) none → open 2 (0) one burst → open 3 (0) none ✓; glow 875 ms, not again after a tab hop ✓.
- Empty states (REQ-1285): GlassArt (one SVG glass droplet + icon, light / dark from the theme, no PNG) on All Reports no-result ("Koi report nahi mili" + "Koi baat nahi — doosra shabd likh kar dekhiye"), All Reports none (website text + fix kept; kind line only without a fix), Checking nothing pending (the guide's line kept + "Sab saaf hai — aaram se chai pijiye"), Home no pins (compact NoPins row, only when the website sends `pinned` and it is empty).
- Pin (REQ-1283): after `PUT /pins` answers, the report's pin button pops (ring, tick) — Home is not on screen there — and the new Home bubble springs into the Pinned row the next time Home is in view (fixture answer in the browser, nothing sent). File ready (REQ-1284): teal ripple on the chip + success haptic (fixture file). Tabs / "+" (REQ-1287): icon spring (Mag `spring`) + light haptic. Haptics = expo-haptics ~58.0.8, native only.
- Reduce motion (REQ-1288, `scripts/p81/reduce81.mjs`): no glow; burst = pill shown at once, 0 moving drops, gone at 2.2 s; splash 0 frames.
- Measures: Home first paint (app's own time, 10 cold opens, dev) **477 → 483 ms (+6; Must 50, Plan 20 ✓)**; All Reports 4× CPU **59 light / 58 dark** ✓; DOM number scan (`scan81.mjs`: Home, Home + burst, All Reports, Checking, Tax Summary) **0 of 357 not traceable** ✓; glow 874 ms ✓.
- Regression: harness (check65, 6 shards, snapshot) 147 screens, 139 answered, **72,440 values, 0 differ**, sheets 635 / 635, 0 unreachable, 0 bad, writes []; units **236 / 236** (+17 p81); tsc clean; lint 2 (same); **offline suite (nohup, alone): PASS 99, FAIL 0**, live-only 46, needs-website 10, of 155 (checks not edited). Existing files changed with no line growth.
- Evidence: `reports-check/delight81/` (greet-9h / -22h, strip-cheer, strip-burst, strip-glow, pull-home / -report stretch + splash strips, strip-pin-report / -home, strip-file, empty-* light + dark).
- Website: not used this phase (everything on snapshot answers + in-browser fixtures) → no sign-in, nothing to sign out.
- Not done / notes: Q-1280 "maza aaya" is the owner's to judge; the bubble does not fly across screens (pin happens off Home → pop + land, the REQ's "or" branch); construction-book file chips (BookFile) have no ripple; web preview has no pull gesture or haptics (pull evidence through the dev `__fluxPull` hook).

## F-81b — lens label weight (20 Dec 2026)
- Tester iteration_27: the chosen lens word reported fontWeight 400 like the others. New `ui/glass/LensLabel.tsx` used by every lens segmented control (Bubble `LiquidTabs` + `Segmented`, `LensSwitch`: दिखाओ, Checking view / type, period presets, Light / Dark, Cards | Table, Welcome, masters): chosen = NotoSans-Bold + 700, others = NotoSans-Medium + 500 (web also says the number, `fontSynthesis: none` so no faux bold; native = the font files). Sliding rows reserve the bold width (web: canvas measure + 3 px as minWidth; native: hidden bold copy), and the chip divider now only turns transparent instead of being removed (it was a 1 px shift).
- `scripts/p81/weight81b.mjs`: light + dark, dikhao 9 chips / checking-view 2 / checking-type 33 → 0 wrong weights, 0 chips moved on choosing (x and width). Lens settle (measure79 --only=lens): period median 296 ms, Checking types median 296 ms.
- Offline lens checks (p27 ×3, p28 ×3, p37-dikhao-chooser, p77-lens-segments, p81-lens, p23 switch): PASS 9, FAIL 0. Units 236 / 236; tsc clean; lint 2 (same); Bubble 144 → 138, LensSwitch 55 → 49 lines.
- Harness (check65, 6 shards, run beside the offline checks): 147 / 139, 72,440 values, 0 differ, 0 unreachable, writes []; one sheet timed out scrolling under load (rate-comparison row-b-5-r0) — re-run alone 4 / 4 kept, 0 bad.

## Phase 82 — Android readiness (20–21 Dec 2026)
- Read requirement / journeys, PHONE-TEST.md, HANDOVER.md, app.json, app.config.js. Status of all 13 items: `ANDROID-READY.md` (code-verified / browser-verified / needs phone); PHONE-TEST.md section H (steps 29–40) for the phone-only ones.
- Already in place (verified): Sheet / keypad / photo / decision / leave-form Back handlers, native stack pop, keyboard-riding sheets, insets in Frame / BottomBar, portrait, adaptive + monochrome icon, splash light / dark, name धर्म, ContractPe switch, 2-min lock, recents cover.
- Gaps fixed: Home double Back → "App band karein?" (`src/android/useExitBack.ts`); "Internet nahi hai" strip on every signed-in screen (`OfflineStrip`); a dropped re-read keeps the shown data (shell + report, same ask only); shell re-reads when the network returns (`useBackOnline`); VersionGate no longer blanks the shell when /version is asked again (it sent a report back to Home after the network returned); 8 s "Thoda dheere chal raha hai…" + Dobara (`SlowLine`, Home / report / Checking); after the 2-min lock + PIN the same screen reopens (`deepLink.keepWhere`; scroll place not kept — open); files: website name + MIME (`src/android/fileOut.ts`), Android asks "Downloads me rakho" (system picker at Download, no storage permission) or "Share karo".
- app.json: VIBRATE removed from `blockedPermissions` (Phase 81 haptics needed it). Prebuild in /tmp/pb82 only (not committed, no build, no upload): permissions INTERNET (+ library ACCESS_NETWORK_STATE / ACCESS_WIFI_STATE, VIBRATE); 8 blocked with tools:node="remove"; **0 unneeded**.
- Browser checks (`scripts/p82/verify82.mjs`, snapshot answers, in-browser fixtures): Back order **0 wrong**; offline **20 screens 0 crash / blank**, strip on all, a screen opened offline → line → back online → content; slow 12 s answer → line + Dobara at 9 s; resume 3 min → PIN → same report. Font 1.3 at 360×740 (`a11y/audit.mjs`): 19 screens, 0 clipped, 0 overlap.
- Units 240 / 240 (+7 `p82.test.ts`); tsc clean; lint 2 (same); changed files no line growth.
- Regression: harness (check65, 6 shards, snapshot) 147 screens, 139 answered, **72,440 values, 0 differ**, sheets 635 / 635, 0 unreachable, 0 bad, writes []; offline suite (nohup, 161 checks): PASS 104, FAIL 1, live-only 46, needs-website 10 — the 1 = p27-phase11-fixes-fdbg-scroll-wrap timing out on its first page load (Darshan not drawn in 60 s under the full run's load); re-run alone **PASS** (check not edited) → 0 FAIL.
- Website: not used (snapshot answers + in-browser fixtures only) → no sign-in, nothing to sign out. No build started, nothing uploaded; android/ only in /tmp/pb82.

## Phase 83 — lightness + scroll place after PIN (21 Dec 2026)
- Before / after in `WEIGHT.md`. Release JS 3,491,517 → 3,331,749 B (−4.6 %, production tree shaking via `.env`); assets 4,069,413 → 2,015,986 B (**−50.5 %**: fonts subset + 5 faces on a phone, Darshan WebP q70 (PSNR ≥ 37 dB, side by side in `reports-check/weight83/`), orbs PNG → WebP, 3 unused silk files removed); cold → Darshan 1,222 → 1,208 ms (4× CPU, web export, 5-run median; plan −20 % not met, explained); heap over a 5-min loop (shortened from 15) 25.5 MB peak, flat.
- Report renderers lazy (`React.lazy` in the report route + Hub); `/catalog` + Home count kept in memory for the session (`sessionCache`, kept over the PIN lock, cleared on sign-out / another person); scroll place restored after the PIN (`resumePlace` + `useKeptPlace(list, key)`): `scripts/p83/resume83.mjs` register.bills row r15 @140 px → same after PIN.
- No dependency removed (all imported); Phase 63 create code untouched. release_check.sh OK (live base, no preview host, no website-final). Units 244 / 244 (+4 p83); tsc clean; lint 2 (same); no changed file grew.
- Regression: harness (check65, 6 shards, snapshot) 147 / 139, **72,440 values, 0 differ**, 635 / 635, 0 unreachable, writes []; **offline suite PASS 105, FAIL 0**, live-only 46, needs-website 10, of 161. Website not used (no sign-in, nothing to sign out).

## Phase 84 — light theme whole-app polish (21 Dec 2026, stopped at the 40-min cap)
- Pockets 1–8: read requirement / journeys / refs; 20-screen critique set `scripts/p84/shots84.mjs` (10 reports, Home, Bill, Payment, Checking, All Reports, Settings, "+" sheet, filter panel, facts sheet, Darshan keypad) → `reports-check/light84/before/` (+ 5 dark in `before-dark/`). Light glass tokens in `theme.ts` (glassEdge / glassLift / glassHero / glassLine / bloom + `glassFace`; Dark tokens = the old look) applied to GlassCard, EntryCard, GroupHead, All Reports lines, tiles + hero, count chips, table panel, row cards, facts items, "+" cells, filter rows, keypad; rose bloom on the light silk.
- Pockets 9–20: three critique iterations (inner top glow + lower teal tint, sky-teal veil + rose bloom, keypad glass, table-panel foot shadow); 3-run rubric medians (`scripts/p84/score84.py`) + paired before / after runs → `reports-check/light84/CRITIQUE.md`. Contrast: 4 below AA found (muted on tiles 4.47, inactive "Table" 4.46, info UNCHECKED 4.38, one tab label mid-move 1.99) → muted #3F5767, inactive #2C4855, info #1A64A8 (light tokens only). Units: security suite had failed to load since Phase 82 (fileOut → Toast → reanimated) → toast imported lazily; 32 / 32 suites, 247 / 247.
- Status at stop (pockets 21–25): critique median **7.45** after vs 7.5 before (3 runs each; Must 7 ✓, Plan 8 ✗; the critic does not separate the sets — paired runs prefer after on 11, before on 6, same 3); keypad 4.8 (the critic marks down the Darshan photo). Contrast: 147 report screens × 3 states + 20 app screens + door — 5 below AA with the old muted / inactive / info, the same 5 re-scanned with the new tokens 0 below (darker ink on the same light grounds only raises the others); app screens re-scan 0; door 0. All Reports light fps at 4× CPU **54** (Must 50 ✓, Plan 55 ✗, measured beside the harness). Dark spot-check 5 screens: identical (home, all-reports, checking 0 px; bank-book 0.05 %); keypad changed on purpose (shared by both themes). Units 247 / 247, 32 / 32 suites; tsc clean; lint 2 (same); no changed file grew.
- Not finished: harness stopped at 74 of 147 screens (0 differ so far) — the first full run was lost when the environment restarted (too many browsers at once); **offline suite not run this phase**. Website not used (no sign-in, nothing to sign out).

## F-84b — Phase 84 regression finish (21 Dec 2026)
- Preview 200, all services up. Harness (check65, 4 shards, snapshot): 147 screens, 139 answered, **72,440 values, 0 differ**, 0 unreachable, writes []; sheets 634 / 635 in the run — tax-summary row-b-2-r0 sheet scroll timed out under load, re-run alone 6 / 6 kept, 0 bad → 635 / 635.
- Offline suite (nohup, 161): PASS 103, FAIL 2 → p8-smoke-checking-filter-404 (keypad wait timeout under load) re-run alone PASS; **p28-chips-calm-contrast = true Phase 84 regression**: Checking card module word "Bill" in light tone blue #1D6FB8 at 4.34:1 on the new teal-tinted glass → light tone blue #1A64A8 (and inactive #213B47) → PASS (4.74 min). Checks not edited → 0 FAIL.
- All Reports light fps at 4× CPU, alone: 55 / 58 / 56 → **56** (Must 50 ✓, Plan 55 ✓). Units 247 / 247 (32 suites); tsc clean; lint 2 (same); theme.ts no growth.

## Phase 85 — in-app help, "Naya kya hai", handover docs (21 Dec 2026)
- Pockets 1–10: Settings → "Madad · App kaise chalayein" (`app/(shell)/help.tsx`, `src/help/cards.ts`, `HelpArt.tsx`): 14 glass cards (13 for ContractPe — the Darshan card exists only where `BRAND.darshan`), each with a tiny theme-drawn SVG of our own screen + the feature's bubble (no picture file). "Naya kya hai" (`src/help/news.ts`, `WhatsNew.tsx`): 7 lines for phases 64–84, glass sheet mounted in the shell (after PIN), once per version (`news_seen` = the only thing stored); re-open from Madad. Web preview: a fresh browser counts as a fresh install (no sheet until a stored older version differs) — on the first try the sheet covered Home in every tester check (3 / 4 failed), so a phone shows it once per version, the web only on a real version change.
- Pockets 11–18: `scripts/p85/help85.mjs` (light + dark): pre-sign-in screens (Darshan, after the hold, Welcome new / join, link code) **0 hold mentions**; "Naya kya hai" with an older stored version over 4 opens (first + 3 reopen cycles) **[1, 0, 0, 0]**, stored `news_seen` only; Madad **14 cards, 0 missing**, 14 drawings, re-open from Madad 1. Units `p85.test.ts` (+5): coverage, 10–14, ContractPe 13 without Darshan, only the Darshan card names the hold, once per version. Docs: HANDOVER.md (64–85 in plain words, help, files, deletion), PHONE-TEST.md (40 steps, 8 groups A–H), STORE.md (data safety: no contacts / SMS / call log / location; VIBRATE allowed since 82; `news_seen`; links; PRIVACY.md superseded). Shots `reports-check/help85/`.
- Pockets 19–25 (regression): harness (check65, 4 shards, snapshot) 147 screens, **72,440 values, 0 differ**, sheets 635 / 635, 0 unreachable, 0 bad, writes []; **offline suite (nohup) PASS 105, FAIL 0**, live-only 46, needs-website 10, of 161 (checks not edited); units 252 / 252 (33 suites); tsc clean; lint 2 (same); profile.tsx 164 → 163, shell layout 62 → 62 lines; ≤ 5 browsers at once. Website not used (no sign-in, nothing to sign out).

## Phase 86 — Checking in the premium language (21 Dec 2026)
- Pockets 1–12: entry card anatomy (REQ-1380): label "type · number", hero amount (title size) + status chip, one line "party · site · date", then the website's late tag / can-decide chips and the flag box; who / when moved to the entry (its Edits / fields). Decision bar already fixed under the detail scroll (Check / Flag / Reject teal / amber / rose, 52 px; Dobara bhejo 36 → 48 px). Confirmed decision → `DoneDrop` (teal liquid drop + tick ≈ 0.7 s, success haptic; reduce motion = at once), then the existing flow (website message toast, list re-read, sheet closes). Refusal: website words, entry kept. Only the first 8 cards rise in. `tests/unit/p86.test.ts` pins the request: path, body {status, confirmed: true} / {status, reason}, Idempotency-Key header, 3 tries, 25 s — same as before (decision.test.ts unchanged and passing).
- `scripts/p86/check86.mjs` (fixtures only, every decision answered in the browser — 0 sent to the website): POST /checking/other_income/<id> body {"status":"checked","confirmed":true} + a fresh app- key per decision; bar 52 px at the bottom; refusal shown 1, sheet kept 1; done seen 1, sheet closed after.
- Pockets 13–25 (stopped at the cap, 04:33): critique 8 screens × light / dark, 3 runs → **light 7, dark 7** (Must 7 ✓, Plan 8 ✗; `reports-check/checking86/CRITIQUE.md`); weakest = refusal box (now rose glass: white top edge + rose glow, words unchanged — not re-scored) and the light list. **fps 500-entry fixture, 4× CPU, light: 41–43 (Must 50 ✗)**. Probes (test-side CSS / fixture switches in check86.mjs): no shadows 43, no card SVGs 41, cards hidden 44, no blur 44, no hero / search 43, 25 entries 44, idle 59 → not the card look; the Checking tab's scroll path itself (FlashList on web inside the tab shell) costs it — open, needs a profile next pocket. Regression: harness 147 screens, **72,440 values, 0 differ**, 635 / 635, writes []; offline suite 109 PASS / 1 FAIL — p23-dark-theme-shots looked for the exact number text, which the card had joined to " · " → number back in its own text → PASS alone; the Checking / p81 / p28 checks re-run on the final code 9 PASS (1 live-only); units 255 / 255 (34 suites); tsc clean; lint 2 (same); no file grew (EntryCard 130 → 124, EntrySheet 141 → 137, checking.tsx 258 → 257, DecisionBar 200). Website not used: no sign-in, nothing to sign out; 0 decisions sent.

### F-86b — Checking list scroll fps (35 min pocket)
- Before **41** (3-run median, 500-entry fixture, 4× CPU, 200 px wheel steps) → after **52** (runs 45 / 52 / 53; repeat medians 53, 50, 52). All Reports control on the same machine: 58.
- Cause (CDP CPU profile + Performance metrics, `PROF86=1 node scripts/p86/check86.mjs --fps`): scripting, not layout. Script 10.3 s vs layout 0.3 s. Each recycled cell re-built a heavy React subtree: ToneBubble (gradient + Sheen → Lens) + StatusBadge gradient + an animated Press (two reanimated styles) + lucide svgs. FlashList on web also kept about 14 tall cells alive (500 px draw distance each side), ran an anchor-correction pass, and re-rendered on every 16 ms scroll event. A trivial card scored 60, so the cost was in the cell. There were no scroll-driven setState calls, no viewability callbacks and no context churn.
- Fix (presentation only): EntryCard is memoised, like ReportItem; a plain Pressable with a rose-rim pressed state, like All Reports; a light tone bubble (tint wash plus white top edge, no gradient or sheen layers); the status chip's gradient becomes a top-edge rim; the type icon and shield are memoised so a recycled cell skips re-drawing the svg; the card carries its own gap (no separator view). List: scrollEventThrottle 32 (as in All Reports), drawDistance 250, maintainVisibleContentPosition disabled (as in ReportBody; pages only add at the end). getItemType, stable renderItem and keyboardDismissMode were measured with no gain, so they were not kept.
- Refusal re-score (3 runs): light 6 / 6 / 5 → **6**, dark 7 / 7 / 6 → **7**. The critic still wants the refusal more prominent; the words are unchanged by rule.
- Checks: units 255 / 255; the 10 Checking offline checks 8 PASS + 1 live-only. p28-chips-calm-contrast failed once under 5-browser load ("Home" tab label over a card mid-transition, 3.25) and PASSED alone (min 4.71). Harness on the Checking screens (main:checking, full.operations.checking-status, view:expense.checking-status) 0 differences, WRITES [] BLOCKED []. Fixture decisions were unchanged ({status, confirmed} + Idempotency-Key; refusal kept the sheet, done animation, then closed). Lint 2 (same). No file grew: checking.tsx 258, EntryCard 124 (was 130).

## Phase 87: Home dashboard first impression (stopped at about 25 min, status below)
- Layout (REQ-1400): greeting → hero card → pinned → Checking card → stories + orb grid → Books → Naye. Website order inside each section is unchanged.
- Hero card (`src/home/HeroCard.tsx`, new): Company Report (`/reports/current-status`, the same ask the report makes) tile by `tileLayout`: the website's `hero: true` tile, else its first money tile. Shows the website's label and value, plus "Abhi ka · time" from `as_of` when sent. Tap opens the report. A negative figure shows in rose ink. It is asked just after Home's first content paint (`useDeferredValue`), with a still placeholder in the card's shape.
- Fidelity: snapshot tile `Current Status` −9,615,570.77 (`hero: true`) shows as −₹96,15,570.77, with as_of 2026-12-20T15:46:54+05:30 shown as "Abhi ka · 20 Dec 2026, 3:46 PM". Harness on main:current-status: 0 differences, WRITES [] BLOCKED []. Home itself has no harness screen.
- REQ-1403: the Checking card opens the Checking tab on All Pending, even when the tab was left on 2nd Opinion. A fresh `all` param is adjusted while rendering, with no effect. Checked: before flagged=true, after unchecked=true.
- REQ-1405: the skeleton is in Home's shape: hero, 4 still bubbles, Checking card, orb tiles. It keeps 4 shimmers at most, as before.
- Numbers (4× CPU): Home ready (PIN → content, own ms, 5 runs) **before 2247 → after 2272** (runs 2254 / 2272 / 2275 / 2347 / 2256). That is +25 ms, within run noise but **not ≤ before**. A shimmering hero placeholder cost +90 ms (2335) and was removed. Shell 988 → 959. Home scroll fps 60 → **60** (Must ≥55 ✓). Critique median 7 → 7 (**Must 7.5 ✗**, see `reports-check/home87/CRITIQUE.md`).
- Checks: units 255 / 255. 12 Home-related offline checks 12 PASS (home-header-stories-grid, p23-home-company-report, p77-home-bubbles-orbs, p81 greeting / cheer / empty / reduce, p85 whatsnew-once / help, p38-naye-fixtures, p5-story-viewer, p7-masters-home-items-list). Full suite not run (time). Lint 2 (same). No existing file grew (home.tsx 85, checking.tsx 258, CheckingStrip 58); new HeroCard 65. No sign-in, no writes.
- Open: critique Must (quiet section titles, Books block rhythm), and Home ready −10% plan.

## F-88 — live verify of phases 82–87 (21 Dec 2026, preview awake, from 08:52 UTC)
- Guide ZIP 200 (33.6 MB) → `.snapshot/guide/5.6.0e/`. Version is still 5.6.0. New since 5.6.0d: **21-JAWAB §8 + 19-CHANGES-5.6 (R-BUG-646)** — a hidden pin (right taken away) is kept only while visible + hidden pins together fit in 8; a new `PUT /pins` that fills 8 drops the old hidden pin, so a pin always shows when its right comes back. Website: "App me kuch badalna nahi". Nothing to build. P-2 / 4 / 6 / 8 / 13 are still open (moved to §9).
- Live app (`scripts/p88/live88.py`, core.Session, ST7301 Owner; writes blocked except the entry `open` review clock and the file asks):
  - **Home (87):** the hero is the Company Report's hero tile. The website sends `hero: true` "Current Status" −9,615,570.77; the app shows −₹96,15,570.77 with "Abhi ka · 21 Dec 2026, 2:26 PM" (live as_of 2026-12-21T14:26:06+05:30).
  - **Checking (86):** list from live data (card 0: Daily Kharch · EXP00002/2026-27, ₹2.00, UNCHECKED, S1 Site · 18 Dec 2026; 3,362 All Pending / 79 2nd Opinion). The detail sheet shows the website's fields (Entry no, Date, Site, Kisko, Category, Wallet, sab dekho). No decision bar: the website's open answer does not let Owner decide this entry, the same as the snapshot's can_decide false. One POST `/open` (the review clock, no entry data); **0 decisions**.
  - **Madad (85):** page + 14 cards.
  - **Glass (84):** light Home / Checking / Madad and dark Checking captured. The Home "dark" shot caught the page before the scheme switch reached it (test timing; dark Home was covered offline in phases 84 and 87).
  - **Strips (82):** offline → "Internet nahi hai", gone after reconnect. A report held 9 s → "Thoda waqt lag raha hai…", then the live answer.
  - **Files:** pc.summary Excel → `pc_summary.xlsx`, `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`, attachment filename="pc_summary.xlsx". PDF → `pc_summary.pdf`, `application/pdf`. Both came straight back (200), so no background job was needed. Company Report has no file formats in the catalog.
  - Shots: `reports-check/live88/`.
- Live harness (check65, 3 shards, 24 main reports): **24 screens, 12,226 values, 0 differ**, sheets 101 / 101, 0 unreachable, WRITES [] BLOCKED [].
- Check everything (job): **ST7301 147 / 147** (35 s, ok; 10 not-ok lines all "nothing to compare"), **WA2606 147 / 147** (6 s, ok).
- Snapshot refreshed read-only (FORCE, SINCE 08:50): ST7301 owner-core 316 fresh answers (non-200 only the known 3: quick.people.transactions 400, roznamcha-categories 404, /home 404); WA2606 48 fresh (known /home and roznamcha 404).
- WEBSITE-NEXT: no new item (R-BUG-646 noted). Lint 2 (same); app code unchanged (one new test script).
- END: `end77.py --sign-out` → ST7301, WA2606, TE3200 phones [] / pins [] (all 200); 3 sign-outs 200.

## F-89 — live NC-25 / NC-26 (21 Dec, ≤15 min)
- NC-25: the website's own answers for `register.daily-kharch` and `bank-book` (date_from 1900-01-01) now say `applied.period.text` "Shuru se – 21 Dec 2026" (kind range, from / to unchanged). The app header shows "Shuru se – 21 Dec 2026", and there is no "1900" on screen. `periodLine` already prefers the website text when it has no 1900. The 1900 guard (header fallback + filter From "Shuru se") is kept. `p2.commission-cost` still sends "1900-01-01 → 2026-12-21"; the guard shows "Shuru se – 21 Dec 2026" (noted in WEBSITE-NEXT).
- NC-26 (WA2606 lender-statements): API tile Principal repaid −8,960.0, Interest paid 0. The app shows −₹8,960.00 in rose ink and ₹0.00. The note "Minus = paid off (reduces what you owe)…" is shown.
- Live harness on register.daily-kharch, bank-book, lender-statements, expense.summary, p2.commission-cost: 1,088 values, **0 differ**, 17 / 17 sheets, WRITES [] BLOCKED []. Units 255 / 255. Lint 2 (same). No app code changed (test script `scripts/p89/live89.py`).
- END: end77 --sign-out → ST7301 / WA2606 / TE3200 phones [] pins [], 3 sign-outs 200.
