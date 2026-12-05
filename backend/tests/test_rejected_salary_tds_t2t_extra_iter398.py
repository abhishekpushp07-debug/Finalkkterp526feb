"""Iter 398 T2T extra: Edit of a Rejected deposit whose OLD bank+reference was reused elsewhere, made with a NEW reference
(lines are free). Also a revived deposit can be Rejected again (full cycle) and revived again."""
import pytest

import test_rejected_salary_tds_t2t_iter398 as base
from test_rejected_salary_tds_t2t_iter398 import S, TAG, api, deposit, doc, edit, line, ok, register, review, slip
from auth_session_helper import login_session


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    S["bank"] = ok(api(owner, "GET", "/bank-accounts", params={"limit": 200}))["accounts"][0]["id"]
    slips = {k: slip(owner, k, v) for k, v in (("K", 210), ("L", 220))}
    assert all(r.status_code == 200 for r in review(first, "salary_slips", list(slips.values()), "checked", "xslips").values())
    ref = f"TEST-{TAG}-DK"
    dk = deposit(owner, slips["K"], ref)
    for who, label in ((first, "xf1"), (second, "xs1")):
        r = review(who, "salary_tds_deposits", [dk["id"]], "rejected", label)[dk["id"]]
        assert r.status_code == 200, r.text[:300]
    assert doc(dk["id"])["checked_status"] == "rejected"
    dl = deposit(owner, slips["L"], ref)   # D-K's old bank+reference reused by another live deposit
    yield {"owner": owner, "first": first, "second": second, "slips": slips, "dk": dk, "dl": dl, "ref": ref}
    for staff_id in base.MADE:
        api(owner, "PUT", f"/salary-v2/staff/{staff_id}", json={"status": "inactive"})


def test_edit_with_new_reference_when_old_reference_reused(env):
    owner, dk = env["owner"], env["dk"]
    same = edit(owner, dk["id"], env["ref"])
    print("edit same ref", same.status_code, same.text[:300])
    assert same.status_code == 409
    new = edit(owner, dk["id"], f"TEST-{TAG}-DK2")
    print("edit NEW ref", new.status_code, new.text[:300])
    assert new.status_code == 200, "Rejected deposit cannot be revived with a NEW reference because its OLD reference is reused elsewhere"


def test_revived_deposit_rejected_again_and_revived(env):
    owner, first, second, dk, slips = env["owner"], env["first"], env["second"], env["dk"], env["slips"]
    if doc(dk["id"])["checked_status"] == "rejected":
        pytest.skip("not revived in previous test")
    for who, label in ((first, "xf2"), (second, "xs2")):
        r = review(who, "salary_tds_deposits", [dk["id"]], "rejected", label)[dk["id"]]
        assert r.status_code == 200, r.text[:300]
    x = doc(dk["id"])
    assert (x["checked_status"], x["active"], x.get("reject_withdrawn")) == ("rejected", False, True)
    assert line(register(owner), slips["K"])["deposited"] == 0
    ok(edit(owner, dk["id"], f"TEST-{TAG}-DK3"))
    x = doc(dk["id"])
    assert (x["checked_status"], x["active"]) == ("unchecked", True)
    assert line(register(owner), slips["K"])["deposited"] == 210
