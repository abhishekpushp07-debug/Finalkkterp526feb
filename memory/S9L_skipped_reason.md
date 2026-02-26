# S9L — Pipeline Hint System: Skipped

## Status: NOT IMPLEMENTED (Risk vs Reward Decision)

## Reason
MongoDB query hints (`$hint`) force the query planner to use a specific index,
bypassing the query optimizer's cost-based selection. This carries risks:

1. **Plan regression risk**: A hint that's optimal today may become suboptimal
   after data distribution changes (e.g., new bulk imports, archival)
2. **Maintenance burden**: Hints must be updated when indexes change
3. **Already optimized**: STEP 8 added 65+ compound indexes that cover all
   heavy snapshot and report pipelines. The query planner already selects
   optimal indexes (proven via EXPLAIN in 9H).

## What Was Considered
- Pipeline signature hashing for stable heavy pipelines
- Safe hint system behind `hint_v1` flag (OFF by default)
- EXPLAIN comparison: with hint vs without hint

## Decision
The existing STEP 8 indexes provide sufficient coverage for all snapshot
pipelines (9H proof shows all pipelines complete in < 8ms). Adding hints
would introduce maintenance overhead with negligible performance gain.

## If Needed Later
1. Create `hint_v1` flag (already registered in feature_flags.py)
2. Implement `pipeline_signatures.py` with hash → index mapping
3. Add `.hint()` to the 5 heaviest pipelines identified in 9H
4. EXPLAIN proof: hint ON uses intended index, results unchanged
5. A/B test: hint ON vs OFF for 7 days before promoting

## Pipeline Signature Design (reference)
```python
def pipeline_signature(collection: str, pipeline: list) -> str:
    """Hash of collection + pipeline stages for stable identification."""
    raw = json.dumps({"c": collection, "p": pipeline}, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]
```
