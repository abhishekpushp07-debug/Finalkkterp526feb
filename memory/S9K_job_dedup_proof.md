# S9K — Dedup Proof

## Test: Same params within 5 min TTL
- Job 1 created: job_id=4e16bb53-f18, dedup=False
- Job 2 (same params): dedup=True, returned job_id=4e16bb53-f18
- Match: True

## Conclusion
Dedup works correctly. Same params_hash within TTL returns existing job.