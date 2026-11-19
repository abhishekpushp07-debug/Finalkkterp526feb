# PHASE 1 PLAN: Item identity chain, report export/date, bigger drill-down

Status: PLAN ONLY. Owner said "Only plan. Do not code." (2026-11-19). No app code was changed while writing this.
Start coding only after the owner says so.

Owner language: Hinglish. Owner will not test himself: every step ends with reviewer + testing agent.

## 0. Owner's requirement (his words, condensed)

1. Item Categories are the first master.
2. Unit: while adding a unit, ask which item categories (many) it belongs to. One unit can sit in many categories.
3. Items are added inside an item category (pick category, then add item). An item has NO unit of its own.
4. Supplier identity = name + item categories (many). Example: Rakesh supplies Iron and Electricals.
5. In challan / bill: pick supplier, then only that supplier's categories, then only items of those categories,
   then only units of that item's category (Iron 8 mm sometimes pieces, sometimes kg, sometimes tonne).
6. Everything flexible; one single item-category / item database used everywhere.
7. Many reports (aggregate, KPIs, Company Insights, concurrent, site reports) miss Excel/PDF export and date options. Check ALL reports.
8. Drill-down is liked but must be a lot bigger, and scrolling a lot wider/easier.
9. New feature "PC": site-wise, for individuals. Details will come later. Do not design yet.

## 1. Owner decisions taken on 2026-11-19 (do not re-ask)

| Decision | Answer |
|---|---|
| Same item in different units, how is stock counted | "Jahan pakka hisaab ho wahi jodo": units with a fixed conversion (kg, quintal, tonne) are added together; units without one (pieces, bags) stay as their own stock line. Owner was told this changes the locked stock logic and chose it. |
| Supplier with no category attached | Show no items in challan/bill; show a message and a one-tap way to attach categories. |
| Where the save problem was seen | LIVE app. |
| Extra | While creating a unit always ask item categories. All item categories must come from one database everywhere. |
| Site-inactive fixes and photo deletion | Moved to Phase 2 (after this). |
| Deploy to live | Not answered. Default: nothing is deployed until the owner asks. |
| Old Mappings (second message, 2026-11-19) | "Purani mappings hata do. Main sab zero se shuru karunga." Remove the Mappings (Rates) screen and its data; nothing is carried over. |
| Who gets item categories (second message) | Every party ("individuals"), not only suppliers. Service-type categories (per-contract services, consultancy, etc.) attach to individuals too. My earlier supplier-only assumption was wrong. |
| Order | Item chain first; report date range / export (KPI 38 and the like) after it. |

Assumptions made (say so to the owner, change if he objects):
- One item belongs to exactly one category.
- Each category is marked Material (keeps stock) or Service (no stock), so Consultancy or per-contract service items never create stock. NOT yet confirmed by the owner.
- "Zero se shuru" = old mapping links are deleted and not carried over. Existing items, units and categories are NOT deleted unless the owner says so, because old bills, challans and stock refer to them. ASKED on 2026-11-19, answer pending.
- Site-party mappings and rate contracts are not on the Mappings screen and are left untouched.

## 2. What was verified (read-only) and what was not

### Confirmed in code + preview
| # | Finding | Evidence |
|---|---|---|
| F1 | After picking a supplier, the item list in challan/bill/GRN is always empty | `ChallanFormPage.js` passes `supplierId` to `SmartItemSelector`; `GET /api/masters/smart/items?supplier_id=` returns `{"items":[]}` when the supplier has no `item_supplier_mappings` (masters.py ~1117-1127). Preview: 0 mappings in both companies; live call returned `{"items":[]}`. |
| F2 | Items form does not read the Units or Item Categories masters | `ItemsPage.js` lines 14-15: hard-coded `UNITS` and `CATEGORIES`. |
| F3 | Item save is rejected even though units exist | `POST /api/items` validates unit and category by exact, case-sensitive match (`validators.py` 46-64, flag `FF_VALIDATE_MASTER_FK_V1` ENABLED). Seeded masters are `Kg`, `Nos`, `Bags`, `Cement & Concrete`; the form sends `kg`, `nos`, `Cement`. |
| F4 | Unit form never asks for item categories | `MastersPage.js` UnitsTab form: name, symbol, type, conversion factor only. No link field in `units`. |
| F5 | Supplier form has no place for item categories | `PartiesPage.js` form + `PartyRequest` have no such field. |
| F6 | Item category cannot be activated/deactivated | No control in the UI; list hides inactive ones; `PATCH /item-categories/{id}/status` returns "Category deactivated" BEFORE updating when active items exist (masters.py 272-276), so nothing changes. |
| F7 | Unit type list differs between screen and server | Screen offers `lumpsum`; server allows weight, volume, count, length, area, time, pack, other. Choosing Lumpsum gives 400. |
| F8 | Stock adds numbers of different units together | `stock_service.update_stock` keys a position by site + item + stage and overwrites `unit` with the latest one. 100 kg then 2 tonne becomes "102 tonne". Masked today because unit choice is narrow. |
| F9 | Item list needs typing before anything shows | `SmartItemSelector` returns nothing until one character is typed. |
| F10 | KPI #38 "Aggregate All Expense": no export, no date | `KpiDrilldownModals.js` `ExpenseAggregateModal`. Seen live in preview: popup 680 px wide on a 1920 px screen, 0 date inputs, no export button. |
| F11 | More Insights popups with gaps | `LoanAggregateModal` (no export, no date), `ConcurrentPartyModal` (no export), generic `KpiDetailModal` (no export, no date), `FinanceFDModal` / `FinanceBGModal` / `FinanceInterestModal` / `MaterialRatesModal` (no date). |
| F12 | Company Insights page has no date picker | `CompanyInsightsPage.js` calls `/api/simple-reports/company/detailed-analysis` with no dates. The endpoint already accepts `date_from`, `date_to`, `site_ids`. |
| F13 | Drill-down is narrow with tiny text | Shared `ModalShell` max width 700 px; hand-built shells 680-720 px; text 8-10 px; cells cut with "..."; no sideways scroll; row detail panel 420 px. |

