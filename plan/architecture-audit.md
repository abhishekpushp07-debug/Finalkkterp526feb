# SitePe ERP: architecture audit (read-only)

- **Date:** December 2026.
- **Scope:** the repository as it is (`backend/`, `frontend/src/`, phone pipeline `backend/owner_app/`).
- **Method:** files were read; nothing was changed or run. Commands were not available in this pass, so these are **not measured yet**:
  - change frequency from git history
  - exact import counts
  - whether flags are referenced
  - which callers use `get_rpt_mode` and `is_audit`

  Where a claim rests on reading, it says so. Each open point is listed with how to settle it.

---

## 1. Current architecture overview

### Frontend (React 19, built and served statically)
- **`App.js` (574 lines):**
  - every route
  - `lazyRetry` code-splitting
  - a stale-chunk reload
- **`pages/` (about 150 screen files):**
  - one file per screen
  - some files hold several screens (`SalaryModulePage.js` exports `SalaryHomePage`, `StaffMasterPage`, …)
- **`components/<domain>/`:** pieces per domain (`ledger/`, `payments/`, `entry/`, `masters/`, `reports/`, `access/`, `checking/`, `ui/` …).
- **`services/`:**
  - the HTTP door: `api.js` (443 lines) and `managedAxios.js` (concurrency limiter, cancel groups, busy retry)
  - small per-feature clients: `salaryTds.js`, `tdsRegister.js`, `duesBook.js` …
  - the rights manifest: `controlPolicyManifest.json`, generated from the backend route policies by `plugins/explicit-access-plugin.cjs`
- **Context:** `AuthContext`, `SiteContext`.

### Backend (FastAPI + Motor, MongoDB)
- **`server.py` (965 lines):**
  - app creation and middlewares (service isolation, performance log, bank write fence, query-limit clamp)
  - readiness and health
  - startup work
- **`routers/` (115 router files):** HTTP endpoints. Some are large and also used as libraries by other modules (see §4).
- **About 300 top-level domain modules:**
  - business rules, report sources and maths
  - per-module lifecycle guards (`*_rejects.py`, `*_edit.py`, `*_reversals.py`)
- **`deps.py` (358 lines), used by everything:**
  - the database handle, where `db = JournalDatabase(raw_db)` journals every write
  - sign-in (`get_current_user`, with three identity paths)
  - the legacy permission check
  - financial year, document numbering and the audit log
  - the party-type cache
  - a re-export of `update_stock`
- **Shared rules:**
  - **`access_control/`:**
    - route guard and rules
    - `report_reader.py`: a scoped read proxy for reports
    - `record_scope.py`
    - `salary_scope.py`
    - `site_narrow.py`
  - **`business_commands/`:** journal, dry run ("Jaanch"), recovery, projections.
  - **`rejected_rule.py`:** the one "final Rejected counts nowhere" rule.
  - **`feature_flags.py`:** 147 flags.
  - **`emergency_lock.py`.**
- **Packages:** `ca_book/`, `universal_book/`, `client_portal/`, `documents/`, `report_logic_canonical/` (`oracle.py`), `ci/`.

### Phone pipeline (`owner-app/v1`)
- **Endpoints:** `routers/owner_app.py` and `routers/owner_app_phone.py`.
- **`owner_app/`:**
  - the registry
  - 20 `r_*` readers
  - 10 `forms_*` Create definitions
  - `webshape.py`, which runs the website's own report configs through QuickJS
  - `writes.py` and `checking.py`
- **How it reuses the website:** it calls the website's own handlers in-process (`reader.get("/api/...")`), so most figures come from the website's code. The exception is bill / challan pricing (see D1).

