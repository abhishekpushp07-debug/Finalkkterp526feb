# S9K — Job Worker Design

## Architecture
- Jobs created via `create_job()` → stored in `report_jobs_v1` collection
- Worker calls `run_job(job_id, executor_fn)` with timeout
- Executor is a pluggable async function that does the heavy work
- Rate-limited: max 2 concurrent jobs, 120s timeout per job

## Safety
- Feature flag gated (report_job_v1)
- Dedup prevents duplicate computation (5 min TTL)
- Timeout kills runaway jobs
- Errors captured in job doc (no silent failures)
- Low priority: jobs run in background, ERP endpoints unaffected

## API Endpoints
```
POST /api/admin/jobs/create  — Create sample job
GET  /api/admin/jobs/list    — List recent jobs
```