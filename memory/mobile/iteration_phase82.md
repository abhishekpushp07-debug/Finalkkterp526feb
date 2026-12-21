# Mobile iteration — Phase 82 Android readiness (20–21 Dec 2026)
- See /app/mobile/ANDROID-READY.md (13 items, status per item) and PROGRESS.md "Phase 82".
- Prebuild only in /tmp/pb82 (copy, node_modules symlinked); never commit android/.
- Open: scroll place after PIN not restored; recents cover vs FLAG_SECURE needs phone step 36; `edgeToEdgeEnabled` prebuild warning (app.json protected).
- Test-side: scripts/p82/verify82.mjs back|offline|slow|resume (ONLY_NEW=1 offline = only the opened-offline screen).
