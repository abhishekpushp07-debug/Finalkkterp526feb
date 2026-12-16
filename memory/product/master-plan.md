# धर्म — Master plan: 1,000 pockets · 40 phases (25 pockets each)

Owner's order (15 Dec 2026): divide all remaining work into 1,000 pockets, 25 per phase = 40 phases. Work pocket by pocket; a blocked pocket → next pocket; a blocked phase → next phase. Never stop. No published test website (owner's decision): live work happens while the preview is awake; otherwise work runs on the **Website snapshot** (`/app/mobile/.snapshot/`, Phase 29) and on the guide.
Each phase's 25 pockets are written in detail in its own `phaseN/requirement.md` + `journeys.md` just before it starts (from what earlier phases really delivered). Golden + diamond rules apply to every pocket: website is the only source of figures/rights; no website code edits by the app team; tests only in ST7301 / WA2606 / TE3200; no PIN/token stored; small isolated pockets; nothing already tested changes except to fix a proven bug.

Legend: **L** = needs the live preview · **S** = can run on the snapshot / offline · **W** = waits for the website team · **O** = waits for the owner (Accept, phone, Play account)

| # | Phase | Pockets 25 × | Mode | State |
|---|---|---|---|---|
| 1 | Phase 12 — Reports check part 2 (24 reports) | 1–25 | L | DONE 24/24, 26,121 values, 0 differ |
| 2 | Phase 29 — Website snapshot (own offline guide) | 26–50 | L | DONE 2,134 answers, 42 MB; refresh each time preview wakes |
| 3 | Phase 13 — Reports check part 3 | 51–75 | S then L | DONE on snapshot |
| 4 | Phase 14 — Reports check part 4 | 76–100 | S then L | |
| 5 | Phase 15 — Reports check part 5 | 101–125 | S then L | |
| 6 | Phase 16 — Reports check part 6 | 126–150 | S then L | |
| 7 | Phase 17 — Reports check part 7 | 151–175 | S then L | |
| 8 | Phase 18 — Reports check part 8 | 176–200 | S then L | |
| 9 | Phase 19 — Reports check part 9 | 201–225 | S then L | |
| 10 | Phase 20 — Reports check part 10 + levels sweep | 226–250 | S then L | |
| 11 | Phase 30 — Offline suite to 81/81 (snapshot gaps, stale-data checks, website-refusal fixtures) | 251–275 | S | |
| 12 | Phase 31 — Code health: unit tests for door.ts, fmt/format, filters, decision, masters held; lint advisory review | 276–300 | S | |
| 13 | Phase 32 — Accessibility: TalkBack labels, 200 % font, focus order, touch targets, colour-blind checks | 301–325 | S | |
| 14 | Phase 33 — Speed & weight: cold start, bundle split, image weights, list virtualisation, memory | 326–350 | S | |
| 15 | Phase 34 — Security & privacy audit: storage, logs, screenshots/recents, deep links, dependency audit, release config | 351–375 | S | |
| 16 | Phase 35 — Flux polish 2: remaining surfaces (Check pill squish, filter option rows, report headers, story viewer, books, masters forms, error/empty states) | 376–400 | S | |
| 17 | Phase 36 — Error, empty and slow states: every status line, offline, 409/423 retry, TE3200 empty company | 401–425 | S | |
| 18 | Phase 21 — Company separation ST7301 ↔ WA2606 ↔ TE3200 | 426–450 | S then L | |
| 19 | Phase 22 — Roles & rights (Owner, Checker, Supervisor, custom rights) | 451–475 | S then L | |
| 20 | Phase 23 — Same number on every screen (Home ↔ stories ↔ reports ↔ books ↔ Checking) | 476–500 | S then L | |
| 21 | Phase 24 — App ↔ website round trips (Checking decision, masters save, link/unlink, sign-in, new company) | 501–525 | L | |
| 22 | Phase 37 — DONE (guide 5.1.0: 50 reports + दिखाओ; check 11/13, 2 were 5.2.0 drift) · was: Website's "50 main reports" plan: adapt app when its new guide version lands (50-list, "दिखाओ" view picker, Approval Workflow As-on / From–To, background Check everything with progress + "तैयार", background export jobs, compressed answers) | 526–550 | W then L | waits for website guide |
| 23 | Phase 38 — Guide 5.2.0: 75 reports, Naye reports + Important story, form_of, guide tolerance | 551–575 | L | in build |
| 24 | Phase 39 — Release build readiness: icon/splash/adaptive, versionCode, permissions, release_check, APK smoke on emulator-like web | 576–600 | S | |
| 25 | Phase 40 — Owner's phone test round (PHONE-TEST.md) + fixes from his notes | 601–625 | O | |
| 26 | Phase 41 — Play Console internal testing pack (listing, data safety, screenshots with demo data, privacy URL) | 626–650 | S/O | |
| 27 | Phase 42 — Account deletion in app (needs website W-26) + public listing checks | 651–675 | W | |
| 28 | Phase 43 — Brand isolation for future ContractPe (all brand values in brand.ts, no-darshan mode checks) | 676–700 | S | |
| 29 | Phase 25 — Final verification of the reports programme (re-run all, sign-off doc) | 701–725 | L | |
| 30 | Phase 44 — Guide Phase 2 entry forms: create foundation (drafts, Jaanch/Save, save key, photos) | 726–750 | O (Accept) | locked |
| 31 | Phase 45 — Entry: Bill / Challan | 751–775 | O | locked |
| 32 | Phase 46 — Entry: Payment | 776–800 | O | locked |
| 33 | Phase 47 — Entry: Wallet | 801–825 | O | locked |
| 34 | Phase 48 — Entry: P2 | 826–850 | O | locked |
| 35 | Phase 49 — Entry: Government | 851–875 | O | locked |
| 36 | Phase 50 — Entry: Contract / Subcontract | 876–900 | O | locked |
| 37 | Phase 51 — Entry: Salary + remaining forms | 901–925 | O | locked |
| 38 | Phase 52 — Entry forms parity & round trips | 926–950 | O/L | locked |
| 39 | Phase 53 — Grand regression (everything, Light/Dark, 3 roles, 3 companies) | 951–975 | S+L | |
| 40 | Phase 54 — Play Store release + handover | 976–1000 | O | |

