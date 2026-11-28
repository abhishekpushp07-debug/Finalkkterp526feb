#!/bin/bash
cd /app/backend
python -m pytest tests/test_photo_archive_iter305.py -x -q -p no:cacheprovider > /app/test_reports/pocket14/own_run6_recorded.log 2>&1
echo "recorded exit $?" >> /app/test_reports/pocket14/own_run6_recorded.log
python -m pytest tests/test_photo_archive_break_iter300.py -q -p no:cacheprovider > /app/test_reports/pocket14/own_run6_break.log 2>&1
echo "break exit $?" >> /app/test_reports/pocket14/own_run6_break.log
python tests/tools/p14_storage_check.py > /app/test_reports/pocket14/storage_check_2.log 2>&1
echo done >> /app/test_reports/pocket14/storage_check_2.log