### Business rules: where they live
| Rule | Home | Also implemented in |
|---|---|---|
| Bill / challan maths (discount, GST on material after discount, GST per charge) | `frontend/src/components/ledger/billPricing.js` | `backend/owner_app/forms_goods.py` (a hand port); the server only checks that the parts add up (`transaction_validation.validate_invoice`) |
| Paise rounding | spread out | see D2: 5 Python and 2 JS versions |
| Who sees which site | `transaction_queries.site_scope` | `access_control/report_reader.py` (per collection), `record_scope.py`, `salary_scope.py` |
| Company (tenant) fence | typed by hand in each query (`{"company_id": user["company_id"], ...}`) | the report proxy adds it automatically for opted-in report routers |
| Final Rejected counts nowhere | `rejected_rule.py` | applied by hand (`counting(query)`) in each money query |
| Maker-checker / 2nd Opinion | `maker_checker.py` (server) | `frontend/src/services/makerChecker.js` (screen buttons) |
| Payment TDS | `payment_tds.py` (server) | screen preview `TdsAmountFields.jsx` (`round2`, `kindTotal`) |
| "Today" and financial year | `control_sources.today_ist` (IST) | `deps.get_financial_year` (**UTC**), `frontend/src/utils/istDate.js` (IST) |

### Documented vs actual
- `README.md` is the platform placeholder ("Here are your Instructions").
- `AGENTS.md` holds the coding rules, not a map.
- The `server.py` docstring says "Fully modularized: Only Settings routes remain here", but the file is 965 lines of app setup, middlewares and startup work. That claim is stale.
- `routers/settings.py` says it was "Extracted from server.py".
- **Conclusion:** there is no current architecture document. §2 below is the first map.

---

## 2. Module dependency map

```
Browser
  App.js ──► pages/* ──► components/<domain>/* ──► services/api.js ─┐
                    └──► (some pages) managedAxios.create() ────────┤──► /api/*
                                                                    │
Phone app ──► /api/owner-app/v1/* ──► routers/owner_app*.py ──► owner_app/*
                                         │  (registry, r_*, forms_*, webshape+QuickJS)
                                         └──► in-process reader.get("/api/...") ──┐
                                                                                  ▼
server.py (middlewares, startup) ──► routers/* (115) ──► domain modules (~300) ──► deps.db (JournalDatabase) ──► MongoDB
                                          │                    │
                                          └────► access_control/* · business_commands/* · rejected_rule · feature_flags · emergency_lock
```

### Dependencies that point the wrong way (a domain module or `deps` depends on a router or a higher layer)
- `party_dues_card.py` imports `routers.transactions.get_party_ledger`, inside a function.
- `owner_app/forms_goods.py` imports `routers.work_programme.site_stages_dropdown`, inside a function.
- `deps.get_current_user` imports `access_control.service`, `business_commands.service` and `emergency_lock`, inside the function.

### Import cycles held apart by function-level imports
- **`deps` ↔ `stock_service`:** `deps.py` ends with `from stock_service import update_stock`, and `stock_service.update_stock` does `from deps import db` inside the function.
- **`routers.transactions` ↔ `party_dues_card`:** the router depends on domain modules, and `party_dues_card` depends back on the router.
- **Why these are fragile:** each cycle works only because the import sits inside a function. A tidy-up that moves the import to the top of the file breaks the server at start.

### Fan-in and fan-out, as read
- **`routers/transactions.py` imports from about 25 modules** (lines 2–45):
  - stock, settlement, materialization, challan numbers, item identity
  - corrections, receipts, deposits, payment purpose
  - access control, and more
- **`deps.py` is imported by practically every router and most domain modules.**

---

## 3. Confirmed duplicate business logic

### D1. Bill / challan pricing exists three times, and the server does not enforce it (HIGH: money)
- **The three copies:**
  - `frontend/src/components/ledger/billPricing.js` → `priceBill`: computes the discount (flat or %), "GST % on material after discount" and GST on each charge.
  - `backend/owner_app/forms_goods.py` → `price()`: a hand port. Its docstring says it is "worked out exactly like the website's billPricing.js".
  - `backend/transaction_validation.py` → `validate_invoice`:
    - recomputes line amounts and line tax;
    - for the totals, only checks `grand = subtotal − discount_amount + charges + gst_amount + line_tax`;
    - takes `discount_amount` and `gst_amount` as sent. It never derives them from `discount_type` / `discount_value` / `gst_percent` / `*_gst_percent`.
