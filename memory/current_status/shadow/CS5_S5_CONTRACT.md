# CS5-S5 — ChangeRequest JSON + Auto Classifier Contract

## What CS5-S5 Adds
Extends the Debug Spec Preview Panel (CS5-S4) with:
- **Section D:** Generate ChangeRequest JSON from form inputs
- **Section E:** Paste/validate ChangeRequest JSON with auto-classification
- **Auto-classifier:** Deterministic SAFE / BREAKING / NEEDS_NEW_VERSION
- **Required Steps checklist** based on classification level

## ChangeRequest JSON Schema
```json
{
  "action": "add" | "remove" | "rename",
  "field_key": "<string, [a-z0-9_]+>",
  "section": "company_totals" | "site_table" | "drilldown" | "card" | "filters_ui" | "meta",
  "reason": "<string, min 8 chars>",
  "version_bump": "none" | "patch" | "minor" | "major"
}
```

## Validation Rules
- action: must be add/remove/rename
- field_key: non-empty, [a-z0-9_]+ only
- section: must be in allowed enum
- reason: >= 8 characters
- version_bump: must be none/patch/minor/major
- Invalid → classification = INVALID with exact error list

## Auto-Classifier Rules
**Canonical keys:** total_bill_value, non_supplier_cost, other_cost, transfer_net_effect, total_cost, total_expense, gross_received, cheque_received, income_from_source, status_value, transfer_sent, transfer_received

### SAFE if:
- action=rename AND field_key is NOT canonical/in-spec (display label/icon/order change only)
- action=add AND field_key already in contract (adjusting UI metadata)
- action=add to card/filters_ui/meta section (UI-only)
- action=remove AND field_key NOT canonical AND NOT in spec

### BREAKING if:
- action=remove AND field_key is canonical (breaks existing contract)
- action=remove AND field_key is in spec
- action=rename AND field_key is canonical/in-spec (identity change)

### NEEDS_NEW_VERSION if:
- action=add AND reason contains formula/compute/redefine keywords
- action=add with version_bump=minor/major
- action=add new KPI to company_totals/site_table NOT in current contract

## Required Steps by Classification
- **SAFE:** Update registry spec → CS5-S6 Shadow Render Diff → CS5-S7 Regression Pack → Keep flags OFF
- **BREAKING:** STOP v1 → v2 plan → New endpoint + flag OFF → Rollback → Parity proofs → Golden dataset diff → Staged rollout
- **NEEDS_NEW_VERSION:** Same as BREAKING + "Backend contract/formula must change"

## Non-Crash Guarantee
- All handlers wrapped in try/catch
- Panel errors → app continues normally
- Debug-only via ?debugSpec=1 URL param

## Files Changed
1. **MODIFIED:** `frontend/src/components/debug/DebugSpecPanel.js`
   - Added: CANONICAL_KEYS, ALLOWED_SECTIONS, ACTIONS, VERSION_BUMPS constants
   - Added: validateChangeRequest(), classifyChangeRequest(), STEPS mapping
   - Added: CR state (crAction, crFieldKey, crSection, crReason, crBump, crGenerated, crPasteText, crPasteResult)
   - Added: handleGenerateCR(), handlePasteCR(), handleCopyJSON() handlers
   - Added: Section D (Generate CR form), Section E (Paste/Classify CR)
   - Added: CRSteps helper component, NEEDS_NEW_VERSION badge style

## Date
2026-02-27
