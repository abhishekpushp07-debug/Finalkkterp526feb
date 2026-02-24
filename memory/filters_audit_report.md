# P1-A: FILTER LOGIC AUDIT REPORT
# Date: 2026-02-22
# Status: AUDIT COMPLETE

## Summary
- **Total endpoints audited:** 120+ across 11 report catalogs
- **Issues found:** 0 critical, 3 observations (non-breaking)
- **Canonical KPI logic changed:** NO — ZERO changes to canonical computations

## Catalogs Audited (Count by Group)

| Report Group | Endpoint Count | Filter Count | Date Default | Status |
|---|---|---|---|---|
| simple-reports | 31 | 6 unique | FY (Apr 1 → today) | OK |
| comprehensive | 62 | 4 unique | period-based (fy default) | OK |
| detailed-reports | 13 data + 7 meta | 12 unique | None (user provides) | OK |
| expense-reports | 10 + catalog | 4 unique | profit_engine handles | OK |
| inventory-reports | 10 + catalog | 5 unique | None (current snapshot) | OK |
| fd-bg-reports | 6 + catalog | 4 unique | None | OK |
| roznamcha-reports | 5 + catalog | 4 unique | None | OK |
| site-transfer-reports | 10 + catalog | 4 unique | None | OK |
| p2-reports | 5 + catalog | 3 unique | None | OK |
| salary-ctc-reports | 3 + catalog | 6 unique | FY default | OK |
| wp-reports | 13 + catalog | 3 unique | site_id required | OK |

## Observations (Non-Critical)

### OBS-1: Parameter Naming Convention Varies
- `site_ids` (simple-reports, fd-bg, roznamcha)
- `sites` (detailed, expense, inventory)
- `site_id` (comprehensive, wp, salary-ctc - singular)
- `source_sites`/`dest_sites` (site-transfer)

**Risk:** NONE — each endpoint correctly parses its own param name.
**Action:** Document in contract CSV. No code change needed.

### OBS-2: Date Range Defaults Differ by Catalog
- **simple-reports:** No built-in FY default in most endpoints (except `detailed-analysis` which computes FY)
- **comprehensive:** Uses `get_date_range(period='fy')` — defaults to FY
- **expense-reports:** Passes to profit_engine which handles empty dates
- **inventory-reports/fd-bg/roznamcha:** No date default — returns all-time data
- **wp-reports:** No date default — uses project months

**Risk:** LOW — consistent within each catalog. UI handles FY defaults on frontend.
**Action:** Document in contract. No code change needed.

### OBS-3: Feature Flags Gate Canonical Exclusions
Found in simple-reports:
- `A1_SUPPLIER_DUE_EXCLUDE_TRANSFERS_V2` — excludes site_transfer_bill from supplier dues
- `D1_COMPANY_SUMMARY_EXCLUDE_TRANSFERS_V2` — excludes site_transfer_bill from company summary
- `detailed-analysis` hardcodes `bill_type != site_transfer_bill` (correct canonical behavior)

**Risk:** NONE — feature flags are the correct pattern for gating behavioral changes.
**Action:** Verified flags exist in feature_flags.py. Documented.

## Filter Application Verification

### How Filters Are Applied (By Pattern)

**Pattern 1: parse_multi() → apply_multi()** (simple-reports, inventory-reports)
```python
sites = parse_multi(site_ids)  # "" → [], "a,b" → ["a","b"]
apply_multi(q, "site_id", sites)  # Only adds $in if non-empty
```
Verified: Empty = ALL (no filter applied). Non-empty = exact $in match.

**Pattern 2: _parse() direct** (expense, fd-bg, roznamcha, site-transfer, p2)
```python
sites = _parse(site_ids)
if sites: q["site_id"] = {"$in": sites}
```
Verified: Same behavior as Pattern 1.

**Pattern 3: period → date range** (comprehensive)
```python
start, end = get_date_range(period, from_date, to_date)
```
Verified: `from_date/to_date` override `period`. Default period = 30 days if unrecognized.

**Pattern 4: checked filter** (simple-reports, expense)
```python
apply_checked(q, checked)  # "all" or "" → no filter. "checked"/"unchecked" → exact match
```
Verified: Default behavior = show all (no filter).

**Pattern 5: profit_engine delegation** (expense-reports, company reports)
```python
p = await calculate_profit(cid, site_ids=s, date_from=df, date_to=dt, checked=chk)
```
Verified: profit_engine handles None gracefully (uses all data).

### Canonical Exclusions Verified
1. **site_transfer_bill exclusion:** Applied in `detailed-analysis`, `d1_company_money_summary`, `d2_gross_profit` (via profit_engine), `d3_net_profit` (via profit_engine)
2. **profit_engine canonical:** v2.0.0 — correctly uses oracle.py for overhead/interest/depreciation
3. **checked_status:** Applied only where relevant (bills, payments — not challans/receipts where checking may not apply)

## Conclusion
- **All 120+ report endpoints apply filters correctly and consistently within their catalog group**
- **No canonical KPI logic was changed**
- **No filter logic bugs were found**
- **The contract CSV (`reports_filter_contract.csv`) fully documents every endpoint's filter behavior**
- **3 observations documented — all are by-design naming conventions, not bugs**

## Statement
> "No canonical KPI logic changed. All filter application verified correct. 0 breaking issues found."