- **What is difficult today:** a change to the GST or discount rule has to be made identically in JS and Python. The server cannot notice if the two drift.
- **Why it is risky:**
  - Any request whose GST amount disagrees with its own GST % is stored as sent. A buggy screen, an older phone build or a hand-made request can save "GST 18%" with ₹0 GST.
  - It then flows into the CA book, the GST return sheet and the Tally export.
  - The test audit confirms the gap: deliberately broken discount / GST / rounding survived 167 bill tests.
- **Improvement:**
  - The server owns one pricing function. The phone pipeline imports it, and its copy is deleted.
  - The screen keeps its instant preview, but one shared file of worked examples is checked against both the JS and the Python code.

### D2. Paise rounding: seven versions, two different behaviours (MEDIUM: money)
| Where | Returns | Rounding |
|---|---|---|
| `transaction_validation.money` | Decimal | half-up |
| `supplier_settlement.money` (also used by `payment_tds`, `supplier_report_math`, `financial_report_common`, `party_dues_card`) | float, −0 → 0 | half-up |
| `stock_service.amount` | float | half-up |
| `owner_app/forms_goods.money` | Decimal | half-up |
| `receipt_service.money` | Decimal | **Python's default context: half-even (banker's rounding)** |
| `billPricing.js` `money` | decimal.js | half-up |
| `TdsAmountFields.jsx` `round2` | JS float (`Math.round(x*100)/100`) | float error possible (1.005 → 1.00) |

- **Risk:**
  - `receipt_service` rounds ₹2.345 to ₹2.34, while bills round it to ₹2.35.
  - Stored values are usually already in whole paise, so the impact is likely small. It shows up on derived amounts such as percentages.
- **Improvement:** one rounding function (half-up, Decimal) used everywhere, after a read-only check proves that no stored figure changes.

### D3. Site visibility: four implementations, one confirmed disagreement (MEDIUM: who sees what)
- **The four places:**
  - `transaction_queries.site_scope`: the generic `site_id` fence.
  - `access_control/report_reader.py` `scope_prefix`: about 25 collection-specific rules.
  - `access_control/record_scope.py` `authorized_record`: record history / source view.
  - `access_control/salary_scope.py`.
- **Disagreement:** a **Site transfer** is treated differently by reports and by record history.
  - In **reports** (`report_reader`, line ~144), a site-limited person sees a transfer only when **both** sites are theirs.
  - In **record history** (`record_scope`, lines 46–52), they may open it when **either** site is theirs.
- **Risk:** the same person sees a transfer in history but not in reports (or the reverse), and the two rules can drift further with each change.
- **Improvement:**
  - one function decides "may this person see this transfer", and both places call it;
  - which rule is right ("both" or "either") is a visibility rule, so it is shown to the owner with examples before it changes.

### D4. Maker-checker rule: twice (LOW)
- **The two copies:** `maker_checker.py` on the server, and `services/makerChecker.js` on screen (`isMyEntry` = `created_by` or `updated_by`; `isFirstChecker`).
- **Risk:** the server refuses anyway, but the screen can show a button that then fails, or hide one that should be there. The phone does not have this problem because it uses the server's `can_decide`.
- **Improvement:** keep it, plus one shared-examples check. Optionally the website reads the server's `can_decide` too.

### D5. "Which day is it": two clocks (LOW, confirmed)
- **The two clocks:**
  - `deps.get_financial_year()` uses `datetime.now(timezone.utc)`;
  - the business day everywhere else is IST (`control_sources.today_ist`, `utils/istDate.js`).
