# Phase 84: light theme vision critique

- **Critique set:** 20 light screens at 390 × 844, on snapshot answers, captured by `scripts/p84/shots84.mjs`.
  - Before shots are in `before/`, after shots are in `after/`.
  - Grids: `before_grid_A/B.jpg` and `after_grid_A/B.jpg`.
  - Side-by-side pairs: `pair_1..4.jpg` (X row = before, Y row = after).
- **Critic:** the vision tool, model gemini-2.5-flash-lite. It was asked for 1–10 scores on hierarchy, material, depth, colour meaning, typography and consistency, against the target look (light teal / sky silk, rose bloom, three-layer glass cards) and the refs in `look-ref/`.
- **Scoring:** 3 runs per grid. The median of the 3 runs is taken per screen, then the median over the 20 screens.
  - Raw runs are in `runs/*.json`; `python3 scripts/p84/score84.py` turns them into `runs/scores.json`.
  - A run where the critic declined a screen (overall 0 / null) is left out of that screen's median: before keypad, run 2.
  - Earlier iterations of the after set are kept in `runs/iter1/` and `runs/iter2/`.

## Result

| | Before | After |
|---|---|---|
| Rubric median of 20 screens (3 runs each) | **7.5** | **7.45** |
| Screens at 7 or more | 19 / 20 | 18 / 20 |
| Weakest screen | keypad 4.5 | keypad 4.8; site performance 6.9 |

- **Q-1340 Must (≥ 7) is met. Plan (≥ 8) is not met.**
- **The rubric scores do not show an improvement.** The before median (7.5) is slightly higher than the after median (7.45).
- **The critic is too noisy to separate the two sets.** The same grid scored 6 to 8 across runs, and four after-B runs disagreed with each other ("excellent material" in one run, "flat white cards" in the next).
- **The keypad score is about the photo, not the keys.** Every run marked the keypad down for the devotional photo behind it ("Devotional imagery clashes…"). That photo is the product's Darshan door and was not changed.

### Paired before / after (one run per pair, material + depth, X = before, Y = after)

| Pair | Screens | Before / after | Verdict |
|---|---|---|---|
| 1 | Home, Bill, Payment, Checking, All Reports | 7.4 / **8.4** | **after better on 5 of 5** |
| 2 | Settings, "+" sheet, filter panel, facts sheet, keypad | 6.2 / 6.2 | after better on "+" sheet; before better on Settings; 3 the same |
| 3 | Bank Book, Party Summary, Site Performance, Total Party Dues, Current Status | **8.6** / 7.4 | **before better on 5 of 5** |
| 4 | Payments Register, Cash Flow, Staff Salary, Credit Analysis, Company Insights | 6 / **8** | **after better on 5 of 5** |

- Pairs 3 and 4 show screens built from the same parts (tiles, chips, table panels), yet they gave opposite verdicts.
- The paired runs therefore count as weak evidence only. Taken together, the after set is preferred on 11 screens and the before set on 6, with 3 the same.

## What changed (presentation only, Light; Dark tokens equal the old look)

All glass values are set once, as theme tokens in `src/theme.ts`, and drawn through the shared `glassFace()` helper. No component was copied into a separate light version.

1. **Frosted body.**
   - `surfaceSecondary` is now `rgba(238,250,250,0.70)`, a slight teal tint, where it used to be white at 62 %.
   - The sides now get a teal hairline edge (`glassEdge`).
2. **White top edge.**
   - The top border is the white rim.
   - `glassLift` / `glassLine` add an inset 1 px white line and an inner top glow.
   - An inner teal tint on the lower edge gives the glass some thickness.
3. **Tinted shadow.**
   - Cards (`glassLift`) get a soft teal shadow plus a rose shadow at low opacity.
   - The report hero (`glassHero`) gets a stronger teal and rose lift; the old solid navy 28 px shadow is gone.
   - The last line of a table panel (`glassFoot`) gets a teal and rose foot shadow.
4. **Silk ground.**
   - The veil is now sky-teal (`rgba(226,246,250,0.50)`).
   - A gentle rose bloom runs from the top right (`bloom`, a still gradient).
   - Each tab keeps its own silk image (Home teal, Bill sky, Payment mint, Checking lavender).
5. **No live blur in lists.** Everything is box-shadow and gradient, drawn once.
6. **Where it is applied:**
   - GlassCard: Home grid, Settings, masters, forms.
   - Checking entry cards.
   - All Reports group heads and lines.
   - Report tiles and the hero, count chips, table panel top, sides and foot, row cards.
   - Facts sheet items, "+" sheet cells, filter rows.
   - Darshan keypad: brighter panel edge with a teal / rose lift, keys with a glass gradient, digits in Medium.

## Weakest, iterated

1. **Iteration 1.** The critic said "flat white cards, no frosted glass" on the reports. Fix: added the inner top glow and the lower teal tint, and made the body more translucent and tinted.
2. **Iteration 2.** The critic said "palette too muted". Fix: made the veil more sky-teal and the rose bloom slightly stronger.
3. **Keypad.** The critic said "numbers flat". Fix: glass gradient on the keys, Medium digits, white panel edge with a tinted lift.
4. **Table-heavy reports** (site performance, payments register, credit analysis: material 6). Fix: foot shadow on the table panel.
   - This came after the rubric runs: only the paired run (pair 4) saw it, and it preferred the after version on all 5 of those screens.

## Notes

- **The before / after difference is small** in pixel terms: same layout, same type.
- **A stronger critic model, or the owner's own eye, should decide Plan 8.** This critic does not tell the two sets apart reliably.
