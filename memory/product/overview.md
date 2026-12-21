# Requirements: धर्म (Dharm) — the owner's Android app for SitePe

## Core Value
The construction company Owner (and the people he approves) sees on his phone exactly what the SitePe website shows — every report, every book, every master, Checking — in a very beautiful, liquid-glass, Instagram-style app. The phone never calculates money: every number and every save comes from the website's own pipeline `GET/POST https://sitepe.app/api/owner-app/v1/...`.

## Source of truth (read before any work)
- Website = the truth. Repo `/app` is the WEBSITE project (FastAPI `backend/`, React `frontend/`). It is LIVE at **https://sitepe.app** (the owner typed "sitepay.app"; sitepay.app is someone else's Next.js site — never use it).
- The app guide (version **5.0.1**, pipeline `owner-app/v1`) is in the repo: `/app/docs/owner-app/` — `README.md`, `01-PIPELINE.md`, `02-REPORTS.md`, `03-GLOBAL-LISTS.md`, `05-APP-RULES.md`, `06-FINDINGS.md`, `07-CREATE.md`, `10-LOOK.md`, `13-CHANGES-5.0.1.md`, `12-CHANGES-5.0.md`, `samples/*.json`, and the book `guide-5/` (`GUIDE-5.0.md`, `DHARM-GUIDE-5.0.pdf`, 100 pages in `guide-5/pages/*.md`, App-look pictures in `guide-5/looks/*.jpg`, data in `guide-5/data/*.json`).
- Pipeline code (read-only reference for exact shapes): `/app/backend/owner_app/*.py`, `/app/backend/routers/owner_app*.py`.
- Servers (owner, 2026-12-13): development + all testing = Preview test website `https://kkt-construction-erp--0j3lwram.preview.emergentagent.com` (TEST companies ST7301, WA2606; guide 5.0.1 confirmed; figures are random test data — judge filters, features and logic, never the numbers). Release build (Play Store) = Live `https://sitepe.app`. Owner rule (2026-12-13): no website copy runs in this project; when the preview test website sleeps, live checks of a phase are parked as PENDING-SERVER and the build moves to the next phase. One build-time setting `EXPO_PUBLIC_API_BASE`; the app has no server picker.
- Pipeline facts seen on Preview: `/version` has no company name; `/universal/options.company` has it (Owner / Super only). Non-owner Home shows the person's name only (pending: website may add company to `/version`).
- The website code, docs and backend are NEVER edited by the app work. The app lives only in `/app/mobile/` (Expo, Android-first).
- Golden rules: `/app/memory/GOLDEN_RULES.md`, `/app/AGENTS.md` (small perfect pockets, one pocket never disturbs another, minimum code, strict types, no needless abstraction, be very sensitive to what is built).

## Personas & Roles
| Persona | What they do |
|---|---|
| Owner (company Owner / Super Admin) | Sees everything incl. Universal Report and Global history; Checking decisions; masters. |
| Approved user (any website role the Owner approved for a phone) | Sees only what his website rights allow (`/catalog`, `can`, `can_decide`, `403` lines). Site-limited user sees only his sites. |
| Outsider holding the phone | Sees only Darshan (devotional photos). Nothing reveals a company app. |