- **Effect:** on 1 April between 00:00 and 05:30 IST, new bill, challan and receipt numbers come from the **previous** year's series.
- **Improvement:** a one-line fix (IST), with a check at 1 April 02:00 IST.

### D6. Money shown on screen: at least four formatters (LOW-MEDIUM: reading figures)
| Formatter | What a missing value shows |
|---|---|
| `services/api.js` `formatCurrency` | **₹0.00** |
| `components/ledger/ledgerFormat.js` `formatLedgerMoney` | **—** |
| `services/reportMoney.js` `formatReportMoney` | **Unavailable** |
| `billPricing.js` `rupees` | **₹0.00** |

- **Risk:** the same missing figure reads as zero on one screen and as "not available" on another. An owner can take missing data for "nothing due".
- **Improvement:** one formatter with one explicit "missing" look, adopted screen by screen.

### D7. Bill "audit" flag decided by the client (TO CONFIRM)
- **The rule** "any GST % makes it an audit entry" sits in two places:
  - in the screen (`billPricing.withPricing`);
  - in the phone port (`forms_goods.priced`).
- **On the server**, `BillRequest.is_audit` / `ChallanRequest.is_audit` are `Optional[bool] = None`, with the comment "Default: True if GST entered". So the server derives the flag only when none is sent.
- **Open point:** whether an explicit `false` with GST > 0 is an intended operator override. One read of the create/edit handlers settles it.
  - If it is not intended, a GST bill can be left out of the Audit (CA) book.
  - If it is intended, it should be documented as such.

### Duplication that is reasonable (no action)
- **`*_rejects.py` (17), `*_edit.py` (9), `*_reversals.py` (4):** module-specific guards on top of **one** shared rule (`rejected_rule.counts` / `counting`). Each module's wording and conditions differ for real reasons (e.g. a labour entry already on a bill waits for that bill).
- **The rights manifest on the frontend:** generated from the backend route policies at build time; it is a designed sync, not a copy.
- **Phone reports:** they run the website's own report configs through QuickJS and call the website's own handlers. This removes duplication rather than adding it.
- **`tdsRegister.js` `fyOf` / `quarterOf`:** used only to build filter choices; the figures come from the server.

---

## 4. Excessively coupled or oversized modules

| Module | Size | What it does too much of |
|---|---:|---|
| `backend/routers/transactions.py` | 1,755 lines | 7 domains in one router (Challans, Bills, Payments, Expenses, Govt Receipts, Checking, Ledgers); about 25 imports; an import placed after a function (line 25); also used as a library (`get_party_ledger`) |
| `backend/routers/salary_v2.py` | 1,108 | staff master, templates, payroll run, payments, ledgers, reports |
| `backend/server.py` | 965 | app, middlewares, health, startup jobs; stale docstring |
| `backend/routers/settings.py` | 889 | projects, sites, parties, items, banks |
| `backend/routers/work_programme.py` | 816 | WP overview, stages, materials, approvals |
| `backend/routers/reports_comprehensive.py` | 809 | "60 reports across 5 sections" in one file |
| `backend/routers/roznamcha.py` | 658 | wallets, transfers, expenses |
| `backend/deps.py` | 358 | DB client and replica, sign-in (3 identity paths plus a shadow), legacy permission check, FY, numbering, audit log, party-type cache, stock re-export; a change here touches every router |
| `backend/feature_flags.py` | 147 flags | about 93 ENABLED (each keeps an old path), about 28 DISABLED (some for a year), 23 lowercase `shadow`, 2 CANARY, 1 `off` |
| `frontend/src/pages/SalaryModulePage.js` | 1,010 | several salary screens in one file |
| `frontend/src/pages/CheckingPage.js` | 844 | list, filters, entry view, decisions |
| `frontend/src/components/Layout.js` | 707 | shell, menu, banners, prefetch |
| `frontend/src/pages/BillFormPage.js` | 607 | form, pricing wiring, challan refs, party identity, drafts, attachments |
| `frontend/src/App.js` | 574 | all routes |

