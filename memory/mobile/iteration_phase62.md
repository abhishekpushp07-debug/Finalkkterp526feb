## Phase 62 — guide 5.6.0 (LIVE, 2026-12-18)
1. `GUIDE = "5.6.0"`. Settings shows "Guide 5.6.0 · owner-app/v1" and no newer-guide dot (live and offline).
2. Multi-site: `query()` keeps the comma plain, so the panel's Site picker sends `site=a,b`.
   - Live, Site Performance with S1 Site + Lock Test Site: total sites 2; chip "Sites: S1 Site, Lock Test Site"; values = the website's (54/0).
   - D-31 carries `site=a,b` to Project Overview (20/0).
   - A one-site link asks `site=a` as before (33/0). The drill-down from Current Status with one site is unchanged (167 + 167 / 0).
3. Reverse line (WA2606 REV00040) opens its own entry, `/entries/expenses/6c7d…`. The "Asli entry" pill (`entry-original`) opens EXP00039 through the same entry route, and has no pill itself. Back returns to the reverse. Live 4/4.
4. Pins (`src/pins.ts`, `src/home/Pinned.tsx`, `src/report/PinToggle.tsx`):
   - "Pinned" is the first section on Home, with up to `most` reports; no pins → no section.
   - The title-bar toggle (`report-pin`, labelled "Pin to Home" / "Unpin from Home", aria-pressed) changes only after the website answers `PUT /pins` with the whole list. Proved with the answer held back 2.5 s.
   - Website refusals show the website's own line.
   - Live: ST7301 Owner (pin, Home first, 8-limit line, unpin), ST7301 Checker and TE3200 Owner (pin + unpin). All restored to `[]`.
5. Snapshot refreshed under 5.6.0 (`scripts/verify/rec62.py`): version / catalog / pins ×3 roles, the multi-site and one-site answers, and the recorded WA2606 reverse/original (`scripts/p62/recorded-wa2606.json`). Offline `scripts/p62/p62.mjs`: 28/28.
6. Units `tests/unit/p62.test.ts` (pins state, the `site=a,b` ask, the pill rule): 145/145 total.
7. Saved live checks: 10/10. `p4-party-dues-reset-concurrent-choices` failed once (the suppliers picker was slow) and passed on rerun. `p38-live-version530-visual-supervisor` now expects no dot.
- Live values: 548 compared, 0 differ. Phones `[]` ×3 and pins `[]` ×3 at 08:43.
