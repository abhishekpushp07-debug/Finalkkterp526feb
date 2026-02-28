# CS6-S1: How to Evolve v2 Safely — Versioning Rules

**Stage:** CS6-S1
**Date:** 2026-02-28
**Purpose:** Governance document for safe v2 evolution without touching v1

---

## Core Principle
v1 is FROZEN FOREVER. All future formula/meaning changes go through v2+.

---

## Evolution Rules

### 1. Additive-Only Changes (No Version Bump)
- Adding new fields to v2 spec
- Adding new sections to v2 spec
- Adding new drilldown_fields
- Changing labels, icons, order, group (UI-only)

**Proof Required:** Flag OFF test + regression pass

### 2. Formula Changes (Requires CS6-S3+ Stage)
- Any new computation logic
- Any new DB queries
- Any change to how totals are computed

**Proof Required:**
1. Flag OFF by default
2. Parity proof against v1 (where applicable)
3. Golden dataset diff
4. Staged rollout (DISABLED → SHADOW → CANARY → ENABLED)
5. Rollback path documented

### 3. Breaking Changes (Requires New Version)
- Removing a canonical field
- Changing drilldown_key semantics
- Changing data_path for existing fields
- Changing response schema shape

**Proof Required:**
1. All proofs from #2
2. Deprecation cycle: hidden in v2 → removed in v3
3. Client migration plan
4. Change Request JSON (CS5-S5 format)

### 4. Hard Blocked (NEVER)
- Exposing tenant identifiers
- Including DB collection names
- Enabling public caching
- Modifying v1 endpoints

---

## Staged Rollout Process

```
DISABLED → SHADOW → CANARY → ENABLED
    ↓          ↓         ↓         ↓
  Default   Both run   New for   Fully
  state     log diff   test      live
```

At each stage:
- DISABLED: No load, no behavior change
- SHADOW: Run both v1+v2, log diff, return v1 (safe)
- CANARY: Return v2 for test users only
- ENABLED: Return v2 for all

---

## Rollback Procedure

### 1-Step Rollback
```python
# In feature_flags.py:
"FF_DASH_CURRENT_STATUS_V2": ("DISABLED", ...)
```

### Full Revert
```bash
# Remove v2 endpoints from dashboard_widgets.py
# Remove flags from feature_flags.py
# Restart backend
```

---

## Parity Proof Template (for CS6-S3+)

When v2 starts computing real data:
```
1. Call v1: GET /api/dashboard/company-report/summary_v1
2. Call v2: GET /api/dashboard/company-report/current_status_v2
3. Compare: company_totals keys, values, rounding
4. Compare: site_table length, per-site values
5. Document any intentional differences
6. PASS only if all canonical fields match OR differences are documented
```

---

## Golden Diff Template (for CS6-S3+)

```
1. Seed golden dataset (idempotent)
2. Run v1 → capture response
3. Run v2 → capture response
4. Diff: field-by-field comparison
5. PASS if all fields within tolerance (0.01)
```
