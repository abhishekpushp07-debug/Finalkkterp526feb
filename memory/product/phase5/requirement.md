# Phase 5 — Story viewer + All reports browser

Version: phase-5 · Product: `/app/memory/product/overview.md` · Earlier phases stay valid (Phase 1 story mapping table and REQ-37 module page are upgraded here).

## Goal
Tapping a story opens an Instagram-style full-screen module story: the module's reports as big liquid-glass cards, swipe left / right to the next / previous module, swipe down to close, progress segments on top, viewed rings fade. "All reports" becomes a beautiful searchable browser of every report the person may open, in the owner's order.

## Must read first
`phase1/requirement.md` (Decided content: stories table, MAPPING.md), `/app/mobile/MAPPING.md`, `01-PIPELINE.md` §1 (`/catalog` home / more / groups), `10-LOOK.md`, `guide-5/GUIDE-5.0.md` (page list = owner's order), code (read only) `/app/backend/owner_app/home.py`, `registry.py`.

## Pockets
1. Story viewer route (full screen, over the tabs; status bar light)
2. Progress segments on top = one per visible module, current one filled
3. Module header: big icon bubble, module name, count of available reports
4. Report cards: large glass cards (name, `tagline` when the catalog gives it, a small "needs <label>" hint for required filters), tap → report
5. Swipe left / right → next / previous module with a liquid page transition (spring, 200–250 ms)
6. Swipe down / Back → close to Home at the same scroll spot
7. Tap left / right edge zones → previous / next module (Instagram feel)
8. No auto-advance (a report app; the owner reads at his pace)
9. Viewed ring: a story ring turns soft grey after it is viewed — memory only, reset on Darshan
10. Story order + visibility from Phase 1 table (hidden when 0 available reports)
11. Reduce-motion: cross-fade, no slide
12. All reports browser: sticky search, groups in owner's order (`home` 4 groups then `more` groups), group headers as liquid chips that jump to the group
13. Search across report names (and group names), instant, local over the loaded `/catalog` (no new server call)
14. Each row: name + group chip + required-filter hint; unavailable reports never listed
15. Empty search: "Koi report nahi mili" (interpreted; app-made navigation words only)
16. Deep link from a story card or browser row → the Phase 2 report screen, Back returns here
17. Visual polish of the story ring row (gradient teal → sky with faint rose; viewed = grey)
18. Phase self-check: every story opens, swipe through all modules, every listed report opens; screenshots

## Functional requirements
- REQ-144 [event] When a story is tapped, the system shall open the full-screen story viewer at that module (supersedes REQ-37).
- REQ-145 [always] The system shall show one progress segment per visible module with the current one filled.
- REQ-146 [event] When the person swipes left or taps the right edge, the system shall show the next module.
- REQ-147 [event] When the person swipes right or taps the left edge, the system shall show the previous module.
- REQ-148 [event] When the person swipes down or presses Back, the system shall close the viewer and return to Home at the same scroll spot.
- REQ-149 [always] The system shall never advance modules automatically.
- REQ-150 [always] The system shall list only the module's reports that are `available` in `/catalog`.
- REQ-151 [event] When a story report card is tapped, the system shall open that report.
- REQ-152 [event] When a story has been viewed, the system shall show its ring in the viewed style until Darshan.
- REQ-153 [state] While reduce-motion is on, the system shall change modules with a cross-fade.
- REQ-154 [event] When "All reports" opens, the system shall list the `home` groups in order followed by the `more` groups, each with its available reports.
- REQ-155 [event] When text is typed in the browser search, the system shall filter the list by report and group name without a server call.
- REQ-156 [state] While a search finds nothing, the system shall show "Koi report nahi mili".
- REQ-157 [event] When a group chip is tapped, the system shall scroll to that group.

## Quality requirements
```
Q-22  Tag: Look.Stories
      Scale: owner's verdict that the viewer feels like Instagram stories in the app's liquid-glass palette
      Meter: human screenshots + screen recording
      Must: "beautiful"
      Plan: "perfect"
Q-23  Tag: Speed.StorySwipe
      Scale: fps during module swipe on a mid phone
      Meter: human on device / perf monitor
      Must: 50
      Plan: 60
Q-24  Tag: Speed.Search
      Scale: ms from keystroke to filtered list (240 reports)
      Meter: Expo web timing
      Must: 100
      Plan: 30
```
