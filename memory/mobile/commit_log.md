## Iteration — Phase 27 pocket 24: contrast tokens
- **Commit**: base 8e1da1ab760597a41d9fd825a20c8b8234a86bc1 (changes on top, auto-commit)
- **Date**: 2026-12
- **Changes**: theme muted Light #5F7887→#4F6878, Dark #8AA3B2→#9BB3C1; new tokens badge #C2185B / onBadge #FFFFFF (both themes); BottomBar Checking badge uses them. Ratios: muted L ≥5.03, D ≥5.34, badge 5.87.
- **Files modified**: mobile/src/theme.ts, mobile/src/ui/BottomBar.tsx, mobile/PROGRESS.md
- **Web files referenced**: none (look-only token pocket)
## Iteration — Phase 27 pocket 24 follow-up: FilterPill badge
- **Commit**: base 8e1da1ab760597a41d9fd825a20c8b8234a86bc1 (auto-commit)
- **Changes**: FilterPill badge rose/onBrand → badge/onBadge. No other solid-rose + white surfaces exist (rest are roseGlass + roseInk). PROGRESS row 24 updated.
- **Lint note**: `yarn lint` = `expo lint` (eslint 9.25 + eslint.config.js → eslint-config-expo/flat, eslint-plugin-react-hooks 7.1.1 compiler rules) reports 8 errors; agent lint_javascript tool reports clean on the same files (different config).
- **Files modified**: mobile/src/filters/FilterPill.tsx, mobile/PROGRESS.md
## Iteration — Phase 26 PART 1 (pockets 1–8): sign in like the website
- **Commit**: base 8e1da1ab760597a41d9fd825a20c8b8234a86bc1 (auto-commit after)
- **Date**: 2026-12-14
- **Changes**: src/brand.ts (D-22); door LIVE_BASE from brand + exported HOST; auth client (login / signup company / signup employee → HOST/api/auth/*, website lines like authErrorMessage, token memory-only via openSession); Welcome sheet (Sheet + Segmented + Pane form + LiquidFill pill + link-code row); Sign in / New company (code card + copy) / Join forms; keystore sign_in {code, phone}; Keypad signIn prop = quick PIN (silent refusal); Darshan door order D-15; release_check greps server + path; expo-clipboard ~58.0.4.
- **Files modified**: mobile/src/brand.ts, mobile/src/auth/{client,Field,SignInForm,NewCompanyForm,JoinForm,Welcome}.ts(x), mobile/src/door.ts, mobile/src/keystore(.web).ts, mobile/src/Keypad.tsx, mobile/app/index.tsx, mobile/app/(shell)/(tabs)/home.tsx, mobile/scripts/release_check.sh, mobile/package.json, mobile/PROGRESS.md, mobile/look/v2/phase26/*
- **Web files referenced**: /app/backend/routers/auth.py (read only), frontend/src/context/AuthContext.js, frontend/src/pages/LoginPage.js, frontend/src/utils/authForm.js
- **Not done live**: preview test website /api answered 404 for the whole run → ST7301 live sign-in + live link-code still to run.
## Iteration — Phase 26 PART 1 live + PART 2 (pockets 9–18)
- **Commit**: base 8e1da1ab760597a41d9fd825a20c8b8234a86bc1
- **Date**: 2026-12-14
- **Changes**: new preview host (mobile/.env, scripts/verify/core.py, .emergent/scripts/checks/*.mjs, test_credentials host line); Session.code marks a website sign-in; Settings Sign out (confirm) vs Unlink, "Company code" line; W-26 in pending.md; PROGRESS Phase 26 live table + PART 2 rows; look/v2/phase26 settings + live shots.
- **Live seeds**: new company TE3200 "TEST APP Co 1955" (owner TEST APP Owner; phone in test_credentials.md); join "TEST APP Join 1955" into ST7301, rejected. phones: [] at the end.
- **Files modified**: mobile/app/(shell)/profile.tsx, mobile/src/door.ts, mobile/src/auth/client.ts, mobile/.env, mobile/scripts/verify/core.py, mobile/PROGRESS.md
## Iteration — Phase 28 Flux PART 1 (pockets 1–9)
- **Commit**: base 8e1da1ab760597a41d9fd825a20c8b8234a86bc1
- **Changes**: src/ui/flux/{Iris,Pearl,ElasticString,HoldLiquid}.tsx; Lens iris; SlidingBubble oversize/round + Segmented track rim; Toggle Liquid Switch; BottomBar Lens Tabs + Magnify; PlusBubble pearl lens + squish (Press onPressIn/Out); Frame + Checking elastic string; Darshan hold liquid. Web: animated SVG 'd' does not update → liquid uses transforms; string uses JS copy on web only.
- **Bundle**: +34,249 bytes JS.
## Iteration — Phase 28 Flux PART 2 (review + pockets 10–21)
- **Changes**: review tuning (switch 64×36, rims 1.8–2.2, halos, pearl specular, hold 18 % strip, string 2 dp / droplet 22); chips pane; LiquidFill iris rim + Press squish on main pills; Sheet IrisEdge; FormPane faint rim; Flux Dark (#05060A surface, light silk at 12 % + near-black veil, dark silk images dropped); AB1234 placeholder; 429 lines verified.
- **Evidence**: look/v3/*-sample.png (guide samples routed test-side, website 404), look/v3/compare/*, look/v3/index.md. Mock: /tmp/mock28.py, shots: /tmp/shots28.py.
- **Size**: JS 5,592,087 (+35.5 KB vs Phase 27), assets −19.7 KB.
## Iteration — Phase 28 fix round (F-28a…d)
- theme light tone teal #0A6A61, rose #AD304B, muted #465E6E; Sheet Escape (web) + bottom-centre grow via translate; Frame wordmark shrink via translate (no transformOrigin); SlidingBubble travel = 420 ms ease-out-back timing (spring wobbled on web), testID tab-lens. phones [] after unlink-all.

## Phase 28 F-28e — chapter donut transform-origin warning
- **Commit**: 8e1da1ab760597a41d9fd825a20c8b8234a86bc1 (working tree)
- **Date**: 2026-12-14T21:55:17Z
- **Changes**: Charts.tsx donut G uses transform="rotate(-90 64 64)" instead of rotation/origin (react-native-svg web emitted transform-origin DOM prop). Maker key warning was a sample-data artifact; no Maker change.
- **Files modified**: mobile/src/report/Charts.tsx, mobile/PROGRESS.md

## Phase 28 F-28f — Light gold token
- **Commit**: 8e1da1ab760597a41d9fd825a20c8b8234a86bc1 (working tree)
- **Date**: 2026-12-14T22:23:01Z
- **Changes**: tones.light.gold #9A6A12 → #895E10 (register Unchecked figure 5.61:1; Checking gold labels ≥ 4.86:1)
- **Files modified**: mobile/src/theme.ts, mobile/PROGRESS.md

## Offline batch O-1..O-6
- **Commit**: 8e1da1ab760597a41d9fd825a20c8b8234a86bc1 (working tree)
- **Date**: 2026-12-15T09:20:09Z
- **Changes**: O-1 sample-only toast (String.prototype.sub via "... N more" tile) fixed test-side; O-2 8 lint errors all advisory (no code change); O-3 STORE/HANDOVER/WORDS for Phase 26/28 (Data safety, W-26); O-4 PHONE-TEST.md; O-5 release readiness in PROGRESS; O-6 offline runner scripts/offline-checks (42 PASS / 30 data / 9 need website). Findings: Light tone.green Payment label 4.37–4.39 (F-28g suggested); p28-elastic-pull timing flake.
- **Files modified**: mobile/STORE.md, HANDOVER.md, WORDS.md, PHONE-TEST.md (new), PROGRESS.md, scripts/offline-checks/* (new), look/v3/fixes/f28f-*.png

## Phase 28 F-28g — Light green token
- **Date**: 2026-12-15T09:26:03Z
- **Changes**: tones.light.green #1B7F4B → #187243 (Checking Payment label 5.45 brightest / 4.98 darkest)
- **Files modified**: mobile/src/theme.ts, mobile/PROGRESS.md

## Phase 12 verification part 2
- **Date**: 2026-12-15T21:56:21Z
- **Changes**: 24 reports verified (0 FAIL, 26,121 values, 0 differ); harness sign-in via app quick PIN + curl; harness fixes (more-groups shape, file about, story settle, kept required value, direct level).
- **Files modified**: mobile/scripts/verify/core.py, harness.py, REPORTS-CHECK.md, reports-check/*, PROGRESS.md

## Phase 29 website snapshot
- **Date**: 2026-12-15T22:39:41Z
- **Changes**: .snapshot/ (gitignored, Metro blockList) with 2,134 recorded GET answers (42 MB); record.py + SNAPSHOT.md; run.mjs/samples.mjs read snapshot first. Offline suite 55/81 (was 42).
- **Files modified**: mobile/.gitignore, metro.config.js, scripts/offline-checks/{record.py,SNAPSHOT.md,run.mjs,samples.mjs}, PROGRESS.md

## Phase 13 verification part 3 (snapshot)
- **Date**: 2026-12-16T00:15:44Z
- **Changes**: harness snapshot mode (core.py snap(), harness.py snap_labels, legend); 24 reports S/live pending; 73,908 values 0 differ; no app changes.
- **Files modified**: mobile/scripts/verify/core.py, harness.py, REPORTS-CHECK.md, reports-check/*, PROGRESS.md

## Phases 14–16 verification parts 4–6 (snapshot)
- **Date**: 2026-12-16T01:21:55Z
- **Changes**: 72 reports on the snapshot (S/LP); 293,531 values, 0 differ; harness fixes: id-less identical rows are not page duplicates; R-3 uses latest drawn position. No app changes.
- **Files modified**: mobile/scripts/verify/harness.py, REPORTS-CHECK.md, reports-check/*, PROGRESS.md

## Phases 17–20 verification parts 7–10 (snapshot) + levels sweep
- **Date**: 2026-12-16T03:19:50Z
- **Changes**: 96 reports on the snapshot; 387,375 values, 0 differ; W-27 (quick.people.transactions default 400); harness R-5 walk cap; sweep.py 240/240 covered. No app changes.
- **Files modified**: mobile/scripts/verify/harness.py, sweep.py, REPORTS-CHECK.md, reports-check/*, PROGRESS.md; memory/product/pending.md (W-27)

## Iteration (Phases 30–31) — Phases 30 (offline suite) + 31 (unit tests)
- **Commit**: 8e1da1ab
- **Date**: 2026-12-16T04:09:08Z
- **Changes**: offline runner masters/lists search fixtures + rejected-join auth fixture (all labelled `fixture` with source), `live only` classification with reasons (22), p28-elastic-pull idle wait made timing-safe; jest-expo unit tests (77 tests, 5 suites), dev-only deps
- **Files modified**: scripts/offline-checks/run.mjs, scripts/offline-checks/OFFLINE-SUITE.md, /app/.emergent/scripts/checks/p28-elastic-pull.mjs, jest.config.js, tests/unit/*, package.json (yarn add -D), PROGRESS.md
- **Web files referenced**: none (app code unchanged)

## Iteration (Phase 37) — guide 5.1.0: first 50 reports + दिखाओ
- **Commit**: 8e1da1ab
- **Date**: 2026-12-16T07:06:42Z
- **Changes**: GUIDE 5.1.0; dikhao types/parser + specIndex; All Reports from catalog only; दिखाओ chooser (in-place view switch, filter carry); Check everything sheet with nothing_to_check; snapshot refreshed under 5.1.0; live JRN-370…379; 2 saved checks updated, 1 new offline check; 7 unit tests
- **Files modified**: src/pipeline.ts, src/content.ts, src/report/{ReportScreen.tsx,Dikhao.tsx,views.ts,CheckAllSheet.tsx}, app/(shell)/report/[id].tsx, app/(shell)/all-reports.tsx, tests/unit/dikhao.test.ts, scripts/verify/{live37.py,mapping_audit.py}, scripts/offline-checks/record.py, MAPPING.md, WORDS.md, PROGRESS.md

## Iteration (Phase 38) — guide 5.2.0: 75 reports, Naye reports, Important story, form_of
- **Commit**: 8e1da1ab
- **Date**: 2026-12-16T08:42:37Z
- **Changes**: GUIDE 5.2.0 + newerMinor tolerance + Settings info dot; naye parser; Home Naye section (glass/flux); Important story at place 2; form_of lines; All Reports none-line; snapshot under 5.2.0; live JRN-380…387; harness Phase 38 (31 rows, 100,986 values, 0 differ); 3 saved checks updated, 1 new offline check; 6 unit tests
- **Files modified**: src/pipeline.ts, src/content.ts, src/home/Naye.tsx, app/(shell)/(tabs)/home.tsx, app/(shell)/profile.tsx, app/(shell)/all-reports.tsx, tests/unit/naye.test.ts, scripts/verify/{harness.py,live37.py,live38.py,views_r1.py,rights_api.py,mapping_audit.py}, scripts/offline-checks/run.mjs, scripts/a11y/naye-shot.mjs, MAPPING.md, WORDS.md, PROGRESS.md, REPORTS-CHECK.md

## Iteration (Phase 33 pocket 1) — speed baseline, stopped (preview awake)
- **Commit**: 8e1da1ab
- **Date**: 2026-12-16T09:17:09Z
- **Changes**: test-side measuring script + baseline numbers; SPEED.md; no app code change
- **Files modified**: scripts/speed/measure.mjs, scripts/speed/runs/p1-*.txt, SPEED.md, PROGRESS.md
- **Web files referenced**: none

## Iteration (Phase 33 pockets 2–25) — speed and weight
- **Commit**: 8e1da1ab
- **Date**: 2026-12-16T10:42:59Z
- **Changes**: F-33-1 per-file lucide icons (src/icons.ts); F-33-2 Latin Noto subset; F-33-3 first book estimate at once; measuring scripts; SPEED.md
- **Files modified**: src/icons.ts (new), 43 icon importers (src/**, app/**), assets/fonts/NotoSans-*.ttf, app/(shell)/book/make.tsx, jest.config.js, scripts/speed/*, SPEED.md, PROGRESS.md
- **Web files referenced**: none

## Iteration (Phase 34) — security and privacy audit
- **Commit**: 8e1da1ab
- **Date**: 2026-12-16T10:57:49Z
- **Changes**: F-34-1 NetInfo reachability check off; F-34-2 safe export file names; audit script + run; SECURITY.md; 3 unit tests
- **Files modified**: src/checking/online.ts, src/report/files.ts, tests/unit/security.test.ts, scripts/security/{audit.mjs,audit-run.json}, SECURITY.md, PROGRESS.md
- **Web files referenced**: none

## Iteration (Phases 21–23) — company separation, roles and rights, parity (live window)
- **Commit**: 8e1da1ab760597a41d9fd825a20c8b8234a86bc1 (base; work uncommitted at time of writing)
- **Date**: 2026-12-16
- **Changes**: F-23-1 web fit for long tile figures (src/ui/Txt.tsx); unit tests tests/unit/parity.test.ts; verify scripts separation*.py, rights_more.py, rights_app.py, parity_api.py, parity_app.py; core.py login_row for WA2606/TE3200 owners; SEPARATION.md, RIGHTS.md, PARITY.md; pending W-31, W-32
- **Files modified**: mobile/src/ui/Txt.tsx, mobile/tests/unit/parity.test.ts, mobile/scripts/verify/*, mobile/SEPARATION.md, mobile/RIGHTS.md, mobile/PARITY.md
- **Web files referenced**: none (external website pipeline via owner-app/v1)

## Iteration (Phases 55, 35, 36) — Checking deep pass, Flux polish 2, states (offline)
- **Commit**: d29fb970519a6f2112d9f7b1d1c27aa9ce829ff5 (base; work in progress uncommitted at time of writing)
- **Date**: 2026-12-16
- **Changes**: F-55-1 Press disabled on web; F-55-2 5xx website detail; Check pill squish + motion unify (motion.snap); F-35-1 master "Chalu" contrast; F-36-1 aborted shared read; F-36-2 failed book/file app line; SlowLine; Problem auto-retry online; scripts/checking (deep.mjs, rig55.mjs), scripts/look/v4.mjs, scripts/states/states.mjs; CHECKING.md, STATES.md, PROGRESS sections; look/v4 before/after; W-33
- **Files modified**: src/ui/Press.tsx, src/door.ts, src/checking/DecisionBar.tsx, src/checking/Photos.tsx, src/ui/Toast.tsx, src/ui/Toggle.tsx, src/ui/Frame.tsx, src/theme.ts, app/(shell)/(tabs)/checking.tsx, app/(shell)/(tabs)/home.tsx, app/(shell)/story/[key].tsx, app/(shell)/master/[key]/index.tsx, app/(shell)/book/[id]/index.tsx, src/books/BookFile.tsx, src/report/ReportBody.tsx, src/ui/Problem.tsx, src/ui/SlowLine.tsx (new), tests/unit/door.test.ts
- **Web files referenced**: none (guide /app/docs/owner-app 01-PIPELINE §13, 05-APP-RULES §4)

## Iteration (Phases 39, 43) — release readiness + D-43, brand isolation (offline)
- **Commit**: d29fb970519a6f2112d9f7b1d1c27aa9ce829ff5 (base; work in progress uncommitted at time of writing)
- **Date**: 2026-12-16
- **Changes**: D-43 needsNewApp + NewAppNeeded + VersionGate; scripts/release/d43.mjs; STORE/PHONE-TEST/HANDOVER updates; brands/ (dharm, contractpe placeholder art), app.config.js dev switch writing src/brand.active.ts; non-darshan front; wordmark from brand; scripts/brand/*; BRAND.md; unit tests version + brand
- **Files modified**: src/pipeline.ts, src/shell.tsx, app/(shell)/_layout.tsx, src/ui/NewAppNeeded.tsx (new), src/brand.ts, src/brand.active.ts (new, generated), src/darshan.ts, app/index.tsx, app/_layout.tsx, src/auth/JoinForm.tsx, src/ui/Frame.tsx, brands/** (new), app.config.js (new), tests/unit/{version,brand}.test.ts
- **Web files referenced**: none

## Iteration (Phase 56) — guides 5.3.0 + 5.4.0: reports, Checking, account (live window)
- **Commit**: 549db69cf7971066dcb11172980ed9c5645f7173 (base; work uncommitted at time of writing)
- **Date**: 2026-12-16T22:18:42Z
- **Changes**: GUIDE 5.4.0; D-45 above cells; D-46 late tag (India time); D-47 jobs (Check everything + big files, Poller 3 s, pause/resume); D-48 either gate; D-49 empty catalog; D-50 company name + closes_at; D-51 POST /sign-out; D-52 Account band karo (staff / Owner + company code / Staff ki maang); snapshot refresh 5.4; live56.py + p56.mjs; contrast screens; STORE delete-account link; MAPPING/WORDS/PROGRESS; W-34…W-37
- **Files modified**: src/pipeline.ts, src/format.ts, src/icons.ts, src/report/{above.ts,jobs.ts,Rows.tsx,Footer.tsx,CheckAllSheet.tsx,ReportScreen.tsx,types.ts,files.ts,files.web.ts}, src/books/LiquidProgress.tsx, src/checking/{LateTag.tsx,EntryCard.tsx,EntrySheet.tsx,types.ts}, src/filters/{FilterPanel.tsx,model.ts}, src/ui/Empty.tsx, src/account/{close.ts,PinForm.tsx}, app/(shell)/{account.tsx,profile.tsx,all-reports.tsx,(tabs)/home.tsx}, tests/unit/{p56,version}.test.ts, scripts/{offline-checks/record.py,offline-checks/run.mjs,verify/core.py,verify/live56.py,p56/p56.mjs,a11y/contrast.mjs,states/states.mjs,release/d43.mjs}
- **Web files referenced**: none (website guide 5.4.0 copy in .snapshot/guide/5.3.0/g/, the website's own /settings/account bundle for words + company_code)

## Iteration (Phase 25) — final verification: 75 reports + 19 levels + 34 दिखाओ views + Checking (live window)
- **Commit**: 549db69cf7971066dcb11172980ed9c5645f7173 (base; work uncommitted at time of writing)
- **Date**: 2026-12-17T08:55:40Z
- **Changes**: F-25-3 Home Checking strip waits for the count unless the catalog has Checking (src/home/CheckingStrip.tsx, scripts/verify/strip25.py); F-25-1 page that does not move forward is not appended (table stops with a line; W-38); F-25-2 file runs held outside the button (src/report/fileRuns.ts) so a footer redrawn by paging keeps the background job; unit tests/unit/p25.test.ts; verify scripts final25.py, checking25.py, live25.py, look25.py; harness above/stuck mirrors, views_r1 gate + S, rights_app none-line, live_record IDS_FILE/LIVE_OUT; offline runner P24 checks live-only; SIGN-OFF.md; PHONE-TEST E; CHECKING/PROGRESS/REPORTS-CHECK Phase 25; pending W-38…W-43 + W-32/W-35 updates
- **Files modified**: src/home/CheckingStrip.tsx, src/report/useReport.ts, src/report/Footer.tsx, src/report/fileRuns.ts (new), scripts/verify/strip25.py (new), tests/unit/p25.test.ts (new), scripts/verify/{harness,live_record,views_r1,rights_app}.py, scripts/verify/{final25,checking25,live25,look25}.py (new), scripts/offline-checks/run.mjs, SIGN-OFF.md (new), PHONE-TEST.md, CHECKING.md, PROGRESS.md, REPORTS-CHECK.md, look/p25/**
- **Web files referenced**: none (website guide 5.4.x via owner-app/v1)

## Iteration (Phase 57) — the next 30 reports, guide 5.5.0 (landed on the preview during the phase)
- **Commit**: 6426d9381ad068f5b37308e4ceca562dcb38c971 (base; work uncommitted at time of writing)
- **Date**: 2026-12-17T19:59:10Z
- **Changes**: D-57a Home Naye `box` heading; D-57b direct file 409 shows the line (no job); D-57c All Reports lists naye groups (search 75+30); F-57-1 not-listed report address → calm line, nothing asked; F-57-2 report waits for the catalog (no bare ask); F-57-3 path-only `_open` = plain row; F-57-4 either panel opens on a real tap; GUIDE 5.5.0; recordings .snapshot/batch30 + guide 5.5.0; harness naye places + either gate + Q-570 scan + path-only skip; batch30.py, inventory30.py, batch30.json, p57.mjs, p57.test.ts; final25.py env-configurable; d43/states/p38 check: newer minor = 5.6.0
- **Files modified**: src/home/Naye.tsx, src/content.ts, src/pipeline.ts, app/(shell)/all-reports.tsx, src/report/{ReportScreen.tsx,ReportBody.tsx,Rows.tsx,fileRuns.ts}, tests/unit/{p57,version}.test.ts, scripts/verify/{batch30.py,inventory30.py,batch30.json,harness.py,final25.py,live25.py}, scripts/p57/p57.mjs, scripts/release/d43.mjs, scripts/states/states.mjs, READY-30.md, PROGRESS.md, MAPPING.md, PHONE-TEST.md, REPORTS-CHECK.md, reports-check/*.png, look/p57/**
- **Web files referenced**: none (website guide 5.5.0 via owner-app/v1)

## Iteration Phase 57 — next 30 reports (guide 5.5.0)
- **Commit**: 6426d9381ad068f5b37308e4ceca562dcb38c971 (work after this hash is auto-committed)
- **Date**: 2026-12-17
- **Changes**: batch30 recordings (owner 154 / checker 39 / supervisor 39, git-ignored); shape inventory (no new block kinds); D-57a Naye box heading, D-57b direct 409 line, D-57c All Reports naye groups; F-57-1 not-listed report by address (no ask), F-57-2 wait for catalog before asking, F-57-3 path-only row open not tappable, F-57-4 either panel auto-open on real tap; GUIDE 5.5.0; READY-30.md; W-44..W-47 findings
- **Files modified**: app/(shell)/report/[id].tsx, app/(shell)/all-reports.tsx, src/report/ReportScreen.tsx, src/report/ReportBody.tsx, src/report/Rows.tsx, src/home/Naye.tsx, src/content.ts, src/pipeline.ts, tests/unit/p57.test.ts, tests/unit/p56.test.ts, tests/unit/version.test.ts, scripts/p57/p57.mjs, scripts/verify/{batch30,inventory30,final25,harness,live25,batch30.json}, scripts/release/d43.mjs, scripts/states, READY-30.md, PROGRESS.md, MAPPING.md, PHONE-TEST.md, REPORTS-CHECK.md; checks p37-live-catalog-only/roles-checker/roles-supervisor
- **Web files referenced**: none (website guide 5.5.0 zip + live API)

## Iteration Phase 58 — elegance pass (look only) + 7b title-bar Files
- **Commit**: c5162b81b990befb2293d8dd673e8f1e37ad5945 (base; this work is auto-committed after it)
- **Date**: 2026-12-18
- **Changes**: D-55 type scale, D-56 ₹ regular weight, D-57 spacing + gutter, D-58 hierarchy (SectionLabel, about fold "aur"), D-59 tables (pinned frosted table name, zebra 2 %, rows ≥ 44, totals hairline, fade hint), D-60 skeleton shapes, D-61 illustration set (BRAND.art), D-62 icon stroke 1.75; 7b Files pill + sheet (same fileAsk / runFile); fixes F-58-1…7; look/v5 before/after + index.md
- **Files modified**: src/ui/{Txt,Frame,BottomBar,Bubble,Empty,Problem,PlusBubble,ToneBubble,StoryRing,NewAppNeeded,SectionLabel*,HScroll*,Illustration*}.tsx, src/theme.ts, src/icons.ts, src/report/{ReportBody,ReportScreen,Rows,Footer,Tiles,Simple,Dikhao,FilesPill*,fileAsk*}, app/(shell)/report/[id].tsx, src/home/{Naye,Books,Stories,CheckingStrip}.tsx, src/stories/StoryPage.tsx, src/filters/{FilterPanel,MultiPicker}.tsx, src/checking/{DecisionBar,EntryCard,LateTag}.tsx, src/masters/MasterField.tsx, src/auth/Field.tsx, src/Keypad.tsx, src/Hub.tsx, app/(shell)/{profile,account,all-reports,masters}.tsx, app/(shell)/(tabs)/{home,checking}.tsx, app/(shell)/master/[key]/{index,form,banks}.tsx, app/(shell)/book/make.tsx, app/(shell)/story/[key].tsx, brands/*/brand.ts, tests/unit/p58.test.ts, scripts/look/{v5,files7b}.mjs, scripts/a11y/{contrast,audit}.mjs, PROGRESS.md, MAPPING.md, PHONE-TEST.md, look/v5/
- **Web files referenced**: none (look only)

## Iteration 22 — Phase 59 motion & transitions (look + motion only)
- **Commit**: c5162b81b990befb2293d8dd673e8f1e37ad5945 (working tree on top; auto-commit pending)
- **Date**: 2026-12-18
- **Changes**: shared motion tokens + reduce-motion/Android 9–11 gates (`src/motion.tsx`); screen enter fade+24 px slide
  started one frame after mount; tile → title morph (Home grid, Naye) and story zoom from the ring (`src/ui/Morph.tsx`);
  sheet drag follows the finger with rubber band + scrim; staggered list entrance; press scale/sheen tokens; theme
  crossfade (`src/ui/ThemeFade.tsx`); same-address double-push guard (`src/openOnce.ts`); fixes F-59-1…5.
  Figures never tween (D-67). Offline 70/0 (42 live-only, 3 needs-website), unit 138/138, TSC clean, touched-file lint clean,
  release +9,900 B.
- **Files modified**: src/motion.tsx, src/ui/{Morph,ThemeFade,Frame,Press,Sheet,StoryRing}.tsx, src/openOnce.ts,
  src/home/{Grid,Naye,Stories,Books}.tsx, app/(shell)/all-reports.tsx, app/(shell)/story/[key].tsx, app/_layout.tsx,
  app/(shell)/_layout.tsx, src/auth/Welcome.tsx, tests/unit/p59.test.ts, scripts/look/{v6,fps59,input59}.mjs,
  look/v6/*, PROGRESS.md, MAPPING.md
- **Web files referenced**: none (snapshot data / offline runner only)

## Iteration 23 — Phase 60 finishing pockets (offline)
- **Commit**: c5162b81b990befb2293d8dd673e8f1e37ad5945 (working tree on top; auto-commit pending)
- **Date**: 2026-12-19
- **Changes**: report body waits for the morph landing (`Flying` context), ghost starts a frame after drawing; keypad
  dark glass + ripple at rest spent, send pill dim 0.85; Light/Dark crossfade removed (unreadable frames) → instant;
  deep-link cold-start behaviour documented (MAPPING.md); tester check p59-nav-safety in-app + not-listed step;
  masters `held` writes via markStale/takeStale/holdRow (3 lint errors fixed, 2 left with reasons).
  Offline 74/0 (119), unit 138, tsc 0, release −509 B.
- **Files modified**: src/ui/{Morph,Frame}.tsx, src/report/ReportScreen.tsx, src/Keypad.tsx, src/auth/Field.tsx,
  app/_layout.tsx, src/ui/ThemeFade.tsx (deleted), src/masters/held.ts, app/(shell)/master/[key]/{form,index}.tsx,
  scripts/look/{fps59,req60,theme60}.mjs, scripts/a11y/contrast.mjs, scripts/checking/masters60.mjs, MAPPING.md,
  PROGRESS.md, look/v6/*; /app/.emergent/scripts/checks/p59-nav-safety.mjs
- **Web files referenced**: none

## Iteration 24 — Play Console pack (user's "Phase 41" brief; offline, test-side + docs only)
- **Commit**: c5162b81b990befb2293d8dd673e8f1e37ad5945 (working tree on top; auto-commit pending)
- **Date**: 2026-12-19
- **Changes**: demo company fixture (.snapshot/demo, gitignored, 455-name mapping, figures identical); 1080×1920 store
  shots per brand (10 each) from production web exports via the offline answers; feature graphic 1024×500 + icon 512;
  STORE.md (both brands, EN + Hinglish, Data safety, content rating), PRIVACY.md, PLAY-CHECKLIST.md; leak check 0/20.
  App bundle unchanged (release JS entry-45515092…, 3,386,515 B). Offline 74/0, unit 138, tsc 0.
- **Files**: scripts/store/{demo-fixture,shots,graphics}.mjs, store/{contractpe,dharm,old}/, STORE.md, PRIVACY.md,
  PLAY-CHECKLIST.md, PROGRESS.md
- **Web files referenced**: none

## Iteration Phase 61 — guide 5.5.1 adaptation (live)
- **Commit**: c5162b81b990befb2293d8dd673e8f1e37ad5945
- **Date**: 2026-12-18T07:35:36Z
- **Changes**: GUIDE 5.5.1; Category Kharch entry/ledger taps (catalog-listed guard, website-only stays plain); roop caption; snapshot 5.5.1; live61/rec61/checkall61/probe61; p57 pathOnly fixture; p37 carry check reads catalog files
- **Files modified**: src/pipeline.ts, src/report/Rows.tsx, src/report/Dikhao.tsx, src/report/ReportScreen.tsx, tests/unit/{p56,version}.test.ts, scripts/verify/*61.py, scripts/p57/p57.mjs, PROGRESS.md, MAPPING.md, REPORTS-CHECK.md
- **Web files referenced**: none (live pipeline + guide 5.5.1)

## Iteration Phase 61b — Site-box correction check (live, test-side only)
- **Commit**: c5162b81b990befb2293d8dd673e8f1e37ad5945
- **Date**: 2026-12-18T08:07:13Z
- **Changes**: no app code; catalog snapshot refreshed; guide 5.6.0 ZIP saved; live61b.py / values61b.py added; live61.py expectations updated (corrected §6, Settings shows the server's guide)
- **Files modified**: scripts/verify/{live61,live61b,values61b}.py, PROGRESS.md

## Iteration Phase 62 — guide 5.6.0 (multi-site, reverse entry "Asli entry", pins)
- **Commit**: c5162b81b990befb2293d8dd673e8f1e37ad5945
- **Date**: 2026-12-18T08:44:01Z
- **Changes**: GUIDE 5.6.0; query keeps plain commas (site=a,b); entry "Asli entry" pill (original.path); pins store + Home "Pinned" + title-bar toggle via PUT /pins (no optimistic flip); p62 offline + units + live harness
- **Files modified**: src/pipeline.ts, src/report/useReport.ts, src/pins.ts, src/home/Pinned.tsx, src/report/PinToggle.tsx, src/checking/original.ts, src/checking/types.ts, src/icons.ts, app/(shell)/(tabs)/home.tsx, app/(shell)/report/[id].tsx, app/(shell)/entry.tsx, tests/unit/{p62,p56,version}.test.ts, scripts/verify/{live62,rec62}.py, scripts/p62/*

## Iteration F-62-1 — fresh GET /pins before PUT
- **Commit**: c5162b81b990befb2293d8dd673e8f1e37ad5945
- **Date**: 2026-12-18T09:44:43Z
- **Changes**: setPin reads GET /pins, applies one change, PUTs; GET failure → line, no PUT; unit + offline fixture check; runner marks p62-live-ck-reverse-asli-wa2606 live-only
- **Files modified**: src/pins.ts, tests/unit/p62.test.ts, scripts/p62/p62.mjs, scripts/offline-checks/run.mjs, PROGRESS.md

## Iteration F-62-2 — deep link after PIN; All Reports search covers every catalog report
- **Commit**: f678e1304b3606fc58116b265d1040f5ec0e4a19
- **Date**: 2026-12-18T15:12:22Z
- **Files modified**: src/deepLink.ts, app/_layout.tsx, app/(shell)/_layout.tsx, app/(shell)/all-reports.tsx, tests/unit/f622.test.ts, scripts/p62/p62.mjs, PROGRESS.md, MAPPING.md; checks: p62-live-filter-panels-catalog.mjs

## Iteration F-62-3 — one re-ask on passing breaks; pins cap 8; Category Kharch + site 403 verified live
- **Commit**: a1f31b92b0caf3becfca379e45297f8f5345367d
- **Date**: 2026-12-18T16:33:35Z
- **Files modified**: src/door.ts, src/pins.ts, tests/unit/{door,p62}.test.ts, scripts/verify/{live623,core}.py, scripts/states/states.mjs, PROGRESS.md; checks: p8-smoke-checking-filter-404, p23-report-check-errors-unknown-block

## Iteration Phase 64 — report audit + "Entry coming soon" (zero writes)
- **Commit**: 5fc66bedbcccf7b9a57caa9e80cf078518cf7a79
- **Date**: 2026-12-18T21:25:34Z
- **Changes**: "+" sheet entry rows → one muted "Entry — coming soon" row; /create/* shows "Entry coming soon", no /create call; Phase 63 form kept as src/create/FormScreen.tsx (unreachable); rising sheet capped to 80 % (scrolls); live read-only cards audit (172 screens, light+dark) → CARDS-AUDIT.md; WEBSITE-FINAL.md "needs open target"; 3 before/after anatomy mocks (test-side)
- **Files modified**: src/PlusSheet.tsx, src/ui/Sheet.tsx, src/create/Soon.tsx (new), app/(shell)/create/[type].tsx, src/create/FormScreen.tsx (moved), CARDS-AUDIT.md, PROGRESS.md, scripts/verify/{audit64.py,audit64.js,check64.py}, scripts/p64/*, scripts/offline-checks/run.mjs
- **Web files referenced**: none (website answers only)

## Iteration Phase 65 — card anatomy app-wide + facts sheet (offline)
- **Commit**: 5fc66bedbcccf7b9a57caa9e80cf078518cf7a79
- **Date**: 2026-12-18T23:04:49Z
- **Changes**: shared renderer anatomy (tiles + rows), facts sheet for every field (tap without open / long press), chevron only with open, 5 accents, hero never cut (fit floor 0.45), RowCard memo; clutter median 14.22 → 8.00, worst 10.8; check65 0 differ / 0 unreachable; fps65 4× 51.4
- **Files modified**: src/report/{anatomy.ts,FactsSheet.tsx (new),Tiles.tsx,Rows.tsx,ReportBody.tsx}, src/ui/{Press.tsx,Txt.tsx}, tests/unit/p65.test.ts, scripts/verify/{anatomy65.py,check65.py,check65b.py,harness.py,audit64.py}, scripts/look/fps65.mjs, scripts/p65/report65.py, CARDS-AUDIT.md, PROGRESS.md
- **Web files referenced**: none (website answers only)

## Iteration Phase 66 — every open kind, facts-sheet links/Technical/copy, open count (offline)
- **Commit**: 5fc66bedbcccf7b9a57caa9e80cf078518cf7a79
- **Date**: 2026-12-19T00:09:55Z
- **Changes**: route.ts resolver (report/ledger, entry, checking, master, unknown → "Yeh rasta abhi phone par nahi hai"); chevron/drill only when the open leads here; facts sheet link line, Technical section, long-press copy; "N cards open aage"; glow on every row; harness: 100 drills traced/back 100/100, 0 invented; WEBSITE-FINAL needs-open regenerated with catalogue suggestions + P66-1..3
- **Files modified**: src/report/{route.ts,OpenCount.tsx (new),drill.ts,anatomy.ts,FactsSheet.tsx,Tiles.tsx,Rows.tsx,ReportBody.tsx,ReportScreen.tsx}, tests/unit/p66.test.ts, scripts/verify/{check66.py,check66b.py,tap66.py,anatomy65.py,check65.py,check65b.py}, scripts/p66/needs_open.py, reports-check/audit64/needs-open.json, PROGRESS.md
- **Web files referenced**: none

## Iteration Phase 67 — tables & long lists: panel lines, sticky column head + pinned date, Table view (frozen first column), N of M lines, quiet totals, empty state (offline)
- **Commit**: 5fc66bedbcccf7b9a57caa9e80cf078518cf7a79 (phases 64–67 still uncommitted on top of it)
- **Date**: 2026-12-19T01:43:00Z
- **Changes**: see iteration_phase67.md; check67 14/14, 0 differ (72,181 card values + 20,910 grid cells), 0 misaligned over 21 registers, Audit Trail 2,000 lines 60 fps at 4× (web export), heap 25.9 MB after 5,000 lines; ReportScreen Phase 66 line restored by hand after an accidental git checkout
- **Files modified**: src/report/{Rows.tsx,ReportBody.tsx} + new src/report/{grid.ts,segment.ts,Grid.tsx,TableParts.tsx,Sticky.tsx,pin.ts,keepToggle.ts,rowTap.ts,ReportParts.tsx}, tests/unit/p67.test.ts, scripts/verify/check67.py, scripts/p67/*, PROGRESS.md, memory/product/WEBSITE-FINAL.md (P67-1…5)
- **Web files referenced**: none (website answers only)

## Iteration Phase 68 — ⓘ report explanation row, aur padho notes, facts list + sab dekho, quiet headings, website-% bars, row _note in facts sheet (offline)
- **Commit**: 5fc66bedbcccf7b9a57caa9e80cf078518cf7a79 (phases 64–68 uncommitted on top; no git checkout/reset used)
- **Date**: 2026-12-19
- **Changes**: see iteration_phase68.md; fold median 17 px (146/147 ≤ 60), clutter median 8.00, 0 differ, 0 lost text, 0 wrong bars
- **Files modified**: src/report/{Tiles,Rows,Simple,ReportBody,ReportParts,TableParts,Grid,anatomy,OpenCount}.tsx/ts + new src/report/{Clamp,Bar,Explain,FactList}.tsx, {pct,lead}.ts; tests/unit/p68.test.ts; scripts/verify/{fold68,check68,anatomy65}.py; scripts/p68/*; PROGRESS.md; WEBSITE-FINAL.md (P68-1…5)
- **Web files referenced**: none

## Iteration Phase 69 — report page structure: one-line chips with ×, Hisse jump row, shaped skeleton, Dobara kholiye, Abhi ka (website time only), compact header (offline)
- **Commit**: 5fc66bedbcccf7b9a57caa9e80cf078518cf7a79 (phases 64–69 uncommitted on top; no git checkout/reset used)
- **Date**: 2026-12-19
- **Changes**: see iteration_phase69.md; order 0 deviations, overlap 0 at 360×740, 0 differ, first paint median 73 ms, offline suite 83/0
- **Files modified**: src/report/{ReportBody,ReportScreen,ReportParts,Sticky,keepToggle}.ts(x), src/ui/{Frame,Problem}.tsx + new src/report/{Chips,Hisse,Skeleton,AsOf}.tsx, {clear,shape}.ts, src/ui/headShrink.ts; tests/unit/p69.test.ts; scripts/verify/{order69,check69}.py; scripts/p69/paint69.mjs; scripts/p68/shot68.mjs (W/H/OUTDIR); PROGRESS.md; WEBSITE-FINAL.md (P69-1…4)
- **Web files referenced**: none

## Iteration Phase 70 — Finance reports one by one: groups, review, sense checks (test-side), shared presentation fixes (offline)
- **Commit**: 5fc66bedbcccf7b9a57caa9e80cf078518cf7a79 (phases 64–70 uncommitted on top; no git checkout/reset used)
- **Date**: 2026-12-19
- **Changes**: see iteration_phase70.md; groups 30/38/31/48 = 147; Finance reviewed 30/30, 35 weak card heroes → PRIORITY hints; sense checks 102 pass / 11 fail (NC-1…6) / 5 skip; 0 differ; order 0/0; offline 83/0; units 201
- **Files modified**: src/report/{Tiles,OpenCount,FactList,FilesPill}.tsx, src/ui/{Frame,Txt}.tsx + new src/report/tileFit.ts, src/ui/HeadTitle.tsx; tests/unit/p70.test.ts; scripts/p70/*; REPORT-GROUPS.md; REPORTS-REVIEW.md; PROGRESS.md; WEBSITE-FINAL.md (needs hero hint › PRIORITY Finance; numbers to check NC-1…6)
- **Web files referenced**: none (website answers only)

## Iteration Phase 71 — Bills / Payments / Parties: review 38/38, sense checks (test-side), sentence tiles full width (offline)
- **Commit**: 5fc66bedbcccf7b9a57caa9e80cf078518cf7a79 (phases 64–71 uncommitted on top; no git checkout/reset used)
- **Date**: 2026-12-19
- **Changes**: see iteration_phase71.md; 46 weak heroes → PRIORITY; sense 148 pass / 10 fail (NC-7…10) / 13 skip / 6 info; 0 differ; order 0/0; units 205
- **Files modified**: src/report/{tileFit.ts,Tiles.tsx}, src/ui/HeadTitle.tsx; tests/unit/{p70,p71}.test.ts; scripts/p71/*; scripts/p70/shot70.mjs; REPORTS-REVIEW.md; PROGRESS.md; WEBSITE-FINAL.md
- **Web files referenced**: none

## Iteration Phase 72 — Sites / Projects / Stock: review 31/31, sense checks (test-side), long table names on their own line (offline)
- **Commit**: 5fc66bedbcccf7b9a57caa9e80cf078518cf7a79 (phases 64–72 uncommitted on top; no git checkout/reset used)
- **Date**: 2026-12-19
- **Changes**: see iteration_phase72.md; 22 weak heroes → PRIORITY; sense 133 pass / 8 fail (NC-11…14, likely by design) / 4 skip / 2 info
- **Files modified**: src/report/TableParts.tsx; scripts/p72/*; REPORTS-REVIEW.md; PROGRESS.md; WEBSITE-FINAL.md
- **Web files referenced**: none

## Iteration Phase 73 — Labour / Salary / Wallet / Kharch / P2 / Govt: review 48/48, sense checks (test-side) (offline)
- **Commit**: 5fc66bedbcccf7b9a57caa9e80cf078518cf7a79 (phases 64–73 uncommitted on top; no git checkout/reset used)
- **Date**: 2026-12-19
- **Changes**: see iteration_phase73.md; 36 weak heroes → PRIORITY; sense 156 pass / 24 fail (NC-15…22) / 11 skip / 4 info; no app code change
- **Files modified**: scripts/p73/*; REPORTS-REVIEW.md; PROGRESS.md; WEBSITE-FINAL.md
- **Web files referenced**: none
- **Phase 73 live addendum**: snapshot refreshed (guide 5.6.0, 19 Dec); remanifest.py + atomic manifest save in record.py; NC-1…22 hold live, NC-23 new; 2 checking-status answers kept at 17 Dec for tester check p68-dark-long-figures; phones []/pins [] verified.
- **Phase 73 live fix**: commit 5fc66bed · remanifest newest-wins (catalog path clash) · daily-kharch 17 Dec answer kept for check67 · offline 83/0, check65 0 differ.

## F-73b — legal links + 5.6 §6–7 live
- **Commit**: 5fc66bed
- **Date**: 2026-12-19
- **Changes**: Settings Privacy Policy / Account delete links (LEGAL in src/brand.ts, src/home/LegalLinks.tsx); door.ts shows a website 502 BREAK line without an app re-ask; STORE/HANDOVER/PRIVACY docs.
- **Files modified**: src/brand.ts, src/home/LegalLinks.tsx, app/(shell)/profile.tsx, src/door.ts, tests/unit/door.test.ts, STORE.md, HANDOVER.md, PRIVACY.md, PROGRESS.md

## Phase 74 — website list wrap-up, cross-report, link + load-more fixes
- **Commit**: 5fc66bed
- **Date**: 2026-12-19
- **Changes**: WEBSITE-FINAL rewrite (generator + lint), CROSS-REPORT.md, linkParams (malformed p), footShown (no jump on load-more), jump74 measure.
- **Files modified**: src/report/linkParams.ts, app/(shell)/report/[id].tsx, src/report/ReportBody.tsx, tests/unit/linkParams.test.ts, scripts/p74/*, CROSS-REPORT.md, PROGRESS.md

## Phase 75 — a11y, speed, regression, sign-off
- **Commit**: 5fc66bed
- **Date**: 2026-12-19
- **Changes**: 44 px targets (Chips/Explain/TableParts/Sticky), scrim role, reduce-motion header, web fit re-measure, keepPlace rework; SIGN-OFF-REPORTS.md; scripts/p75/*, contrast.mjs --reports.

## F-75b — website-final served on preview (dev only)
- **Commit**: 5fc66bed
- **Changes**: scripts/share_website_final.sh, public/website-final.{md,zip}, release_check.sh guard, WEBSITE-FINAL-PASTE.md

## Phase 77 — tabs map, filters live
- **Commit**: 5fc66bed (uncommitted work on top)
- **Changes**: Hub specIndex (Outstanding Receivables tab), storyReports view-alone rule (Loans Register in Ledgers), scripts/p77/*, TABS-MAP.md, FILTERS-LIVE.md, WEBSITE-FINAL P-27..P-55
- **Files modified**: src/Hub.tsx, src/content.ts, scripts/p77/*, TABS-MAP.md, FILTERS-LIVE.md, PROGRESS.md

## Phase 76 — visual hierarchy
- **Commit**: 5fc66bed (uncommitted on top)
- **Files**: src/report/{tileLook.ts,TileChips.tsx,Tiles.tsx,ReportBody.tsx,ReportScreen.tsx,Chips.tsx,FactList.tsx,TableParts.tsx,Grid.tsx,anatomy.ts,Hisse.tsx,types.ts}, src/format.ts, tests/unit/{p65,p76}.test.ts, scripts/verify/{fmt.py,anatomy65.py}, scripts/p76/*

## Phase 78 — website answers used
- **Commit**: 5fc66bed (uncommitted on top)
- **Files**: src/report/{AsOf,ReportBody,ReportParts,anatomy,tileLook,FactsSheet,TableParts,Grid,types}.ts(x), src/ui/Badge.tsx, scripts/verify/anatomy65.py, scripts/p78/*, scripts/p76/scan76.mjs

## Iteration 79 — Phase 79 liquid-glass segments, orbs & cards (partial, stopped at 40 min)
- **Commit**: 5fc66bedbcccf7b9a57caa9e80cf078518cf7a79 (HEAD at the time; working tree ahead)
- **Date**: 2026-12-20 01:35 UTC
- **Changes**: droplet lens (SlidingBubble) + Mag + useShown; LiquidTabs on a glass track; LensSwitch (Light/Dark, Cards/Table); GlossPill (Naye Important); LiquidOrb (Home grid, Naye cards, All Reports GroupHead, percent TileBar); Pinned glass bubble row; dark aurora still; light other screens on sky silk.
- **Files modified**: src/ui/{Bubble,BottomBar}.tsx, src/ui/glass/Silk.tsx, src/home/{Grid,Pinned,Naye}.tsx, src/report/{Bar,Tiles,TableParts}.tsx, app/(shell)/{all-reports,profile}.tsx; new src/ui/{GlossPill,LiquidOrb,LensSwitch,orbTone}.ts(x), src/ui/glass/{Droplet,Mag,useShown}.ts(x), src/home/{GroupHead,groupLook}.ts(x), src/report/TileBar.tsx, assets/silk/aurora_dark.webp, scripts/p79/*
- **Web files referenced**: none (presentation only)

## Iteration 81 — Phase 81 delight moments
- **Commit**: f1ed249e (HEAD at the time; working tree ahead)
- **Date**: 2026-12-20
- **Changes**: time-of-day greeting (website name); one-time "Sab check ho gaya" droplet burst (pending → 0, per company / website day, no count stored); pull droplet stretch + splash (Home + new report pull-to-refresh = report's own re-read, native); pin pop on report + bubble lands on Home; file chip ripple; glass empty states (search / nothing pending / no pins) with kind lines; Darshan → Home diya glow 850 ms once per sign-in; gentle tab spring; light haptics (expo-haptics) on tab, +, pin, file ready, cheer; reduce-motion = instant.
- **Files modified**: new src/delight/{haptic,greeting,cheerStore}.ts, src/delight/{Greeting,Celebrate,Splash,Ripple,Pop,GlassArt,NoPins,DiyaGlow,usePull}.tsx, tests/unit/p81.test.ts, scripts/p81/*; changed (no line growth) app/(shell)/(tabs)/{home,_layout,checking}.tsx, app/(shell)/all-reports.tsx, src/ui/{Empty,BottomBar,PlusBubble}.tsx, src/ui/glass/Mag.tsx, src/ui/flux/ElasticString.tsx, src/home/Pinned.tsx, src/report/{PinToggle,Footer,ReportBody}.tsx; package: expo-haptics ~58.0.8
- **Web files referenced**: none (presentation only)

## Iteration 81b — F-81b lens label weight
- **Commit**: f1ed249e (working tree ahead)
- **Changes**: LensLabel (chosen Bold 700 / others Medium 500, reserved bold width, no layout shift); Bubble divider transparent instead of removed
- **Files modified**: new src/ui/glass/LensLabel.tsx; src/ui/Bubble.tsx, src/ui/LensSwitch.tsx; scripts/p81/weight81b.mjs

## Iteration 82 — Phase 82 Android readiness
- **Commit**: f1ed249e (HEAD at the time; working tree ahead)
- **Changes**: Home double-Back exit ask; offline strip + keep shown data on dropped re-reads + re-read on network return; VersionGate keeps screens on a later /version re-ask; 8 s slow line + Dobara; resume reopens the same screen after PIN; file MIME + Android "Downloads me rakho" / "Share karo"; VIBRATE unblocked (haptics); ANDROID-READY.md, PHONE-TEST.md §H
- **Files modified**: new src/android/{useExitBack,backOnline,fileOut}.ts, src/android/OfflineStrip.tsx, tests/unit/p82.test.ts, scripts/p82/verify82.mjs, ANDROID-READY.md; app.json (blockedPermissions), app/_layout.tsx, app/(shell)/_layout.tsx, app/(shell)/(tabs)/{home,checking}.tsx, src/{shell,deepLink}.ts(x), src/report/{useReport,files}.ts, src/report/{Skeleton,ReportBody}.tsx, src/ui/SlowLine.tsx, PHONE-TEST.md

## Iteration 83 — Phase 83 lightness + scroll place after PIN
- **Commit**: f1ed249e (working tree ahead)
- **Changes**: fonts subset (scripts/p83/subset83.sh) + phone ships 5 faces (src/fontFiles.ts / .web.ts); Darshan WebP q70; orbs PNG→WebP; 3 unused silk removed; production tree shaking env in .env; React.lazy ReportScreen (report route, Hub); sessionCache (memory, /catalog + Home count, kept over PIN lock); resumePlace + useKeptPlace key (scroll place after PIN); WEIGHT.md
- **Files**: new src/android/{sessionCache,resumePlace}.ts, src/fontFiles(.web).ts, tests/unit/p83.test.ts, scripts/p83/*, WEIGHT.md; changed src/{shell,theme,deepLink,Hub}.ts(x), src/ui/{keptPlace,OrbImage}.ts(x), app/_layout.tsx, app/(shell)/report/[id].tsx, app/(shell)/all-reports.tsx, src/report/ReportBody.tsx, assets/{fonts,darshan,orbs,silk}, .env

## Iteration Phase 84 — light theme glass polish
- **Commit**: f1ed249e (base; work uncommitted on top)
- **Date**: 2026-12-21
- **Changes**: light glass tokens + glassFace, rose bloom silk, keypad glass, AA token fixes, lazy toast in fileOut
- **Files modified**: src/theme.ts, src/ui/Glass.tsx, src/ui/glass/Silk.tsx, src/checking/EntryCard.tsx, src/home/GroupHead.tsx, src/home/ReportItem.tsx, src/report/{Tiles,TileChips,Rows,FactsSheet}.tsx, src/report/segment.ts, src/PlusSheet.tsx, src/filters/FilterPanel.tsx, src/stories/StoryCard.tsx, src/Keypad.tsx, src/android/fileOut.ts; scripts/p84/*
- **Web files referenced**: none (presentation only)

## Iteration Phase 85 — in-app help, "Naya kya hai", docs
- **Commit**: f1ed249e base (work uncommitted on top)
- **Changes**: Madad screen (14 cards, ContractPe 13), tiny theme SVG art, Naya kya hai once per version (news_seen; web: only on a real version change), Settings rows, HANDOVER / PHONE-TEST (40 steps) / STORE refreshed
- **Files**: app/(shell)/help.tsx, src/help/{cards.ts,HelpArt.tsx,news.ts,WhatsNew.tsx}, app/(shell)/profile.tsx, app/(shell)/_layout.tsx, tests/unit/p85.test.ts, scripts/p85/help85.mjs

## Iteration Phase 86 — Checking premium language
- **Commit**: f1ed249e base (uncommitted on top)
- **Changes**: EntryCard anatomy (type · number / hero / one line / chips), DoneDrop liquid done + haptic, refusal box glass, retry 48 px, first-8 stagger; p86 contract unit test; scripts/p86/check86.mjs fixtures (0 writes)
- **Open**: Checking list fps 41–43 at 4× CPU (Must 50) — not the card look; profile the tab's scroll path

## Iteration F-86b — Checking list fps
- **Commit**: (uncommitted on top of f1ed249e)
- **Changes**: EntryCard memo + Pressable + light bubble/badge + memo svgs + own gap; FlashList scrollEventThrottle 32, drawDistance 250, mVCP disabled. Probe flags in scripts/p86/check86.mjs (PROF86, CSS86, NOFX86, IDLE86)
- **Result**: 41 → 52 fps (3-run median) at 4× CPU, 500 entries

## Iteration Phase 87 — Home first impression
- **Commit**: (uncommitted)
- **Changes**: HeroCard (current-status hero tile + Abhi ka), Home order, Home-shaped skeleton, Checking card → All Pending (param)
- **Files**: src/home/HeroCard.tsx (new), app/(shell)/(tabs)/home.tsx, src/home/CheckingStrip.tsx, app/(shell)/(tabs)/checking.tsx, scripts/p87/home87.mjs
- **Open**: critique 7 (Must 7.5), ready +25 ms (noise)
