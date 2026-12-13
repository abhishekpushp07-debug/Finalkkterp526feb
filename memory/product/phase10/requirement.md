# Phase 10 — Ready for real phones (hardening)

Version: phase-10 · Product: `/app/memory/product/overview.md` · Earlier phases stay valid. No new feature, no rule change; the app behaves calmly on slow / bad networks, long sessions and the Android back button.

## Must read first
`05-APP-RULES.md` (session, 401 / 451 / 429 / 423 / 503, offline), `01-PIPELINE.md` §7, `/app/mobile/src/door.ts`, `/app/mobile/PROGRESS.md`, `/app/memory/product/pending.md` (D-14).

## Pockets
1. Request timeouts: report / list calls 20 s, Universal job polls 10 s each, saves 25 s; timeout = the offline / retry line (saves: same-key resend rule)
2. Stale-request cancel: switching tab / sub-tab / filter / level aborts the older in-flight report call; only the newest answer is drawn
3. In-flight de-dup: the same GET started twice at once shares one request
4. Slow-4G profile check (web throttling 400 kbps / 400 ms): Home skeleton at once, content order stable, no double taps sending twice
5. Token expiry mid-session (8 h): the next 401 → Darshan; no half-drawn screen; open sheets / forms closed
6. Long session memory: report answers held only for the visible stack + 1 back level; older levels re-read on Back if dropped (keep scroll spot); cap Checking / masters lists at what is on screen + pages loaded
7. Android hardware back, everywhere: closes keyboard → sheet / picker / panel → deeper report level → story viewer → sub-screen → tab returns to Home → on Home sends the app to background (Darshan cover). Never exits to a blank screen
8. Android back on the Darshan keypad: closes the keypad and forgets digits (Phase 1 rule kept)
9. Double-tap guard on every save / decision / prepare button (disabled while sending)
10. Server time: dates shown only from server values (server_day etc.); phone clock never used for business dates
11. App update safety: unknown fields ignored; unknown `kind` shown as text; unknown block skipped (re-check)
12. Rotation locked portrait; split-screen / small windows (360 × 640) still usable
13. Keyboard: forms and search never hidden behind the keyboard (KeyboardAvoiding on Android)
14. 503 maintenance: one calm full-screen line + Try again; no retry storm (back-off 2 s, 4 s, 8 s)
15. 429 global: wait Retry-After silently, then continue (re-check with Universal exception from Phase 6)
16. Checking counts clarity (D-14): Checking dashboard header shows "All Pending <n> · 2nd Opinion <m>" from their own answers; Home strip unchanged
17. Darshan keypad respect: keys smaller (60 dp) in the lower 40 % on a soft frosted panel so the deity's face and body stay clear; same no-echo rules
18. Big list stress: 2,000-row register scroll, Checking 4,000+ paging, masters 1,000 rows — no jank, no memory climb
19. Error copy audit: every app-made line is one of the guide's / pipeline's words or the few app navigation words already used; list them in `/app/mobile/WORDS.md`
20. Regression: re-run saved Phase 1–9 checks (0 failures)
21. Phase self-check with throttled network + screenshots

## Functional requirements
- REQ-213 [unwanted] If a report call takes longer than 20 seconds, then the system shall stop waiting and show the offline / Try again line.
- REQ-214 [event] When a newer report request starts for the same screen, the system shall abort the older one and draw only the newest answer.
- REQ-215 [always] The system shall send one request for identical GETs started at the same time.
- REQ-216 [event] When Android Back is pressed, the system shall close the top-most layer first (keyboard, sheet, panel, level, viewer, screen) and on Home send the app to the background.
- REQ-217 [state] While a save, decision or prepare is sending, the system shall disable its button.
- REQ-218 [always] The system shall take business dates only from server values.
- REQ-219 [unwanted] If the server answers 503 repeatedly, then the system shall wait 2, 4 and 8 seconds between retries and then show Try again.
- REQ-220 [event] When the Checking dashboard opens, the system shall show "All Pending <n> · 2nd Opinion <m>" from their own answers.
- REQ-221 [always] The system shall place the Darshan keypad in the lower 40 % of the screen on a soft frosted panel.

## Quality requirements
```
Q-40  Tag: Robustness.SlowNet
      Scale: screens that show a wrong / mixed answer or a blank on 400 kbps / 400 ms
      Meter: throttled Expo web walk of 15 screens
      Must: 0
      Plan: 0
Q-41  Tag: Robustness.Back
      Scale: screens where Android Back does something other than REQ-216
      Meter: walk of every screen type on Android (human) + web history check
      Must: 0
      Plan: 0
Q-42  Tag: Memory.LongSession
      Scale: JS heap growth after 30 min of browsing 50 reports
      Meter: web perf memory snapshot
      Must: 60 MB
      Plan: 30 MB
```
