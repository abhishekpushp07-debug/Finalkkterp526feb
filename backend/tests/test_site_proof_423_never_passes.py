"""Site status proof: reports that answer 423 (or anything but 200) can never prove Before = After."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import site_inactive_proof as proof  # noqa: E402


def test_two_locked_snapshots_do_not_pass():
    snap = {"reports": {label: {"status": 423, "body": None} for label, _, _ in proof.REPORTS}, "ledger": []}
    assert len(proof.unread(snap)) == len(proof.REPORTS)
    assert proof.build_proof(snap, snap, "site")["equal"] is False
