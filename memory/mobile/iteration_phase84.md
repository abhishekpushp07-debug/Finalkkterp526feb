# Phase 84 — light theme whole-app polish (21 Dec 2026)
- Light glass tokens in src/theme.ts (glassEdge, glassLift, glassHero, glassLine, glassFoot, bloom) + `glassFace(colors, lift)`; Dark tokens = the old values (dark screenshots identical but the keypad, which is shared).
- surfaceSecondary light rgba(238,250,250,0.70); silkVeil rgba(226,246,250,0.50); rose bloom gradient in Silk (light only).
- Applied: GlassCard, EntryCard, GroupHead, ReportItem, Tiles (hero = glassHero), TileChips, segment (panel top / sides / foot), RowCard box, FactsSheet item, PlusSheet cell, FilterPanel row, StoryCard, Keypad (panel edge + key gradient + Medium digits).
- AA fixes (light): muted #3F5767, inactive #2C4855, info #1A64A8.
- Units: fileOut imports Toast lazily (security suite had failed to load since Phase 82) → 32/32 suites, 247/247.
- Test-side: scripts/p84/shots84.mjs, score84.py, pair84.py; evidence + CRITIQUE.md in reports-check/light84/.
- Env restarted mid-phase (too many browsers at once: keep ≤ 5); /tmp lost; /tmp/p75/screens.json = scripts/p76/screens76.json.