### Not confirmed
- Why adding a Unit and adding an Item Category "does not work" on LIVE. In preview the dialogs open, the buttons are enabled and the same endpoints have returned 200. I did not press Save in preview (plan-only, and preview data must stay clean).
  Suspects, in order: (a) live serves `Cache-Control: private, max-age=60, stale-while-revalidate=300` on `GET /api/masters/*` (set in `server.py` ServiceIsolationMiddleware; preview's edge overrides it to no-store), so the list shown after a save is the old one; (b) F7 Lumpsum type; (c) a stuck company save lock (`business_locks`) on live; (d) live running an older build.
- LIVE diagnosis received 2026-11-19 (deployer, read-only, live run 08bace87 deployed 19 Nov 11:39 UTC):
  - Suspect (a) CONFIRMED. Unit and category saves returned 200 and the records exist (unit symbol `KG` / name KILOGRAM, category `IRON`, both active) in company "e.g. KKT Constructions" (code EG9032). Live passes `Cache-Control: private, max-age=60, stale-while-revalidate=300` on `GET /api/masters/*`, so the browser shows the old list for up to 60 seconds. Fix is in A1 (stop sending that header).
  - F3 CONFIRMED on live: `POST /api/items` returned 400 four times (form sends `kg`/`nos`/`Cement`, masters hold `KG`/`IRON`).
  - Suspect (c) REFUTED: `business_locks` empty, no running or recovery_required commands.
  - Suspect (d): live build is slightly behind current code (`routers/site_inactive.py` absent), so the site-inactive feature is not on live yet.
  - A second, empty company "KKT Constructions" (code KK5528) exists on live with zero units/categories. Ask the owner which one he uses.
  - Suspect (b) Lumpsum type: not seen in live logs; still a code-level defect (F7).
- The full list of reports missing export/date. Only the Insights popups above are confirmed. Step B1 produces the full list.

## 3. Rules of this codebase that shape the plan

- Frozen list (`/app/memory/ABSOLUTE_RULES.md`): Bills/Challan data entry (`routers/transactions.py`, `bills`, `challans`), Real Stock Status (`inventory_stock`, `stock_transactions`), Company Report KPI logic. UI-only changes are allowed with owner approval; logic/schema changes need explicit approval. The stock-unit decision above is that approval for stock; saved bill/challan line fields stay exactly as today (`item_id`, `item_name`, `unit`, `quantity`, `rate`).
- Every logic change sits behind a switch in `backend/feature_flags.py`: `MASTERS_CATEGORY_IDENTITY_V1` (masters + selectors) and `STOCK_UNIT_FAMILY_V1` (stock). Rollback = switch off.
- Deny-default access catalogue: a new backend route is blocked until registered in `backend/access_control/route_policies.json`. This plan extends existing routes and adds none. If one becomes necessary, register it and say so.
- Every new clickable element must be added to `frontend/src/services/controlPolicyManifest.json` (`node scripts/missing-control-policies.cjs <files>`), otherwise the build fails.
- Preview serves the built frontend: run `yarn build` (background) after UI edits.
- A mobile client (`app-api`) uses the same smart endpoints: response shapes may gain fields, never lose them.
- Preview data: FU1750 and JO2026 must stay clean. Tests use a labelled TEST journey with snapshot + cleanup script, as in Batches 8-14.
- Production cannot be written from here. Any data backfill ships as an idempotent in-app step.
- Mongo backup before the stock change (Rule 3).

## 4. Target data model

```
item_categories   id, name, code, status, kind (material | service)   (single source, used everywhere)
units             + item_category_ids: [category_id]           (many categories per unit)
                    unit_type, base_unit_id, conversion_factor  (already exist; define "1 Tonne = 1000 Kg")
items             + category_id (required for new items)       category (name) kept in sync for old reports
                    unit -> optional, legacy only
parties (any type)+ item_category_ids: [category_id]
inventory_stock   + stock_unit                                 (part of the position key, see A3)
```
Removed (owner decision): `item_supplier_mappings`, `item_unit_mappings` and the Mappings (Rates) screen. See A5.

Lookup chain used by every entry form:
party -> party.item_category_ids -> items where category_id in that list -> units where item.category_id in unit.item_category_ids.

Unit families for stock ("pakka hisaab"): units joined by `base_unit_id` + `conversion_factor` form one family and stock is kept in the family's base unit (tonne, quintal, gram -> kg). A unit with no base (pieces, bag, bundle, nos, trip) is its own family and its stock is a separate line.

## 5. Steps (each one small and testable; hard parts first)

### PART A: Item identity chain (P0, blocks all stock/bill testing)

**A0. Reproduce and baseline. No code.**
- Read the live diagnosis result. In preview, under a labelled TEST journey, add one category, one unit, one item, one supplier through the screens and record status code + message of every save.
- Test: a table "screen, action, result on preview, result on live". Snapshot taken before, cleanup after.

**A1. Backend model behind `MASTERS_CATEGORY_IDENTITY_V1`.**
- Item categories: fix the activate/deactivate early return (F6); list can include inactive for the masters screen; each category returns counts of items, units, suppliers; block duplicate names.
- Units: accept and validate `item_category_ids` (at least one for a new unit); one unit-type list shared by screen and server (add lumpsum, pack, other) (F7); `base_unit_id` must be same type, no loops, factor > 0.
- Items: `category_id` required for new items, `unit` optional; keep `category` name in sync; case-insensitive duplicate check inside a category.
- Parties: `item_category_ids` accepted for every party type.
- Item categories: `kind` = material or service; items of a service category never post stock.
- Rate suggestion (`smart/rate`, `smart/suggested-rate`) reads the last actual bill/challan line of that party + item instead of the mapping table.
- Smart lookups, same routes: `smart/items?supplier_id=` filters by the supplier's categories and returns the list without typing (F1, F9), each item carrying `category_id`, `category_name`, `valid_units` from its category; `smart/units-for-item/{id}` returns the category's units. Supplier with no categories returns an empty list plus a reason code.
- If the live diagnosis confirms suspect (a): stop sending the 60-second cache header on `/api/masters/*`.
- Test (pytest, API only): Iron + Electricals; pcs in both, kg and tonne in Iron only; Iron 8 mm, Wire 2.5 mm; Rakesh (both), supplier B (Electricals), supplier C (none). Assert exact item and unit lists per supplier; inactive category drops out; unknown or other-company ids rejected; switch OFF gives today's responses byte-for-byte.

**A2. Masters screens.**
- Item Categories: add, edit, activate/deactivate; each card shows "N items, N units, N suppliers"; opening a category lists its items and units with "Add item here".
- Units: the form asks "Kin item categories mein?" (multi-select, required) and optional "1 [this unit] = __ [base unit]"; cards show category chips.
- Items: category from the master (required), no unit field; category filter from the master (remove hard-coded lists, F2); a "Bina category" tab for old items with bulk assign.
- Party form (every party type): "Item categories" multi-select; chips on the party row.
- Category form: Material / Service choice.
- Test (UI, 390 and 1920): create each record, see it in the list at once, edit it, deactivate/reactivate a category; no horizontal overflow.

**A3. Stock by unit family behind `STOCK_UNIT_FAMILY_V1`. Most delicate step.**
- Position key gains `stock_unit`. Receipt converts to the family base (2 tonne @ 60,000 -> 2,000 kg @ 60; value unchanged). Units without a family post to their own line.
- Existing positions: `stock_unit` = their present unit; quantities and values untouched (idempotent backfill, in-app for live).
- Outward moves (consumption, site transfer, adjustment, stock count, returns) pick a stock line (item + unit); quantity may be entered in any unit of the same family.
- Stock screens and reports show one line per item + stock unit; value totals unchanged.
- Test: mongodump first. Before/after proof on FU1750 (11 positions, total value 1,63,980.18) must match to the paisa with the switch ON. New journey: Iron 8 mm received as 2 tonne, 500 kg and 120 pcs gives 2,500 kg and 120 pcs; consume 300 kg and 20 pcs; transfer 1 tonne; reverse one receipt. Re-run the Batch 9 stock oracle (`tests/batch9/stock_tie.py`, GET only) and expect 0 failures.

**A4. Entry forms: Challan, Bill (stock lines), GRN.**
- After the supplier is picked: item dropdown opens with that supplier's items, grouped by category, searchable; unit dropdown shows only the item's category units, none forced.
- Supplier without categories: "Is supplier par koi item category nahi lagi" + one-tap "Category jodo" (only for users allowed to edit suppliers).
- Bill "Service / work" line (free text today): pick a service item from the party's service categories; works for every party type (labour, contractor, consultant, etc.). Saved fields stay `item_name` + `unit`, with `item_id` now filled.
- Changing the party clears lines that are no longer allowed, after a confirmation.
- Old entries open and save with their stored item and unit untouched.
- Consumption / transfer / adjustment keep "all stocked items"; their unit list follows the stock line (A3).
- Saved fields and save logic of bills/challans are not changed.
- Test: full journey with Rakesh: challan in pcs, kg, tonne -> stock -> bill -> payment; supplier B cannot see Iron; supplier C sees the message; edit an old challan.

**A5. Remove old Mappings (owner decision).**
- Remove the sidebar link "Mappings (Rates)", route `settings/mappings`, `MappingsPage.js` and its entries in `pagePolicies.js` / control manifest.
- Smart lookups stop reading `item_supplier_mappings` and `item_unit_mappings` (masters.py ~1119, 1164, 1181, 1211, 1262, 1392, 1424, 1489).
- Bill save has a hook that updates `last_rate` in the mapping table (`transactions.py` ~537-544, frozen file). Turn its switch `FF_AUTO_UPDATE_LAST_RATE_V1` off instead of editing the frozen file.
- Data: backup, then delete the two mapping collections' rows per company through an idempotent in-app step (so it also runs on live after deploy). Destructive: confirm with the owner once more right before running.
- Mapping API routes return 410 Gone. `site_party_mappings` and `rate_contracts` untouched.
- Test: no code path reads the two collections; challan/bill save and rate suggestion still work; mobile client lookups unchanged in shape.
- If the owner keeps old items: a "Bina category" list to assign categories by tap. If he wants masters wiped too, that is a separate, confirmed step that must first check no bill, challan or stock row refers to them.

**A6. Gate.** Code review agent, then testing agent (backend + frontend, desktop + mobile), fix everything, TEST journey cleanup, counts back to snapshot.

Optional, needs a separate yes from the owner (touches frozen bill/challan save): server refuses a line whose item or unit is outside the supplier's identity. Until then the rule is enforced by the screens only.

### PART B: Export and date on every report

**B1. Full audit. No code.** Script + screen pass over every report page, KPI popup and drill-down. Output: one table (report, Excel, PDF, date, site filter, where it opens) saved in `/app/plan/` and shown to the owner. Seed = F10-F12.

**B2. Company Insights.**
- Page-level period (This month, Last month, FY, All time, custom From-To) and site filter, wired to the existing endpoint parameters; Excel/PDF of the whole KPI list.
- One shared popup header giving Date + Excel + PDF; apply to the gaps in F10/F11. Position-type popups (FD, BG, loans, material rates) get an "As on" date.
- Numbers are not recalculated differently; only the period sent to the existing endpoints changes.
- Test: each popup: change dates, numbers change; export opens; row count and totals in the file equal the screen.

**B3. Remaining gaps from B1** in batches of at most 10 reports, same test per report.

### PART C: Bigger drill-down, easier scrolling

**C1. One shared shell for all drill-down popups** (27 shared ones + 7 hand-built + KPI detail + row detail panel):
- Desktop about 96% of screen width and 94% height; phone full screen.
- Text 12-14 px instead of 8-10.
- Table scrolls sideways with a thick, always-visible scrollbar; first column and header stay fixed; no text cut with "...".
- Display only. No figures or formulas touched (Company Report KPI logic is frozen).
- Test: screenshots of each popup family at 1920 and 390, overflow check, scroll by wheel, drag and touch.

### PART D: PC (site-wise, individuals)
Parked. Owner will explain. Ask him before designing.

## 6. Order

A0 -> A1 -> A2 -> A3 -> A4 -> A5 -> A6, then C1 and B2 (quick visible wins), then B1's list drives B3.
A3 must be live before A4, otherwise the forms would let mixed units into the old stock logic (F8).

## 7. Phase 2 (after Phase 1, as the owner said)

1. P0: Site-inactive "pre-image proof" compares two `423 Locked` replies and passes wrongly. Until fixed, deactivating a site is not protected by the proof.
2. P1: Legacy `PATCH /api/sites/{id}/status` returns 422 instead of 410.
3. P1: Finish testing of "Inactive sites" segments in remaining reports.
4. 7-day photo deletion with Restore; 120-day archive; Morning Control Email; Approve from report; Inactive Parties 1800 days.

Later / saved requests: see `/app/memory/ROADMAP.md`.
