"""Lean audit Phase 2 pocket E (2026-12-06): files, backups, schedules (read-only guards; the backup recovery test only stamps
last_check, like the Owner's button).
- Entry photos / Drive: bytes = stored sha256; a file opens only inside the person's rule; other company 404; no sign-in 401.
- Salary payment photos follow the Salary payments wall (whole parent slip inside the person's sites): FIXED 2026-12-06.
- Backups: health protected, newest nightly ready + verified off-server, holds every list, recovery test passes, 30-day keep.
- Schedules: crons.yml contract, secret checked first, 401 without it, no failed night run."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "lean"))


def test_salary_payment_photos_follow_the_salary_wall():
    import salary_photos
    assert salary_photos.main(["FU1750", "JO2026"]) == 0


def test_files_open_only_inside_the_rule_and_bytes_match():
    import files_audit
    assert files_audit.main(["ST7301", "WA2606"]) == 0


def test_backups_are_whole_and_reopen():
    import backup_audit
    assert backup_audit.main(["ST7301", "FU1750"]) == 0


def test_schedules_keep_the_contract():
    import schedule_audit
    assert schedule_audit.main() == 0