### Overlapping report entry points (for the owner to decide; not to be removed without his yes, per AGENTS.md)
- **Website screens (7):**
  - `ReportsPage`, `ReportsCenterPage`, `ReportsHubPage`, `SimpleReportsPage`, `DetailedReportsPage`
  - `InventoryReportsPage` **and** `InventoryReportsNewPage`
- **Backend:** `reports_legacy` (9 old reports), `reports_comprehensive`, `reports_detailed`, `reports_simple`, `reports_expense`, `reports_inventory`, `reports_site_transfer`, `source_reports`, `universal_report`.

### Feature-flag findings (confirmed by reading `feature_flags.py` and `report_shadow.py`)
- **CANARY means two different things in one module.**
  - `flag_enabled()` returns True for CANARY for **every** company. A comment there still says "In production, use hash(company_id) % 10 < 2".
  - `flag_mode()` gives CANARY to a fixed 20 companies, or to the 2 test companies.
  - So `REPORT_LANE_V1` / `PREWARM_V1` behave differently depending on which function the caller uses.
- **The 23 `RPT_*_MODE = "shadow"` settings are read as off.**
  - `get_rpt_mode()` returns `flag_enabled(name) or "off"`, i.e. True / False / "off".
  - `flag_enabled` does not recognise lowercase `"shadow"`.
  - A caller testing `mode == "on"` can therefore never switch to the new pipeline. The report-migration machinery (`report_shadow.py`, new pipelines, shadow logs) looks dormant.
  - The callers are not traced yet; the first pocket of the flag clean-up confirms this.
- **`REPORT_CANONICAL_V2_GLOBAL` contradicts the flags it controls.**
  - It is DISABLED, and its description reads "if DISABLED, ALL canonical v2 changes fall back to old behavior", while those canonical flags are ENABLED.
  - Its real effect depends on whether any code reads it.
- **Any year-old path can come back with one setting.** Every flag can be forced by an environment variable `FLAG_<NAME>`, so a single env change in production can bring back an old money path without any code change.
- **`FREEZE_LIST` blocks some refactors.** It names modules that "must never be modified" (`transactions_bills`, `transactions_payments`, `salary_v2`, `roznamcha`, `p2`, …). Any split of those modules needs the owner to lift the freeze first.

---

## 5. Maintainability and regression risks

1. **The company fence is typed by hand in every query.**
   - Report routers that use the scoped proxy (`ReportDBProxy` / `report_reader`) get it automatically.
   - Writes and other reads do not. Forgetting it once is a cross-company leak.
   - Today's tests cannot catch this: in the test audit, a deliberately removed fence was "caught" only by an unrelated 429 rate-limit failure.
2. **The Rejected rule is applied by hand** (`counting()`) in each money query. A new report that forgets it counts a Rejected entry in one total and not in another.
3. **Two rights vocabularies coexist.**
   - `require_permission` checks the legacy `permissions` list unless the new guard has already authorised the route (`authorized_permission` and not `legacy_access`).
   - `record_scope.can_view` uses `permission_keys`.
   - A right removed in one vocabulary may still exist in the other until every route is under the new guard.
4. **Flags double the code paths.**
   - 93 ENABLED flags keep their old path alive.
   - The tests exercise only the current path, so the old one silently rots while it stays one env variable away.
5. **The function-level import cycles** (`deps` ↔ `stock_service`, router ↔ domain) break on an innocent import tidy-up.
6. **One router file holds 7 domains.**
   - A change to payments sits in the same file as challans and Checking.
   - Every pocket that touches `transactions.py` re-runs the risk for all seven.
   - The file is also on the freeze list.
7. **Write-path characterization is missing.**
   - There is a strong read safety net:
     - `backend/tools/parity.py` snapshots every GET route for every user;
     - `tools/ui_parity.py` snapshots screen text and test ids;
     - snapshots are kept in `memory/parity/`;
     - `scripts/lean_check.py` ratchets size and lint.
   - Saves are not snapshotted. The existing dry run ("Jaanch": a real save that is then undone) can provide that, and is not yet used for refactors.
