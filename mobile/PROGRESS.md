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
| 25 | Live journeys JRN-32..52, the full /catalog walk and the 20-report number check on Expo web against ST7301 | — | **PENDING-SERVER**: the owner's preview test website is asleep (404) |

## Open items
- **PENDING-SERVER:** every Phase 2 live journey, the catalog walk (opened / failed count) and the testing agent run. Do them as soon as `https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/api/owner-app/v1/version` answers 401 again.
- **Unlink when that server is back:** the test phone "agent-python" (ST7301 Owner) is still linked there. Use `/api/owner-app-links` → unlink.
- A local pod test server was tried and then fully undone at the owner's request: backend stopped, local Mongo back to `status_checks` only, its credentials section removed. No result from it counts as evidence.
