# Phase 28 journeys — Flux

Setup as Phase 26 (signed in as the ST7301 Owner on the preview test website). Look-only phase; compare with `/app/memory/product/look-ref/video2/`.

- id: JRN-300
  steps: Open Settings and switch the theme Light → Dark → Light.
  expected: A clear capsule with a thin iridescent rim (cyan → violet → pink → amber) and a milky pearl knob. The knob glides with a droplet stretch, overshoots once and settles. The rim glow follows the knob. The whole app restyles, and Dark uses the near-black ground.
- id: JRN-301
  steps: Open the filter panel of a register with a yes/no filter, flip it, and tap Apply.
  expected: The flag is the same Liquid Switch. Apply is a glossy glass pill with an iridescent rim that squishes on press. The report asks again with the same filter as before Phase 28.
- id: JRN-302
  steps: Tap Home → Bill → Payment → Checking → Home in the bottom bar.
  expected: The selected tab is a round lens taller than the bar, and its icon is magnified and bright. The lens travels with stretch and settles. The per-tab silk tint stays. The Checking badge stays readable.
- id: JRN-303
  steps: Use Checking All Pending / 2nd Opinion, a Books tab, and the Welcome tabs (after signing out).
  expected: Each uses the same oversize lens on its track, travelling with stretch.
- id: JRN-304
  steps: Press and release "+".
  expected: A big clear pearl lens with the full iridescent rim does a liquid squish. The same plus sheet opens as before.
- id: JRN-305
  steps: On Home, pull down a little and let go. Then pull past the refresh distance and let go.
  expected: An iridescent string with a glass droplet bends under the header while pulling. It snaps back with one overshoot each time. The short pull sends no request. The long pull refreshes Home exactly once.
- id: JRN-306
  steps: Do the same long pull on a report and on Checking.
  expected: Same string and droplet. That screen refreshes once.
- id: JRN-307
  steps: On Darshan, tap once, swipe, and hold for 200 ms.
  expected: Nothing visible appears: no rim, no fill, no lock, no text.
- id: JRN-308
  steps: Hold Darshan for 1 second, then let go.
  expected: After about 300 ms, a liquid fill rises along a glass rim at the bottom with a wavy glowing surface, and a small droplet runs along the rim. On release it drains away, and no keypad or sheet opens.
- id: JRN-309
  steps: Hold Darshan for 2 seconds (remembered sign-in), then do it again after Sign out.
  expected: The fill completes, a soft ripple plays, and the quick PIN keypad opens. After Sign out, the Welcome sheet opens. Neither opens earlier or later than before Phase 28.
- id: JRN-310
  steps: Pick chips in the Checking type row and a filter list.
  expected: The selected chip is a small lens with an iridescent rim. The others are clear chips. The list asks with the same params as before.
- id: JRN-311
  steps: Scroll a long register and the Checking list in Light and Dark.
  expected: Rows and cards have no rim and no lens. Text is readable at ≥ 4.5:1, and scrolling stays smooth.
- id: JRN-312
  steps: Turn on reduce-motion and repeat JRN-300, JRN-302, JRN-305 and JRN-309.
  expected: Everything works, and positions jump with no stretch, wobble, slosh or orbit. On Darshan, the fill appears at 2 s and the door opens.
- id: JRN-313
  steps: Sign out and look at the Sign in tab.
  expected: The Company code placeholder reads "AB1234".
- id: JRN-314
  steps: On the Sign in tab, intercept login with 429 {"detail":"Wrong PIN 5 times. Try after 15 minutes."}, then with a 429 that has no detail.
  expected: The first shows "Wrong PIN 5 times. Try after 15 minutes.". The second shows "Too many attempts. Please wait before trying again.". Nothing is remembered.
- id: JRN-315
  steps: Re-run all saved checks (Phases 1–27). Run release_check.sh.
  expected: 0 app failures. Release growth ≤ 1.0 MB. Only https://sitepe.app is in the release.
- id: JRN-316
  steps: Compare /app/mobile/look/v3 side-by-side sheets with the reference frames.
  expected: Switch, tabs, "+", pull string and Darshan hold read at the same level as the video. (human)