8. **The test suite is weak exactly where the duplication is** (see the test audit). The bill maths, rounding and company fence mutations survived.

---

## 6. Recommended minimal refactors (smallest useful first)

**Every item follows the same rules:**
- **First:** characterization tests of today's behaviour.
- **Size:** one pocket = one module.
- **Proof:**
  - parity snapshots before and after must be identical (GET routes for every user, screen text);
  - for write changes, dry-run save answers must be identical too.
- **Behaviour:** what users see does not change, unless the change is the stated fix.

| # | Change | Affected files | Today's difficulty → risk → gain | Verification |
|---|---|---|---|---|
| **M1** (P0) | One server-owned pricing function. `validate_invoice` derives the discount and GST amounts from the boxes and refuses a mismatch. The phone port imports it and its copy is deleted. The screen keeps its preview. | `backend/transaction_validation.py`, `backend/owner_app/forms_goods.py`; tests read `frontend/src/components/ledger/billPricing.js` unchanged | Three copies; the server trusts GST sent → wrong GST can be stored → one rule, enforced where money is saved | 40 shared worked examples (flat/% discount, GST 0/5/12/18/28, charge GST, paise edges) pass in pytest **and** jest; a read-only scan of saved bills/challans lists any whose stored GST ≠ rule (legacy kept as is; refusal applies to new saves and to edits that change pricing boxes) |
| **M2** (P0) | One paise rounding function (Decimal, half-up). | `transaction_validation.py` (home), `supplier_settlement.py`, `stock_service.py`, `receipt_service.py`, `owner_app/forms_goods.py`; frontend `TdsAmountFields.jsx` → decimal.js | Seven helpers, one banker's-rounding → paisa disagreements across books → one rule | Edge examples 2.345, 1.005, 0.125, −0.005; read-only proof that no stored receipt figure changes; GET parity identical |
| **M3** (P0) | IST financial year for numbering. | `backend/deps.py` `get_financial_year` | Two clocks → wrong FY series for 5½ hours each year → one clock | Frozen-clock test at 1 April 02:00 IST |
| **M4** (P1) | Move the party-ledger reader out of the router into a domain module; the router and `party_dues_card` call it. | `routers/transactions.py`, `party_dues_card.py`, the new or existing domain module (e.g. `party_ledger_rows.py`) | Domain depends on a router, with a hidden cycle → removes the cycle | GET parity for ledger, Dues Book and Home dues; identical |
| **M5** (P1) | Flag clean-up part 1 (dormant code only): confirm the `get_rpt_mode` callers; delete the unreachable new-pipeline / shadow code and its 23 flags; fix the two CANARY meanings into one. | `report_shadow.py`, `feature_flags.py`, each report router that calls `get_rpt_mode` | Dead and contradictory switches → confusion, and an env var can flip money paths → fewer paths, one meaning | GET parity identical; flag-state table before and after |
| **M6** (P1) | One "may see this transfer" function, used by reports and record history. | `access_control/report_reader.py`, `access_control/record_scope.py` | Two rules → inconsistent visibility → one rule | Matrix test for site-limited users (from-site only, to-site only, both); which rule is right goes to the owner with examples |
| **M7** (P1) | A "Rejected counts nowhere" sweep: for each `RULE_ON` collection, add one Rejected entry in a throwaway copy and assert every money report is unchanged. Code changes only where a report moves. | tests; affected report module(s) only | Hand-applied rule → silent drift → proven everywhere | The sweep itself, in the pre-publish gate |
| **M8** (P2) | Settle D7 (audit flag): read the create/edit handlers. If an explicit `false` with GST is not an intended override, the server owns the rule. | `routers/transactions.py` (bill/challan save) | Compliance rule in the client → a GST bill can miss the CA book | Dry-run save examples; CA book parity |
| **M9** (P2) | One money formatter with one explicit "missing" look; screens switch one at a time. | `services/api.js`, `components/ledger/ledgerFormat.js`, `services/reportMoney.js`, `billPricing.js` (`rupees`) | Four looks for "missing" → misreading → one meaning | UI parity per screen (text changes only where "missing" was shown as ₹0.00, listed in advance) |
| **M10** (P2) | Remove the dead HTTP instances on pages, such as the `BillFormPage` interceptor that never runs (`managedAxios.create()` interceptors are no-ops); pages use `services/api.js`. | `BillFormPage.js` and any page with the same pattern | Misleading code → wrong fixes later | UI parity; network calls identical |
| **M11** (P3) | Rights: confirm every route is under the new guard, then retire the legacy `permissions` branch of `require_permission`. | `deps.py`, `access_control/*` | Two vocabularies → a removed right can survive | Rights matrix for every user and route (the existing rights parity tests) |
| **M12** (P3) | Flag clean-up part 2: for flags ENABLED ≥ 3 months, delete the flag and its old branch, one module per pocket. DISABLED fixes (A1/B1/C1/D1/E4/A5/B4: site-transfer bills in dues) are each listed with the report and figures they would change, and switched only after the owner's yes. | `feature_flags.py` plus one module per pocket | Two paths per flag → one | GET parity identical per pocket |
| **M13** (P3, blocked) | Split `routers/transactions.py` by entry type, and `SalaryModulePage.js` / `CheckingPage.js` by screen, as pure moves. | as named | 1,000–1,750-line files hold unrelated features → smaller blast radius | Route list, rights manifest, GET parity and UI parity identical. **Blocked** for modules on `FREEZE_LIST` until the owner lifts the freeze. |

