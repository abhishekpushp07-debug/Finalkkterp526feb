# S8D — Read Replica Design

## Architecture

```
┌──────────┐       ┌───────────────┐
│  erp-api │──────▶│  PRIMARY DB   │◀── All writes
│ (port 8001)│     │  (MONGO_URL)  │
└──────────┘       └───────┬───────┘
                           │ replication
┌──────────┐       ┌───────▼───────┐
│  app-api │──R──▶ │  REPLICA DB   │◀── HEAVY reads (when flag ON)
│ (port 8002)│     │(READ_REPLICA) │
└──────────┘       └───────────────┘
```

## Configuration

### Environment Variables
- `READ_REPLICA_URL` — MongoDB connection string for read replica (optional)
- If not set, `db_read` falls back to `db` (primary)

### Feature Flag
- `db_replica_reads` — State: **DISABLED** by default
- When ENABLED + READ_REPLICA_URL set: app-api HEAVY GET endpoints can use replica
- When DISABLED: everything uses primary (zero behavior change)

## Implementation

### deps.py
- `db` — always primary (used for all writes and default reads)
- `db_read` — replica if configured, else primary
- `get_read_db()` — checks feature flag, returns appropriate DB

### Usage Pattern
```python
from deps import db, get_read_db

# Write operations — ALWAYS primary
await db.bills.insert_one(...)

# Heavy read operations — can use replica when flag enabled
read_db = get_read_db()
results = await read_db.bills.aggregate([...]).to_list(1000)
```

## Rollback
Set `db_replica_reads` to `DISABLED` — instant rollback, zero code change.
