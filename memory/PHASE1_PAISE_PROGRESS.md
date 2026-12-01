# Plan 2026-12-01 (paise / BG-FD / masters / reject / ultra history) — Phase 1 build log
Plan: /app/plan/plan.md (approved "Looks good, let's build it"). ONLY Phase 1 now. Phase 2 (reject 2nd opinion) + Phase 3 (ultra history) NOT started.
Owner rule: small perfect pockets, never disturb another pocket, protect what is built, Preview only.

## Root cause (challan round-off)
`services/api.js formatCurrency` = 0 decimals (80 files import it). Challan detail + Checking popup print `formatCurrency(item.rate)` → ₹8.49 shows ₹8. Saved numbers are right. Fix = display only.

## Pockets
- [x] A Money display: formatCurrency 2 dp; `formatRate` (exact decimals) for rates; local 0-dp / L / Cr formatters; Checking Was/Now; backend PDF/Excel/text (reports_legacy, reports_simple notes, universal book units -> always exact).
- [x] B Challan list desktop: no sideways scroll (2-line cells).
- [x] C Popups with fields: no outside-click / Esc close (shared `ui/dialog.jsx` guard; WP config overlay).
- [x] D BG rules: FD required (new BG), free FD (no ACTIVE/closed BG link) of SAME SITE, any bank, record-only allowed with badge, purpose required (BG Purposes master, 6 seeds, Others => note).
- [x] E FD/BG Edit + Delete. Delete = archive copy in `fd_bg_deleted` (+ Checking type `fd_bg_deleted`) then remove from fd_master/bg_master (all readers drop it automatically). Blocks: FD linked to any BG / FD not ACTIVE / FD has cash movements; BG has charges / BG not ACTIVE.
- [x] F Data Masters all tabs Edit + Delete + History (line + tab). Delete = status "deleted" (hidden from lists + new entries, old entries keep names). Never: Payment kharch category, Others BG purpose. Blocked when used by another master.
- [x] G Android app page: big Yes/No for Unlink / Cancel / Unlink all (close only No / X); Download guide (.zip) with START-HERE; guide gets Unlink rule.

## Decisions
- Route policies: every new route added to `access_control/route_policies.json` (else "unreviewed" deny).
- Permissions: FD/BG delete = `finance.fd_bg.delete` (Role Access "Edit" column carries edit+delete). Masters delete = `masters.<feature>.delete`. BG purposes master = `masters.bg_purpose.*`; BG form reads purposes via `/api/fd-bg/purposes` (finance.fd_bg.view).
- Edit/Delete only for ACTIVE FD / BG.

## Status 2026-12-01 (all 7 pockets coded; testing agent pending)
- Backend: `fd_bg_changes.py` (purposes seed/list, free FDs = ACTIVE FD of same site, any bank, not used by a non-CLOSED BG; edit/delete FD+BG), `master_changes.py` (delete_master + blockers), masters routes (DELETE for item/expense categories, vehicles, labour, equipment, HSN; PUT HSN; /bg-purposes CRUD), `owner_app/guide_zip.py` + `GET /api/owner-app-links/guide` (Owner only). FDEdit model accepts opening_balance basis (only non-money fields editable then).
- Hard delete only in fd_bg delete: narrowly `{id, company_id}`, after full archive row in `fd_bg_deleted`, only from explicit user Delete (reason + Yes/No). Masters = soft (status deleted).
- Frontend: `components/ConfirmYesNo.jsx`, `fdbg/BGFormFields.jsx`, `fdbg/DeleteWithReason.jsx`, `masters/MasterRowActions.jsx`, `masters/BGPurposesTab.jsx`; FDPage/BGPage edit+delete; MastersPage all tabs; ServicesTab edit/delete; AndroidAppPage Yes/No + guide zip; FDBGReportsPage purpose filter. Control manifest filled via `scripts/policy-rules-fdbg-masters.json`.
- Guide 3.1.0 (GUIDE_VERSION), docs + samples regenerated live: 04-MILAAN all 4 companies "sab OK", 0 FARQ.
- Self checks: `tests/tools/p1_fdbg_journey.py` and `tests/tools/p1_masters_journey.py` (ST7301) all PASS; iter290/291/292 updated (BG now linked to FD + purpose, close BG before FD) 30 pass; owner app p2/p3 pass (one stale log line 500 from an old fixed r_history bug); 933 routes, 0 unreviewed.
- Pre-existing unrelated failures: tests using deleted creds (XX0000, old test_fd_bg_module/iter116/core_masters_audit login 401).

## 2026-12-01 — Final
- iter343 ALL PASS (user Challan 8.49 bug FIXED). Fixes after it: AndroidAppPage cancel-code clears LINK CODE panel + toast "Code cancelled. It no longer works."; Unlink all clears panel; `checking_types.deleted_fields()` friendly rows for fd_bg_deleted (dates 01 Dec 2026, Record only, Linked FD incl. deleted). iter344 ALL PASS.
