# S10A — Filters Normalization Rules

## Rules
1. **company_id**: Always from authenticated user's JWT. Never from query params.
2. **site_id**: Optional. Pass null for all-sites aggregate.
3. **from/to dates**: Default to current FY (April 1 - today). Format: `YYYY-MM-DD`.
4. **party_type**: Optional. Values: `supplier`, `customer`, `contractor`, `sub_contractor`.
5. **q**: Optional search. Trimmed, lowercased. Empty string → null.

## Normalization Process
```python
normalized = {
    "company_id": user.company_id,       # from JWT, not query
    "site_id": site_id or None,          # null if empty
    "from": from_date or fy_start,       # default current FY start
    "to": to_date or today,              # default today
    "party_type": party_type or None,    # null if empty
    "q": q.strip().lower() or None,      # trimmed + lowered, null if empty
}
```

## Hash Computation
```python
filters_hash = sha256(json.dumps(normalized, sort_keys=True)).hexdigest()[:16]
```

## Guarantees
- Same inputs → same `filters_hash` (deterministic)
- `filters_hash` echoed in ALL responses (summary, section, export)
- Both erp-api and app-api produce identical `filters_hash` for same inputs
