# S9N — Backup/Restore Playbook

## Backup Strategy

### Daily Backup (recommended)
```bash
mongodump --uri="$MONGO_URL" --db=test_database --out=/app/backups/local/$(date +%Y%m%d)
```

### Pre-Deploy Backup
```bash
mongodump --uri="$MONGO_URL" --db=test_database --out=/app/backups/local/pre_deploy
```

## Restore Procedure

### Full Restore (destructive)
```bash
mongorestore --uri="$MONGO_URL" --db=test_database --dir=/app/backups/local/<date>/test_database --drop
```

### Sandbox Restore (safe verification)
```bash
mongorestore --uri="$MONGO_URL" --db=test_database_sandbox --dir=/app/backups/local/<date>/test_database --drop
# Verify counts, then drop sandbox:
mongo --eval "db.dropDatabase()" test_database_sandbox
```

## Verification Checklist
- [ ] Collection count matches pre-backup
- [ ] Sample document checksums match
- [ ] API endpoints return 200 after restore
- [ ] Stage-6 regression passes

## Schedule
- Daily: automated backup at 2:00 AM IST
- Pre-deploy: manual backup before each deploy
- Retention: keep 7 daily + 4 weekly + 3 monthly backups