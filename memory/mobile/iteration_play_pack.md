# Play Console pack (user brief "Phase 41") — offline, no app change
- Fixture: `node scripts/store/demo-fixture.mjs` → .snapshot/demo/owner (company key "demo"); the shots runner must
  override /api/auth (the runner's auth sets who.company from the typed code) and /phone/open (person name).
- Builds: expo export web per brand to /tmp/p41/web-{dharm,cp}; BRAND=contractpe export rewrites src/brand.active.ts →
  restore with `node -e 'require("./app.config.js")({config:{}})'`.
- Shots: `node scripts/store/shots.mjs [brand]` (360×640 @3x), leak-check.json per brand; graphics.mjs after it.
- Old test-company store shots + Phase 39 STORE.md are in store/old/.
