# Phase 79 / F-79b — vision review vs the owner's references (20 Dec 2026)

Each pair = reference (left) beside the app screenshot (right), 390 × 844 web build on snapshot answers:
`reports-check/audit79/pairs/<theme>-ref<n>.jpg` (screens in `after/<theme>/`). The references are only read here, never copied into the app.
Scorer: vision model, 0–10 on shape · material · light · depth, overall = their mean, told to be strict but fair for a real data screen.

| Pair | Screen | Shape | Material | Light | Depth | Overall | Biggest gap (scorer) |
|---|---|---|---|---|---|---|---|
| ref1 dark | Site Performance — दिखाओ lens, Cards / Table | 6 | 6 | 7 | 5 | **6.0** | lens reads as a pill with a rim, not a raised refracting dome |
| ref1 light | same, light | 5 | 4 | 4 | 3 | **4.0** | light lens and track nearly flat on pale silk |
| ref2 dark | Company Insights — percent-tile orbs | 5 | 7 | 6 | 7 | **6.3** | small orbs; the website's percents here are negative, so the orbs are empty by rule |
| ref2 light | same, light | 5 | 7 | 6 | 7 | **6.0** | same |
| ref3 dark | Home Naye — "★ Important" pill + orb cards | 8 | 8 | 9 | 9 | **8.7** | — |
| ref3 light | same, light | 7 | 7 | 8 | 6 | **7.0** | light frosted cards read opaque |
| ref4 dark | Home — Pinned glass bubbles, grid orbs, tab bar | 7 | 8 | 8 | 7 | **7.5** | grid / tab bar composition differs from the ref |
| ref4 light | same, light | 7 | 7 | 8 | 7 | **7.2** | grid orbs less crisp than the ref bubbles |

**Median 6.65 — Plan 8.5 not met; Must ≥ 7 met by 4 of 8** (ref3 dark, ref3 light, ref4 dark, ref4 light). Weakest: ref1 light (segmented lens on light silk) and the ref2 pair (negative website percents → empty orbs; the number is never changed). Not iterated in F-79b (time box); next: a thicker light-theme lens (stronger edge + drop shadow + refraction copy), a darker light-theme track, and a ref2 shot on a report whose website percent is 0–100.


## F-79c re-score (20 Dec 2026, same prompts, all 8 pairs re-shot)

Changes: light segment track = cool teal-grey frost; lens = bright clear droplet (white body, crisp white top highlight with a soft shadow line under it in Light, inner refraction ring, white rim, stronger drop shadow; taller, 58–60 pt over a 42–44 pt track); selected word 1.1× and Bold (fixed-width segments) / every chip SemiBold (sliding rows, so choosing never re-sizes a chip); Dark: thicker specular arc + white rim light + deeper shadow with a blue glow. Orb: drawn level 10–88 % of the sphere (empty stays empty) so a full or capped value still shows its wave top, a lighter wave band, 5 bubbles; ref 2 pair now uses a positive website percent ("Bills as % of Net Receipt", capped full).

| Pair | Overall (F-79b → F-79c) | Shape | Material | Light | Depth | Biggest gap (scorer) |
|---|---|---|---|---|---|---|
| ref1 dark | 6.0 → **6.5** | 6 | 7 | 5 | 7 | no true refraction through the lens |
| ref1 light | 4.0 → **4.0** (one run 4.3) | 5 | 4 | 3 | 4 | light UI reads flat next to a dark hero render |
| ref2 dark | 6.3 → **7.5** | 8 | 7 | 7 | 8 | liquid / bubble detail at 42 pt |
| ref2 light | 6.0 → **6.0** | 7 | 6 | 5 | 6 | no inner glow in Light |
| ref3 dark | 8.7 → **8.5** | 8 | 9 | 8 | 9 | glossy pill vs frosted cards |
| ref3 light | 7.0 → **6.5** | 6 | 7 | 5 | 7 | light cards less luminous |
| ref4 dark | 7.5 → **7.8** | 7 | 8 | 8 | 8 | grid / tab-bar composition |
| ref4 light | 7.2 → **7.0** | 7 | 8 | 6 | 7 | no atmospheric glow in Light |

**Median 6.75 (was 6.65); ≥ 7: 4 of 8 (ref2 dark, ref3 dark, ref4 dark, ref4 light).** Must (each ≥ 7) and Plan (median 8.5) not met. The scorer varies by ±0.5–2.5 on an unchanged pair (ref1 dark scored 6.0, 3.5 and 6.5 across runs). The weakest is still ref1 in Light: the scorer marks any light data screen as flat next to a dark close-up render.
