#!/bin/bash
cd /app/backend
python -m pytest tests/test_site_inactive_proof_iter302.py tests/test_site_inactive_break_iter297.py tests/test_photo_shelf_iter303.py tests/test_photo_shelf_break_iter298.py tests/test_site_photo_purge_iter304.py tests/test_site_photo_purge_break_iter299.py tests/test_morning_mail_iter277.py -q -p no:cacheprovider > /app/test_reports/pocket14/own_run7_regression.log 2>&1
echo "regression exit $?" >> /app/test_reports/pocket14/own_run7_regression.log
