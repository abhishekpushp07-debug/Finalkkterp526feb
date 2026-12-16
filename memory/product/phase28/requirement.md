# Phase 28 — Flux: iridescent liquid glass, reference level

Version: phase-28. Owner request (2026-12-14): the uploaded video "Flux · Liquid glass · 4 controls". The owner wants "this type of lucidity and droplet… completely, 100% same in level, look, feel, UI, UX".
Builds on Phase 27, whose material lives in `src/ui/glass/`. LOOK + MOTION ONLY: no request, number, label, right or flow changes, except the two small fixes listed at the end.

## Must read first
- `/app/memory/product/look-ref/video2/f_01.jpg … f_12.jpg`: one frame per second of the 12 s reference (`ref.mp4` is beside them).
- `/app/memory/product/phase27/requirement.md`: material M-1 … M-5.
- `/app/mobile/look/v2/after/`: the current look.
- `src/ui/glass/*`, `src/ui/Toggle.tsx`, `src/ui/BottomBar.tsx`, `src/ui/Bubble.tsx`, `src/ui/PlusBubble.tsx`, `src/ui/Frame.tsx` (pull), and the Darshan screen in `app/index.tsx`.

## What the reference shows (the bar to match)
| Control | Look | Motion |
|---|---|---|
| 01 Liquid Switch | Thick clear capsule with a near-invisible dark fill. Hair-thin **iridescent rim**: cyan #96E0FF → violet #A570F0 → pink #F075FF → warm amber at the ends, brightest near the knob. **Pearl knob**: milky white radial (#F4F2FA centre → lilac edge), inner soft glow, iridescent edge ring, slight shadow. | Knob glides about 380 ms, stretches like a droplet on the way, overshoots once and springs back. The rim glow follows the knob. |
| 02 Lens Tabs | Capsule track. The selected item is a **big round lens, taller than the track**, so it bulges out above and below. The icon inside is magnified (about 1.15×) and bright white. Iridescent rim on lens and track, specular arc on the lens's lower-left. | The lens travels to the tapped item with stretch and settle. The icon magnifies as the lens arrives. |
| 03 Elastic Slider | A thin glowing iridescent string between two small pearl anchors. A clear glass droplet sits on it and the string bends under it like a rubber band. | Drag = the string sags and stretches live. Release = it snaps back with one overshoot and the droplet wobbles. |
| 04 Hold to Unlock | Rounded-square glass tile with thick iridescent edges. While held, **liquid fills up from the bottom** with a wavy, glowing iridescent surface, and a small pearl droplet runs around the rim. When full, the lock icon morphs to open. | Fill rises over the hold time, the wave sloshes, the droplet orbits once. Letting go early drains the liquid back down. |
- Ground is pure deep black (#05060A) with no texture. Light comes from the top-left. Edges glow; surfaces stay dark and clear.

## Decisions (CTO)
- D-24 Map the four controls into the app:
  - Liquid Switch → every toggle: Settings theme, filter flags, master flags.
  - Lens Tabs → bottom bar, plus every segmented control: Checking, Bill sub-tabs, Books, Welcome tabs.
  - Elastic Slider → pull-to-refresh on Home, reports and Checking. The string-and-droplet appears under the header while pulling.
  - Hold to Unlock → the Darshan 2-second hold.
- D-25 Darshan stays secret. Nothing is visible before a hold. Only after 300 ms of holding does a liquid fill rise along a glass rim at the bottom of the Darshan frame, with the droplet orbiting. No lock icon is ever shown, and no text. Letting go drains it. At 2 s, a soft ripple plays and the keypad or Welcome sheet opens exactly as today.
- D-26 The iridescent rim (cyan → violet → pink → amber) is the one signature, used everywhere: tracks, lenses, "+", sheet top edges, the selected chip. Panes get only a very faint version, and list and Checking cards stay calm with no rim. Per-tab silk colours from Phase 27 stay.
- D-27 Dark mode becomes "Flux Dark": the reference's near-black ground (#05060A), with the per-tab silk reduced to a faint tint, glowing rims and pearl knobs, so it matches the video one-to-one. Light mode keeps the light teal/sky silk, with the same pearl knobs, lenses and iridescent rims tuned for a light ground. Text stays ≥ 4.5:1.
- D-28 Technique: react-native-svg gradients and paths plus Reanimated on the UI thread. That means animated SVG paths for the string and the liquid surface, layered linear gradients for the iridescent rim, and the Phase 27 image-copy trick for magnification. No new native graphics library. If one pocket truly cannot reach the reference level this way, the builder stops that pocket and reports with screenshots before adding anything heavy. Size budget for this phase: ≤ 1.0 MB.
- D-29 Two small fixes ride along, each its own pocket:
  - The Sign in "Company code" placeholder becomes the neutral "AB1234". No real company code is ever shown as a hint.
  - On 429 the sheet shows the website's own `detail` when the answer has one, and the app's line only when it is empty (D-18).

## Pockets (each touches only its own files)
1. Iridescent rim primitive: a gradient stroke with a light direction, a "hot spot" that follows a position value, and Light / Dark tuning.
2. Pearl knob primitive: radial pearl, inner glow, iridescent edge ring, shadow.
3. Lens v2 = the Phase 27 Lens + an oversize option (taller than its track) + icon magnify + an iridescent rim.
4. Liquid Switch: the toggle rebuilt with track + pearl knob + droplet stretch + overshoot. Used by Settings, filters and masters, with the same props and behaviour.
5. Lens Tabs on the bottom bar: oversize lens, icon magnify, travel, per-tab tint kept, the Checking badge kept readable.
6. Lens Tabs on segmented controls: Checking, Bill, Books, Welcome.
7. "+" bubble: big pearl-clear lens with the full iridescent rim and the liquid squish.
8. Elastic string pull-to-refresh: an animated path plus droplet under the header. It snaps back with overshoot, and the refresh request stays exactly as today.
9. Hold-to-unlock liquid on Darshan (D-25): rim, rising wavy fill, orbiting droplet, drain on early release, ripple at 2 s. The hold timing and door order stay unchanged.
10. Chips: the selected chip becomes a small lens with an iridescent rim; unselected chips are clear pane chips.
11. Pills: Apply, Save, Check, Sign in, Prepare become glossy glass with an iridescent rim and a pressed squish.
12. Sheets and panes: hairline iridescent top edge on sheets; a very faint rim on panes; list cards untouched.
13. Flux Dark ground and tokens (D-27). Contrast is checked on every text token.
14. Light tuning: rims and knobs balanced on the light silk.
15. Reduce-motion: no stretch, wobble, slosh or orbit. Positions jump, and the fill appears at once at 2 s.
16. Low-end (Android 9–11): the same shapes and rims, with no magnify copy and no slosh wave (a flat fill).
17. Fix D-29a: neutral placeholder.
18. Fix D-29b: website 429 line first.
19. Performance: 60 fps on tab travel, switch, pull and hold on web perf. Release growth ≤ 1.0 MB.
20. Before / after: the same 12 screens + toggle + pull + Darshan hold sequence (3 frames), Light + Dark, into `/app/mobile/look/v3/`. Plus a side-by-side sheet with the reference frames.
21. Regression: all saved checks (Phases 1–27), with 0 app failures.

## Functional requirements
- REQ-300 [always] The system shall change only looks and motion in this phase, apart from the D-29 fixes.
- REQ-301 [always] The system shall draw every toggle as the Liquid Switch with a pearl knob.
- REQ-302 [event] When a toggle is switched, the system shall move the knob with a droplet stretch and one overshoot.
- REQ-303 [always] The system shall draw the selected bottom-bar tab and segment as an oversize lens with a magnified icon.
- REQ-304 [event] When the user pulls a refreshable screen down, the system shall bend an elastic iridescent string under a glass droplet.
- REQ-305 [event] When the pull is released, the system shall snap the string back with one overshoot.
- REQ-306 [unwanted] If the pull is released before the refresh distance, then the system shall send no refresh request.
- REQ-307 [state] While Darshan is held for more than 300 ms, the system shall raise a liquid fill along the bottom glass rim.
- REQ-308 [unwanted] If the hold ends before 2 seconds, then the system shall drain the fill and open nothing.
- REQ-309 [always] The system shall show no lock icon or text on Darshan.
- REQ-310 [always] The system shall draw the iridescent rim on tracks, lenses, the "+" bubble, sheets and the selected chip.
- REQ-311 [always] The system shall keep list cards and Checking cards without a rim.
- REQ-312 [state] While Dark mode is on, the system shall use the #05060A ground with faint per-tab tints.
- REQ-313 [always] The system shall keep every text at 4.5:1 contrast or more.
- REQ-314 [state] While reduce-motion is on, the system shall show no stretch, wobble, slosh or orbit.
- REQ-315 [always] The system shall show "AB1234" as the company code placeholder.
- REQ-316 [event] When sign-in answers 429 with a detail, the system shall show that detail on the sheet.
- REQ-317 [unwanted] If a 429 answer has no detail, then the system shall show "Too many attempts. Please wait before trying again.".

## Quality requirements
```
Q-70  Tag: Look.FluxLevel
      Scale: owner's verdict that switch, tabs, "+", pull and Darshan hold match the reference video's level
      Meter: human (owner) on /app/mobile/look/v3 side-by-side + a phone
      Must: "same level" on all four reference controls
      Plan: "better than the video"
Q-71  Tag: Motion.Smooth
      Scale: fps during switch, tab travel, pull, hold
      Meter: web perf (3 runs each) + human mid Android
      Must: 50
      Plan: 60
Q-72  Tag: Size.Budget
      Scale: MB added to the release
      Meter: release_check.sh before / after
      Must: 1.0
      Plan: 0.5
Q-73  Tag: Secret.Darshan
      Scale: visible hint of a door on Darshan before 300 ms of holding
      Meter: screenshots at 0 / 200 ms of a hold, tap, swipe
      Must: 0
      Plan: 0
Q-74  Tag: Read.Contrast
      Scale: lowest text contrast ratio, Light and Dark
      Meter: computed over panes and silk/ground
      Must: 4.5
      Plan: 5.0
```
