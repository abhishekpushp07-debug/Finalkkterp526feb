# Nightly CI Pipeline — Instructions

## Overview
The nightly CI pipeline runs automated regression checks to catch filter/report regressions
and performance issues without slowing normal PR builds.

## Pipeline Jobs
| Job | Description | Fail Condition |
|-----|-------------|----------------|
| N1: Build + Lint | Python syntax check + Frontend JSX check | Fatal syntax errors |
| N2: API Smoke | 14 critical endpoints (health, auth, catalogs) | Any endpoint returns non-200 |
| N3: Reports Regression | 26 report tests + canonical check + filter effect | Any report fails or canonical != v2.0.0 |
| N4: Performance Guard | Top 10 slowest endpoints vs baseline | >50% regression from baseline |
| N5: Canonical Gate | `canonical_integrity_gate.py` (44 checks) | Any gate check fails |

## How to Run

### Full Nightly Run
```bash
cd /app && python ci/nightly.py
```

### Quick Smoke Test Only
```bash
python ci/nightly.py --smoke-only
```

### Reports Regression Only
```bash
python ci/nightly.py --reports-only
```

### Update Performance Baseline
```bash
python ci/nightly.py --update-baseline
```

## Output Artifacts
| File | Description |
|------|-------------|
| `/app/ci/nightly_test_report.md` | Human-readable report with all test results |
| `/app/ci/nightly_results.json` | Machine-readable JSON with all results |
| `/app/ci/baseline_performance.json` | Performance baseline for regression detection |

## How to View Results
1. **Markdown Report:** `cat /app/ci/nightly_test_report.md`
2. **JSON Results:** `cat /app/ci/nightly_results.json | python3 -m json.tool`
3. **Quick Status:** `python ci/nightly.py && echo "PASS" || echo "FAIL"`

## Scheduling
- **Cron:** `30 20 * * *` (20:30 UTC = 02:00 IST)
- **GitHub Actions:** See `/app/ci/nightly.yml` for workflow config
- **Manual:** `python ci/nightly.py` from any terminal

## Alerting
Currently, the pipeline exits with code 0 (PASS) or 1 (FAIL).
To add Slack/email alerts, wrap the pipeline call:

```bash
# Example: send Slack alert on failure
python ci/nightly.py || curl -X POST $SLACK_WEBHOOK -d '{"text":"NIGHTLY CI FAILED"}'
```

## Adding New Tests
1. Add endpoint to the appropriate job function in `ci/nightly.py`
2. Run `python ci/nightly.py --update-baseline` to capture new baseline
3. Verify all tests pass

## Maintenance
- **After adding new report endpoints:** Add them to `job_reports_regression()` and `job_smoke()`
- **After significant performance changes:** Run with `--update-baseline` to reset
- **Performance threshold:** Currently 50% delta allowed (configurable via `PERF_ALLOWED_DELTA_PCT`)
