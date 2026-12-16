"""Phase 2 (Owner 2026-12-16): the phone form's entry-day box, the Jaanch words for a day before the window, and Checking's "N din baad likhi"."""
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import entry_window as W  # noqa: E402
import late_entry as L  # noqa: E402
from entry_days import day_box, refused, with_days  # noqa: E402

STAFF = {"id": "u1", "is_owner": False}
OWNER = {"id": "u0", "is_owner": True}
FIELDS = [{"key": "challan_date", "kind": "date"}, {"key": "site_id", "kind": "list"}]


def day(n: int) -> str:
    return (W.today() - timedelta(days=n)).isoformat()


def test_form_box_carries_days_only_on_the_entry_day() -> None:
    out = with_days(STAFF, "/api/challans", FIELDS)
    assert out[0]["days"]["earliest"] == day(3) and [c["day"] for c in out[0]["days"]["chips"]] == [day(0), day(1), day(2), day(3)]
    assert "days" not in out[1] and "days" not in FIELDS[0]   # the form's own boxes are never changed
    assert with_days(OWNER, "/api/challans", FIELDS)[0]["days"]["earliest"] is None
    assert with_days(STAFF, "/api/bank-accounts", FIELDS) == FIELDS
    assert day_box(STAFF)["outside"].startswith("Sirf aaj aur pichhle 3 din")


def test_jaanch_words_for_an_old_day() -> None:
    assert refused(STAFF, "/api/challans", {"challan_date": day(4)}) and not refused(STAFF, "/api/challans", {"challan_date": day(3)})
    assert not refused(OWNER, "/api/challans", {"challan_date": day(300)})
    assert not refused(STAFF, "/api/challans", {"challan_date": (W.today() + timedelta(days=2)).isoformat()})   # future: its own rule


def test_late_tag() -> None:
    late = {"_module": "challans", "challan_date": "2026-12-14", "created_at": "2026-12-16T05:12:40+00:00"}
    same = {"_module": "challans", "challan_date": "2026-12-16", "created_at": "2026-12-15T20:00:00+00:00"}   # 1:30 am IST on the 16th
    slip = {"_module": "salary_slips", "salary_date": "2026-11-30", "created_at": "2026-12-05T05:00:00+00:00"}
    L.mark_late([late, same, slip])
    assert late["late_days"] == 2 and L.late_tag(late) == {"days": 2, "text": "2 din baad likhi", "written_at": late["created_at"]}
    assert "late_days" not in same and "late_days" not in slip and L.late_tag(same) is None
    assert L.late_days({"_module": "bills", "bill_date": "bad", "created_at": "x"}) == 0
