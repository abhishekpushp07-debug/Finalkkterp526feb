# S10A — Filter Contract (Complete)

---

## Supported Filters

| Filter | Query Param | Type | Required | Default | Notes |
|--------|-------------|------|----------|---------|-------|
| Date From | `from` | string (YYYY-MM-DD) | No | Current FY start (Apr 1) | Inclusive |
| Date To | `to` | string (YYYY-MM-DD) | No | Today (IST) | Inclusive |
| Site | `site_id` | UUID string | No | null (all sites) | Single-select; multi-select=future |
| Party Type | `party_type` | enum | No | null (all types) | `supplier\|customer\|contractor\|sub_contractor` |
| Search | `q` | string | No | null | Free text, trimmed+lowered |
| Company | (from JWT) | UUID | Yes (auto) | — | Never from query param |

## Normalization Rules

### Step 1: Extract from JWT
```
company_id = user["company_id"]  # ALWAYS from token, NEVER from query
```

### Step 2: Default date range
```python
if not from_date or not to_date:
    now = datetime.now(IST)
    fy_start = f"{now.year}-04-01" if now.month >= 4 else f"{now.year-1}-04-01"
    from_date = from_date or fy_start
    to_date = to_date or now.strftime("%Y-%m-%d")
```

### Step 3: Normalize empty → null
```python
site_id = site_id or None
party_type = party_type or None
q = (q or "").strip().lower() or None
```

### Step 4: Construct normalized dict (sorted keys)
```python
normalized = {
    "company_id": company_id,
    "from": from_date,
    "party_type": party_type,
    "q": q,
    "site_id": site_id,
    "to": to_date,
}
```

### Step 5: Compute filters_hash
```python
filters_hash = sha256(json.dumps(normalized, sort_keys=True)).hexdigest()[:16]
```

## filters_hash Rules

| Input Change | Hash Changes? |
|---|---|
| Different company_id | Yes |
| Different date range | Yes |
| Different site_id | Yes |
| Different party_type | Yes |
| Different search q | Yes |
| Whitespace in q | No (trimmed+lowered) |
| Empty string vs null | No (both → null) |
| Param order in URL | No (sorted keys) |

## Echoing
- `filters` and `filters_hash` are echoed in EVERY response (summary, section, export)
- Client can compare filters_hash to verify request/response alignment
- Same filters_hash across erp-api and app-api guarantees parity

## Future Extensions (not yet implemented)
- `site_ids` (multi-select): comma-separated UUIDs → sorted array
- `vendor_id`: specific party filter
- `item_id`: specific item filter
- `project_id`: project-level scoping
