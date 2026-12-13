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
