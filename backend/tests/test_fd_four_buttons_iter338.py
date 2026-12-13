"""FD four buttons (2026-11-30): a record-only FD is counted, its money is not added, same as the FD screen's "Total Principal". Read only."""
from supplier_settlement import money
from tests import test_fd_bg_card_blocks_iter291 as base

st = base.st   # ST7301 owner, in-process


def summary(st):
    r = st["call"]("GET", "/fd-bg/intent-summary")
    assert r.status_code == 200, r.text
    return r.json()


def running_fds(st):
    r = st["call"]("GET", "/fd-bg/fd", params={"status": "ACTIVE"})
    assert r.status_code == 200, r.text
    return r.json()["fds"]


def total_principal(fds):
    """FDPage.js "Total Principal": running FDs that are not record-only, remaining (else principal)."""
    return money(sum(f["principal_remaining"] if f.get("principal_remaining") is not None else f.get("principal_amount") or 0
                     for f in fds if f.get("funding_basis") != "record_only" and f.get("checked_status") != "rejected"))   # Rejected: listed, never counted


def test_fd_buttons_add_up_to_the_fd_screen_total_principal(st):
    s, fds = summary(st), running_fds(st)
    assert any(f.get("funding_basis") == "record_only" for f in fds), "ST7301 keeps running record-only FDs"
    assert s["running_fd"]["amount"] == total_principal(fds)
    assert money(s["ongoing_fd"]["amount"] + s["fd_to_be_broken"]["amount"]) == s["running_fd"]["amount"]
    for key, marked in (("ongoing_fd", False), ("fd_to_be_broken", True)):
        picked = [f for f in fds if (f.get("break_intent") == "to_be_broken") == marked and f.get("checked_status") != "rejected"]
        assert s[key]["count"] == len(picked)   # every running FD still counted, record-only too
        assert s[key]["amount"] == total_principal(picked)
        assert s[key]["record_only"] == len([f for f in picked if f.get("funding_basis") == "record_only"])


def test_bg_buttons_unchanged(st):
    s = summary(st)
    bgs = st["call"]("GET", "/fd-bg/bg", params={"status": "ACTIVE"}).json()["bgs"]
    for key, marked in (("ongoing_bg", False), ("bg_to_be_broken", True)):
        picked = [b for b in bgs if (b.get("break_intent") == "to_be_broken") == marked and b.get("checked_status") != "rejected"]
        assert s[key] == {"count": len(picked), "amount": money(sum(b.get("bg_amount") or 0 for b in picked))}
