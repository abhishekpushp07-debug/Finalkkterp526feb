#!/bin/bash
# Phase 2 regression pack (preview only). Output in /app/test_reports/phase2/run_all.log
cd /app
{
echo "== step12"; timeout 300 python3 tests/phase2/step12_save_safety.py | tail -2
sleep 10
echo "== site boundary"; timeout 600 python3 tests/phase2/site_boundary.py | tail -4
sleep 10
echo "== write validation"; timeout 300 python3 tests/phase2/write_validation.py | tail -12
sleep 10
echo "== api sweep"; timeout 900 python3 tests/phase2/api_sweep.py | head -8
echo "== money regression"; cd backend && timeout 1500 python3 -m pytest -q --no-header -p no:cacheprovider tests/test_batch12_finance_reports.py tests/test_batch15_control_reports.py tests/test_step9_phase1_journey.py tests/test_step9_access_tracking.py 2>&1 | tail -3
echo "== done"
} > /app/test_reports/phase2/run_all.log 2>&1
