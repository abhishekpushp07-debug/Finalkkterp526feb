# CS5-S6: Shadow Compare — Render Diff Specification

**Stage:** CS5-S6
**Date:** 2026-02-27
**Scope:** Debug-only render plan builder + diff engine for comparing two specs against the same live API response
**Activation:** `?debugSpec=1` URL parameter only

---

## 1. Render Plan Schema

Each node in a render plan represents a single UI render intent:

```json
{
  "field_key":     "string — canonical key from spec.fields[].key",
  "section":       "string — resolved section (company_totals | site_table | ui_only)",
  "group":         "string|null — section.id from spec.sections if matched",
  "label":         "string|null — field.label_en",
  "icon":          "null — reserved for future icon support",
  "order":         "number — field.order (default 9999 if missing)",
  "data_path":     "string|null — e.g. 'company_totals.total_cost' or 'site_table[].total_cost'",
  "drilldown_key": "string|null — field.drilldown_key",
  "click_rule":    "string|null — 'drilldown' if field.clickable, else null",
  "visible":       "boolean — true unless field.visibility === 'hidden'"
}
```

### Plan Construction Rules
1. For each field in `spec.fields`:
   - Resolve `section` from `spec.sections[].field_keys` map → fallback to `company_totals`
   - If `visibility === 'context'` → section = `ui_only`, data_path = null
   - Create **two nodes** per non-ui_only field: one for `company_totals`, one for `site_table`
   - site_table node uses `site_table[].{key}` as data_path

---

## 2. Diff Categories

| Category | Key | Risk Level |
|---|---|---|
| Removed fields | `removed[]` | HIGH if canonical |
| Added fields | `added[]` | LOW |
| Section/group moves | `moved[]` | MEDIUM |
| Order changes | `reordered[]` | MEDIUM |
| Label/icon changes | `labelChanged[]` | LOW |
| Drilldown changes | `drilldownChanged[]` | HIGH if canonical |
| Data path changes | `pathChanged[]` | MEDIUM |

---

## 3. Impact Classification

```
impact = {
  removedCanonical: count of removed nodes where field_key ∈ CANONICAL_KEYS,
  drilldownChanges: count of drilldown changes where field_key ∈ CANONICAL_KEYS,
  moves: count of section/group moves,
  reorders: count of order changes,
  labelOnly: count of label/icon changes,
  pathChanges: count of data_path changes,
  highRisk:  removedCanonical + drilldownChanges,
  medRisk:   moves + reorders + pathChanges,
  lowRisk:   labelOnly
}
```

### CANONICAL_KEYS (frozen set):
```
total_bill_value, non_supplier_cost, other_cost, transfer_net_effect,
total_cost, total_expense, gross_received, cheque_received,
income_from_source, status_value, transfer_sent, transfer_received
```

---

## 4. Diff Rules

1. **Key matching:** Nodes are matched by composite key `${field_key}::${section}`
2. **Removed:** In Plan A but NOT in Plan B
3. **Added:** In Plan B but NOT in Plan A
4. **Moved:** Same key exists in both, but `section` or `group` differs
5. **Reordered:** Same key, same section, but `order` differs
6. **Label changed:** Same key, but `label` or `icon` differs
7. **Drilldown changed:** Same key, but `drilldown_key` or `click_rule` differs
8. **Path changed:** Same key, but `data_path` differs

---

## 5. Same-Data Guarantee

- Both Plan A (effective spec) and Plan B (proposed spec) are built from the same API response
- The `responseIdentity` prop carries `{ version, meta, filters }` from the single fetch
- The panel displays this identity (tenant, version, time_ms, db_queries, filters) to prove no second network call
- `buildRenderPlan()` is a pure function — it reads only the spec shape, not the response data

---

## 6. Sample Output Format

### Safe (Label-Only) Change:
```
HIGH 0 | MED 2 | LOW 6
Plan A: 20 nodes | Plan B: 20 nodes | Spec B: v1.0.1

+Added 0 | -Removed 0 | Moved 0 | Reordered 2 | Label/Icon 6 | Drilldown 0 | Path 0

Safe Changes (Label/Icon only):
  total_bill_value (company_totals): "Bills" → "Total Bills"
  total_bill_value (site_table): "Bills" → "Total Bills"
```

### Breaking Change:
```
HIGH 4 | MED 0 | LOW 0
Plan A: 20 nodes | Plan B: 18 nodes | Spec B: v2.0.0

+Added 0 | -Removed 2 | Moved 0 | Reordered 0 | Label/Icon 0 | Drilldown 2 | Path 0

Removed Fields (2 CANONICAL — BREAKING):
  total_expense (company_totals) [CANONICAL]
  total_expense (site_table) [CANONICAL]
```

---

## 7. Files Touched

| File | Change |
|---|---|
| `frontend/src/components/debug/DebugSpecPanel.js` | Added `buildRenderPlan()`, `diffRenderPlans()`, shadow compare state, handler, section F JSX, `ShadowDiffReport` component |
| `frontend/src/pages/CompanyReportPage.js` | No changes (props already passed from CS5-S4) |
| Backend | No changes |
| Dependencies | No new dependencies |

---

## 8. Activation / Deactivation

- **Activate:** Navigate to `/company-report?debugSpec=1`
- **Deactivate:** Navigate to `/company-report` (no query param)
- **Production impact:** ZERO — component is lazy-loaded, only imported when `?debugSpec=1` is present
