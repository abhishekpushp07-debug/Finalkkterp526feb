"""Step 8: the 'Pehle = Baad' proof must FAIL when one number moves or a report is unread, and pass only when all match."""
import copy, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import site_inactive_proof as proof

SITE = "site-1"


def snap(total=100.0, status=200):
    reports = {label: {"status": 200, "body": {"summary": {"total": 5.0}}} for label, *_ in proof.REPORTS}
    reports["Current Status"] = {"status": status, "body": {"company_totals": {"total_cost": total}, "site_table": [{"site_id": SITE, "total_cost": total}]}}
    return {"reports": reports, "ledger": [{"key": "bills", "label": "Bills", "count": 3, "amount": 300.0, "fingerprint": "abc"}]}


def test_same_numbers_pass():
    result = proof.build_proof(snap(), snap(), SITE)
    assert result["equal"] is True and result["numbers_checked"] > 0, result


def test_one_moved_number_fails():
    after = snap(total=100.01)
    result = proof.build_proof(snap(), after, SITE)
    assert result["equal"] is False and result["difference_count"] == 2, result


def test_moved_ledger_fingerprint_fails():
    after = copy.deepcopy(snap()); after["ledger"][0]["fingerprint"] = "changed"
    assert proof.build_proof(snap(), after, SITE)["equal"] is False


def test_two_locked_replies_do_not_pass():
    assert proof.build_proof(snap(status=423), snap(status=423), SITE)["equal"] is False


def test_unread_report_is_reported():
    locked = snap(status=423)
    assert "Current Status" in proof.unread(locked)
