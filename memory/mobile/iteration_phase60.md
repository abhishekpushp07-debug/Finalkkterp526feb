# Phase 60 — finishing pockets (offline)
Full results: /app/mobile/PROGRESS.md "Phase 60"; deep-link note: MAPPING.md "Deep links on a cold start".
- Pocket 1: `Flying` context (Morph.tsx) provided by Frame while the title flies; ReportScreen `Loaded` keeps
  `useReport` (request on mount) and returns the skeleton while flying. Flight 60 fps normal / 48–51 at 4×; request
  timing proven unchanged by scripts/look/req60.mjs (A/B with the gate off).
- Pocket 2: contrast.mjs `--door` (Welcome, link code, lock). Keypad ripple rested at 45 % white (wave started at 0).
- Pocket 3: theme crossfade removed (ThemeFade deleted): any pane > 2–20 % pulled muted text < 4.5:1.
- Pocket 4: cold /report/<id> → Darshan → PIN → Home (not changed, security rule).
- Pocket 5: held.ts helpers; left index.tsx:79 and EntrySheet.tsx:46 (setState-in-effect, timing-sensitive).