## Features
| id | Feature | Persona | Phase |
|---|---|---|---|
| F-1 | Darshan cover: full-screen श्री राम दरबार + 20 devotional photos (swipe), works offline, no button / logo / text; also shown in "recent apps" | All | 1 |
| F-2 | Hidden keypad: 2-second press on the photo opens a dialer keypad with no box / dot / echo; 8 digits = Link code (`/phone/link`), 4 digits = PIN (`/phone/open`); auto-send on last digit; forget digits after back or 10 s idle | Owner, user | 1 |
| F-3 | Session rules: token only in memory (8 h), device_key in Keystore store, `/alive` every 60 s, 2 min in background = back to Darshan, 401 / 403 Unlinked / 451 / 429 rules exactly as guide §4–§5 | All | 1 |
| F-4 | Guide version match: app built for 5.0.1; `/version` read; Settings shows "Guide 5.0.1 · owner-app/v1"; agent stops and tells the owner if Live differs | Owner | 1 |
| F-5 | Design system: very light teal + very light sky-blue primary; liquid "bubble" selection (Apple Liquid-Glass style from owner's inspiration videos) with a very faint red hint; frosted glass; Light / Dark; Noto Sans + Noto Sans Devanagari; Indian tabular numbers; motion 150–250 ms, spring; reduce-motion respected | All | 1 |
| F-6 | Home header: "धर्म", company name, today (`server_day`), profile bubble (top-right), Checking count strip | Owner, user | 1 |
| F-7 | Stories row (Instagram style): 1 Wallet, 2 P2, 3 Labour Contractor, 4 Salary, 5 Work Programme, then every other module (PC, Government money, Stock, Expenses, Cash & Roznamcha, FD & BG, Ledgers, Employees, History & Alerts, Quick / Full reports, Rates…) — never the bottom-bar modules (Bill, Payment, Checking) | Owner, user | 1 (row), 5 (viewer) |
| F-8 | Main reports 2×3 grid: Company Report · Current Insights (Company Insights) · Audit (CA) reports · Real Stock Status · All Payments · All Loans; "All reports" as the last, full-width item (interpreted: "order reports" = Audit reports) | Owner, user | 1 (grid), 2 (opens) |
| F-9 | Books section with liquid tabs: the 5 Universal books (Whole, Finance, Site, Stock, Party — names from `/universal/options`), plus other books (Dues & Advance, Bank Book, Cash Day Book, Individual Ledger, Loan & Interest, Audit) | Owner (Universal), user (others) | 1 (tabs), 6 (book maker) |
| F-10 | Bottom bar (frosted glass): Home · Bill · ( + bubble ) · Payment · Checking Dashboard | All | 1 |
| F-11 | Centre "+" bubble: glassy, lucid, frosty, very fading rainbow rim, plus sign; opens the entry-shortcut sheet. Now: masters "Naya jodo" (Phase 1 masters). The 13 pipeline entry forms join the same sheet only after the owner Accepts Guide Phase 0 + 1 | Owner, user | 1 (bubble), 7 (masters quick-add) |
| F-12 | Profile bubble opens Profile: person + company, Settings (Light / Dark switch next to Unlink, Unlink with confirm, guide version), Masters (17) | Owner, user | 1 (profile + settings), 7 (masters) |
| F-13 | One drawing code renders every report answer: blocks heading, headline, tiles, table, facts, bullets, note, bars, donut, columns, file; `kind` formatting (₹ Indian, count, qty, pct, date, month, text, null = —); `tone` colours; `role` info / sum; `lock` | All | 2 |
| F-14 | Drill-down: tap tile `open` / row `_open` → next level, params sent exactly as given; levels breadcrumb | All | 2 |
| F-15 | Filters exactly like the website: applied-filter line (`label: text`) + period line; bottom-sheet filter panel per `kind` (multi, one, date, choice, text, number, flag); global lists with search + "Show more"; `applied.choices`; required filters; hidden filters never shown | All | 4 |
| F-16 | Long tables: 100-row pages (`offset`), search `q`, cursor pages (Global history, Loan & Interest), per-table pages (`table=`); only visible rows rendered; "Recent First" flip where the list is transactions (screen order only) | All | 2 |
| F-17 | "Report check" under every report (`/check/{id}`): OK / each line with both numbers / "Milane ko kuch nahi" (grey) | All | 2 |
| F-18 | All reports browser: Home's 35 lines in 4 groups in owner's order + "Aur reports" groups; search by name | All | 5 |
| F-19 | Story viewer: tap a story → full-screen module story with its reports as glass cards; swipe left / right = next / previous module; swipe down = close; viewed ring fades (memory only) | All | 5 |
| F-20 | Universal Report book maker: book tabs, state (sites, parties, items, period, compare…), estimate, prepare with progress, outline, chapters, pages, saved views, monthly books, PDF / Excel share then delete | Owner | 6 |
| F-21 | Other books + `file` block (Subcontractor Statement PDF) via share box, deleted right after share | All | 6 |
| F-22 | Bill tab: Bills hub (Bills Register default; tabs Bills · Supplier Challans · Kiraya · Trip · Fee · Outstanding Payables) | All | 2 |
| F-23 | Payment tab: Payments hub (Payments Register default; tabs Payments · Bank Book · Govt Receipts · Other Income · Outstanding Receivables) | All | 2 |
| F-24 | Checking Dashboard: All Pending / 2nd Opinion, type chips with counts, search, entry sheet (facts, lines, edits, photos), 30-second ring, Check (confirm) / Flag / Reject (reason), buttons only when `can_decide`, `read_only` = no buttons, Idempotency-Key per decision, list refresh | Owner, checker | 3 |
| F-25 | Masters (Guide Phase 1): 17 masters in `order`, list + search + paging, add, change (stamp), band / chalu, delete only where website allows, `can` flags, refusal lines (403 / 404 / 405 / 409), Idempotency-Key on every change, party bank accounts, Site ↔ Party links | Owner, user | 7 |
| F-26 | Error handling exactly per guide (400 detail, 401 Darshan, 403 detail, 403 Unlinked wipe, 404, 409, 423 auto-retry ×3, 429 wait Retry-After, 451 Darshan + wipe, 503 / 5xx line + Try again); never a blank screen or guessed number | All | 1 (door), 2 (screens) |
| F-27 | Privacy: nothing kept on phone except device_key, theme (and later drafts); no HTTP cache, no DB, no logs of PIN / code / key / token; `allowBackup=false`; no FLAG_SECURE (screenshots allowed); files only in cache, deleted after share and on every Darshan | All | 1 |
| F-28 | Speed & size: Home in ~1 s after PIN (skeleton first), 60 fps scroll on a cheap phone, real blur only on Android 12+ in top bar / bottom bar / bottom sheets (tint on 9–11), APK < 40 MB with photos | All | 8 |
| F-29 | Identity: app name धर्म, dharmik icon (diya / ॐ), no company name or logo anywhere outside | All | 1 (name), 8 (icon + splash) |
| F-30 | Self-check per guide page checklist (pages 001–100) with screenshots, reported to the owner | Owner | 8 |
| F-31 | Play Store build (AAB + APK) via Emergent Publish → "Publish to Play store" — owner step; package name chosen once (irreversible → owner approves) | Owner | 8 |
| F-32 | Gated future: 13 entry forms (Create), photos, Drafts; Guide Phases 2–8 (Challan & Bill + stock, Payment, Wallet, P2, Government, Contract, Salary); company / staff sign-up; Play Store pack | Owner | 9–50 (only after owner Accepts the previous guide phase) |

## Phases
Current release = Guide Phase 0 (all reports & books) + Guide Phase 1 (masters). Guide Phases 2–8 are NOT touched until the owner Accepts.

1. Phase 1 — Darshan, the secure door and the beautiful shell → F-1, F-2, F-3, F-4, F-5, F-6, F-7 (row), F-8 (grid), F-9 (tabs), F-10, F-11 (bubble), F-12 (profile + settings), F-26 (door), F-27, F-29 (name). Docs: `phase1/requirement.md`, `phase1/journeys.md`
2. Phase 2 — One drawing code for every report: renderer, drill-down, paging, Report check, Bill + Payment tabs, grid tiles open → F-8, F-13, F-14, F-16, F-17, F-22, F-23, F-26
3. Phase 3 — Checking Dashboard → F-24
4. Phase 4 — Filters exactly like the website → F-15
5. Phase 5 — Stories viewer + All reports browser → F-7, F-18, F-19
6. Phase 6 — Books: Universal Report book maker + other books + file share → F-9, F-20, F-21
7. Phase 7 — Masters (Guide Phase 1) + "+" quick-add + Profile → Masters → F-11, F-12, F-25
8. Phase 8 — Speed, size, icon, per-page self-check, Play Store build hand-over → F-28, F-29, F-30, F-31

9. Phase 9 — Beauty & feel pass (every screen vs the owner's inspiration; motion, skeletons, Instagram-like header, liquid + sheet, Android back) → F-5, F-28
10. Phase 10 — Hardening for real phones (slow 4G, stale-request cancel, token expiry mid-session, long sessions, hardware back, big lists) → F-3, F-26, F-28

11–25. Verification programme (owner order): 240 reports one pocket each (11–20), company separation (21), roles (22), cross-report consistency (23), round trips (24), final (25) → `/app/memory/product/verify/programme.md`
26. Phase 26 — Sign in like the website (Sign in · New company · Join company; quick PIN; brand file) — runs right after Phase 27 → `phase26/`
27. Phase 27 — Liquid Glass 2.0 (look + motion only, toggle-reference material app-wide, per-tab silk) → `phase27/`

28. Phase 28 — Flux: iridescent liquid glass at the owner's video level (Liquid Switch, Lens Tabs, elastic pull, Darshan hold liquid) → `phase28/`

Status (14 Dec 2026): Phases 1–10 DONE + tested · Phase 11 DONE (24/24, 0 FAIL) · Phase 27 DONE (19/19, iteration_7) + contrast pocket 24 DONE · Phase 26 DONE (15/15, iteration_8) · Phase 28 BUILT; independent check 18/19 (iteration_9), last item fixed (F-28f, amber token); full regression pending website wake-up · Phase 12 DONE (24/24, 26,121 values, 0 differ) · Phase 29 Website snapshot DONE (2,134 answers) · Master plan: `master-plan.md` (1,000 pockets / 40 phases). Preview test website moved to https://construction-books-5--6d50sbnr.preview.emergentagent.com.

Roadmap after the owner Accepts Guide Phase 0 + 1 (each phase ≤ 25 pockets, written when it starts):
11–12 Create foundation (13 entry forms, Jaanch → Save, save key, photos, Drafts) · 13–17 Guide Phase 2 Challan & Bill + stock · 18–22 Guide Phase 3 Payment · 23–27 Guide Phase 4 Wallet · 28–32 Guide Phase 5 P2 · 33–37 Guide Phase 6 Government · 38–43 Guide Phase 7 Contract (Labour contractor) + Work Programme · 44–48 Guide Phase 8 Salary · 49 Company / staff sign-up · 50 Play Store pack + launch hardening.

### Entry forms + APK (owner ACCEPTED 18 Dec 2026, then PAUSED same day: "stop for a while, APK first". Phases 63–66 ON HOLD until owner + website agree the entry plan; no app code written for them. 602 + Daily Kharch visibility kept as is)
63. Phase 63 — Create foundation: "+" sheet lists `GET /create` types; one schema-driven form (all kinds, `when`, lines, options lists), Jaanch → Save with save key; first 3 forms live: Daily Kharch, Payment, Individual Bill → F-32 → `phase63/`
64. Phase 64 — Remaining 10 forms on the same form (Challan, Govt Receipt, P2 Deal, P2 Receipt, Site Transfer, Labour, Trip, Kiraya, Fee, Other Income) + per-form fill rules from 07-CREATE.md → F-32
65. Phase 65 — Photos after Save (shrink 1600 px JPEG ~80, sha256, chunk upload, up to 10) → F-32
66. Phase 66 — Drafts (secure store, 20 max, 7 days, same save key, wipe on unlink / 451) → F-32
67. Phase 67 — APK / AAB: release build via Emergent publish (needs the publish error fixed by Emergent support), phone test → F-31
All website asks found during 63–67 go into ONE list `WEBSITE-FINAL.md`, sent once at the end (owner: no back-and-forth).

### Reports perfection programme (owner 18 Dec 2026: cards cluttered/ugly, cards not tappable; 12 phases × 25 pockets; "+" stays with "Entry coming soon")
64 Audit every report + "Entry coming soon" → `phase64/` · 65 Card anatomy + redesign · 66 Every card tappable (website open → drill; else facts sheet) · 67 Tables & lists · 68 Charts/bars/progress · 69 Report page structure · 70 Finance reports · 71 Bills/Payments/Parties · 72 Sites/Projects/Stock · 73 Labour/Salary/Wallet/Kharch/P2/Govt · 74 Logic & results audit (totals, cross-report, website page match; mismatches → WEBSITE-FINAL) · 75 Dark, a11y, speed, independent full regression, sign-off. APK (old 67) follows when owner is ready.

## UI/UX Rules
- Beauty first, website numbers always. Owner inspiration: Apple "Liquid Glass" kit (pastel mesh, frosted cards, liquid toggles / segmented control where the selection is a glossy lens-bubble that slides with a spring, glowing multi-select chips, wheel date picker, rounded pill buttons).
- Palette Light (default): mesh of very light teal (~#E6FAF6) and very light sky blue (~#E7F3FE) on near-white (#F8FCFF); ink navy (~#0F2733); accent teal (~#3BB8AC) and sky (~#5AB4F0) used sparingly. Selection bubble = white glass with teal→sky inner sheen + a very faint red hint (rose rim / glow ~8–12 % opacity). Dark = deep navy with smoky glass, same accents slightly brighter. Exact tokens decided by the builder, documented in the app.
- Website `tone` (navy, teal, blue, green, purple, rose, gold, slate) colours numbers / tiles, softened to fit the palette, readable in both themes.
- App-look pictures (`guide-5/looks/*.jpg`, `10-LOOK.md`) define WHAT each page shows and in which order (filters line, tiles, table lines as cards, Excel / PDF / Report check). The owner's palette, liquid bubbles, stories and bottom bar define HOW it looks. Website screenshots only show where a thing lives on the website.
- Labels English exactly as the pipeline gives them; Hindi only where the pipeline / guide gives it. The app never invents a label or a number.
- Numbers Indian style `₹1,63,415.00`, tabular digits; amounts never count up from 0.
- Motion 150–250 ms, press scale 0.97, spring for bubbles; reduce-motion = no animation. A thin "updating" line on top when fresh data loads over old; cards do not jump.
- Darshan has no theme, no glass, no button, no text.

## Integrations
| Service | Use | Notes |
|---|---|---|
| SitePe pipeline `<server>/api/owner-app/v1` (Preview for testing, `https://sitepe.app` for release) | The only server of the app | Public phone addresses `/phone/link`, `/phone/open`, `/phone/unlink`; everything else Bearer token. CORS `*` (Expo web preview works). |
| Emergent Publish → Play Store build | AAB + APK | Owner clicks Publish → "Publish to Play store" → Generate new build. Owner needs his own Google Play developer account. |
| No AI, no payments, no other third party | — | — |

## Edge Cases
- Wrong PIN / wrong Link code: nothing visible happens (no message, no vibration). Server counts, not the app.
- Company locked (451 on any call, body empty): only Darshan; memory wiped; device_key stays.
- Unlinked (401 "Unlinked" on a call / 403 "Unlinked" on open): wipe device_key → keypad now takes 8 digits.
- Website PIN changed / user stopped: next call 401 → Darshan.
- 429: silently wait `Retry-After`.
- Report with no data: website's own empty words; Report check "Milane ko kuch nahi".
- Site-limited user: Universal / company-wide reports absent from catalog; story / grid tile hidden when its report is not available.
- Server guide version ≠ 5.0.1: agent stops the build and tells the owner (Preview = 5.0.1 on 2026-12-13).
- Website login rate limit: 10 sign-ins / minute / machine then 5 min lockout; PIN 5 wrong = 15 min lock — tests must count them.

## Seed Data
None. The app creates no data and ships no sample data. Testing uses only the owner-provided TEST companies ST7301 / WA2606 on the Preview test website (never Live, never a real company). Logins live in `/app/memory/test_credentials.md` (section "धर्म app — Preview test website"); no PIN / code is ever written into the app or the guide.


Status (16 Dec 2026, clean pause): Phases 12–23 (reports 240 + 25 new/6 views; separation, rights, parity) DONE · 29–34 DONE (snapshot, offline suite 70/0, 98 unit tests, a11y, speed −34 % release size, security audit) · 37 (guide 5.1) + 38 (guide 5.2) DONE, independent 15/15 (iteration_13) · Website now on guide 5.3.0 → next: adapt (Phase 39 slot) · Owner decisions pending: FLAG_SECURE (S-3), sign-out ends website session (S-5, needs website logout).

Status (17 Dec 2026): Phase 56 (guides 5.3/5.4: account close, sign-out, company name, jobs, files, late tag, above columns) DONE (offline 9/9 iteration_14 + live builder) · Phase 24 app ↔ website sync DONE (7 + 11 checks, iterations 15–16, 0 fails) · Phase 25 final verification DONE live: 75 reports + 19 levels + 34 views, 616,858 values, 0 differ; Checking 38/38; Check everything 3×109; files 20/20; fixes F-25-1..3; SIGN-OFF.md written. Waiting on owner: SIGN-OFF review, phone test (PHONE-TEST.md), Accept for entry forms.

Status (17–18 Dec 2026 night): Phase 57 (app pipeline for next 30 reports, website 5.5.0) DONE — live 216,143 values 0 differ; independent 7/7 (iteration_17) · Phase 58 elegance DONE (look/v5) · Phase 59 motion DONE (look/v6) · Phase 60 finishing DONE (keypad digits contrast fixed, theme crossfade removed for readability, morph defer with unchanged request timing) · independent offline regression iteration_18 pass (nav-safety check fixed later). Live regression of 58–60 pending website wake.

Status 19 Dec 2026: phases 64–75 BUILT (offline + partial live). Independent tester: 64–68 offline 7 pass; 69–75 live run blocked (website asleep) — pending. WEBSITE-FINAL ready (paste: WEBSITE-FINAL-PASTE.md; full via expo preview /website-final.md).

Phase 76 (visual hierarchy, offline) + Phase 77 (tabs/filters/results LIVE) added 19 Dec; 77 runs first while website awake.

Overnight 20–21 Dec 2026 (owner asleep, full authority): phases 80–87 BUILT + independently tested offline (iterations 27–32 all pass after F-81b): 80 light lens + All Reports fps 56–58; 81 delight moments; 82 Android readiness (ANDROID-READY.md); 83 lightness (assets −50%); 84 light theme glass; 85 Madad + Naya kya hai + docs; 86 Checking premium (fps 52); 87 Home order + hero card. Known misses: light lens 6.0/6.5, Home critique 7/7.5, light refusal 6/7. Live-only pending: file name/type check, phases 76–79 live re-run.