Order rule when the preview sleeps: Phases 13–20 run their snapshot lines (R-1…R-3, R-5, R-7 on recorded answers) and mark live-only lines "live pending"; then S-phases 30–36, 39, 43. When the preview wakes: refresh snapshot (Phase 29 recorder) → finish "live pending" lines → L-phases.
Entry forms (30–38) stay locked until the owner accepts guide Phase 0 + 1 (his own rule).

## Owner's order (16 Dec 2026) — "Abhi nahi" for entry forms
Entry forms stay locked. Priority until the owner is fully satisfied with **the 75 main reports + Checking dashboard**, company-wise, and **100 % sign-in / sign-up sync app ↔ website**:
1. Phase 39 — adapt guide 5.3.0 (needs the 5.3.0 guide ZIP from the preview: L).
2. Phase 24 — App ↔ website sync round trips, real UI on both sides (L, test companies only): app sign-up → website login UI; website sign-up UI → app sign-in; app join → website approve → app sign-in; Checking decision app → website and website → app; masters change both ways; link/unlink; sign out.
3. Phase 25 — Final verification focused on the 75 reports + all दिखाओ views + Checking dashboard, under the current guide (L, snapshot fallback).
4. Phase 55 (new) — Checking dashboard deep pass: every tab/chip/filter/status, entry sheet, photos, decision ring per role, counts parity, long lists, empty/slow/error states (S then L).
5. Phases 35, 36 (offline polish + states), 39 release readiness, 43 brand isolation for ContractPe.
