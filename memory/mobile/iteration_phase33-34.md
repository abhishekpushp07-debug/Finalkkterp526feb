# Phases 33 + 34 (offline, snapshot) — done
- Phase 33 fixes: F-33-1 src/icons.ts (per-file lucide; 43 importers; jest maps lucide icons → cjs), F-33-2 Latin NotoSans subset (pyftsubset; fonttools installed via pip, test-side), F-33-3 book maker first estimate at once (still 1 request).
- Release 10,931,460 → 7,218,538 B. Cold start (prod web, CPU 4×) 1,668 → 1,247 ms; heap 20.8 → 15.7 MB; universal estimate 548 → 69 ms.
- Measuring: scripts/speed/{measure,flows,why,network,bundle-map,lookshots}.mjs, lookdiff.py, after.sh; runs/ before|f1|f2|f3. Prod mode = `npx expo export --platform web --output-dir /tmp/dharm-web` served on localhost. Rig delay 250 ms per answer (SNAP_DELAY_MS) → report "wait" separately.
- Web-only: first visit to a route chunk waits React's 300 ms Suspense reveal (not on phone).
- Dropped candidates: usePathname in Lens (−9 ms), Devanagari subset (−134 KB), Darshan re-encode (lossy).
- Phase 34: F-34-1 NetInfo.configure reachabilityShouldRun false (iOS google ping), F-34-2 safeName for export files. FLAG_SECURE = owner decision (S-3). scripts/security/audit.mjs.
- Note: running jest in parallel with the offline suite once caused a p26-roles-via-sheet timing flake; run them serially.
