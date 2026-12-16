# Phase 26 PART 1 — pockets 1–8
- Door order (app/index.tsx doorOf): readSignIn → quick Keypad(signIn) ; else readKey → Keypad (old) ; else Welcome.
- Auth calls do NOT go through door RULES (401 would close / 429 would be quiet); own `ask` in src/auth/client.ts returns website lines; 451 → sheet closes (Darshan). Pipeline calls use the website token through the door (all rules).
- login pin_step "create" → line "Set your 4-digit PIN on the website first…" (no PIN creation in app); CEO / Emergency open code can't be typed (PIN box 4 digits) — D-21.
- New company: token held in component state until "Open Home"; then keepSignIn + openSession.
- Join: nothing remembered.
- Tests: /tmp/creds_parse.py reads test_credentials at run time (never printed). All flows verified with intercepted responses; live blocked (website 404).
- Known: Welcome tabs stay visible on the success card (switching tab drops the card; the person can still sign in).
- PART 2 next: pockets 9–18 (session rules, Settings Sign out, live tests incl. 1 company + 1 join).