### Deliberately not recommended now
- **Splitting `deps.py`:** it is imported by every router, so a move touches about 115 files for little gain. Only the FY fix (M3) and the M11 retirement touch it.
- **A central scoped repository for every read and write:** it would rewrite every module at the last phase. The company fence is proven by tests instead (Pakka Saboot Phase 1), and fixed only where a leak is found.
- **Microservices, a rewrite of the report engines, or a TypeScript migration:** none has evidence that it is needed.

---

## 7. Prioritized cleanup roadmap and verification tests

### Step 0: tooling and evidence
Starts the first building pocket; nothing in the app changes.
- `git log --name-only` for the last 90 days, to rank hot files. This replaces the change-frequency gap in this audit.
- An import-graph print, to confirm the cycles and the router-as-library uses.
- A flag-reference table: every flag, the files that read it, and its state.
- A write-path characterization harness on the existing dry run: the same save in, the same answer and preimages out.

### Wave A (with Pakka Saboot Phase 1): money first
1. Characterization tests:
   - D1 (shared pricing examples)
   - D2 (rounding edges)
   - D5 (1 April IST)
   - D3 (transfer visibility matrix)
   - M7 (the Rejected sweep)
2. M1, M2, M3: each in its own pocket, after its tests are green on today's code.

### Wave B (with Phase 2): fewer paths, one meaning
M4, M5, M6, M7 fixes (if any), M8, M9, M10.

### Wave C (with Phase 3): structure
M11, M12, and M13 for modules not on the freeze list.

### Verification for every pocket
1. Lean check: `python3 /app/scripts/lean_check.py --base <start commit> <files>`.
2. GET parity: `PYTHONHASHSEED=0 python tools/parity.py <module> <label>`, then `--diff`. Must be identical except for the declared fix.
3. UI parity: `python tools/ui_parity.py <label>`, then `--diff`.
4. Dry-run save parity for any write change.
5. The pocket's own characterization tests, plus the pre-publish gate.

### Done means
- the duplicated money rules (D1, D2) have one home;
- the dormant switches are gone;
- every remaining duplicate is either removed or listed here as "reasonable" with its reason.
