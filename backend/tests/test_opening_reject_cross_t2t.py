"""T2T cross test (Phase 3 openings Rejected rule, ST7301, NEW masters 'TEST T2T ...'; ~1.5 min, two 31 s Checking rounds).
Faces not in iter396: party Dr opening rejected -> new opening for same party allowed (old one then cannot be re-posted);
bank opening rejected -> bank book 0, Edit -> new amount; supplier_tax opening leaves supplier settlement withheld; loan interest
credit opening pulled; FD opening with a BG waits; a 2nd Opinion (flagged) opening still counts (bank book / supplier position)."""
import time
import uuid
from datetime import date, timedelta

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY
from test_rejected_openings_iter396 import call, ok, one, verify

API = f"{BASE_URL}/api"
TAG = f"T2T{uuid.uuid4().hex[:5].upper()}"
LATER = (date.fromisoformat(TODAY) + timedelta(days=365)).isoformat()


def opening(owner, kind, entity, amount, post=True, direction="credit", **extra):
    body = {"kind": kind, "entity_id": entity, "effective_date": TODAY, "amount": amount, "direction": direction,
            "reference": f"TEST {TAG} {kind}", "notes": f"TEST {TAG}", **extra}
    entry = ok(call(owner.post, f"{API}/opening-balances", json=body, headers={"Idempotency-Key": str(uuid.uuid4())}))["entry"]
    if post:
        entry = ok(call(owner.post, f"{API}/opening-balances/{entry['id']}/post", json={"confirmed": True}))["entry"]
    return entry


def edit(owner, entry, amount, direction="credit", **extra):
    body = {"site_id": entry.get("site_id"), "effective_date": entry["effective_date"], "amount": amount, "direction": direction,
            "reference": f"TEST {TAG} fixed", "notes": f"TEST {TAG}", "component": entry.get("component", "other"),
            "retention_basis": entry.get("retention_basis", "earned"), "unit": entry.get("unit"),
            "correction_reason": f"TEST {TAG} correct the figure", **extra}
    return call(owner.put, f"{API}/opening-balances/{entry['id']}", json=body)


def party(owner, kind, site, name):
    body = {"party_type": kind, "name": f"TEST {TAG} {name}", "phone": f"9{uuid.uuid4().int % 10**9:09d}", "assigned_site_id": site}
    r = ok(call(owner.post, f"{API}/parties", json=body))
    return r.get("party") or r


def bank(owner, name):
    return ok(call(owner.post, f"{API}/bank-accounts", json={"bank_name": f"TEST {TAG} {name}", "account_name": f"TEST {TAG}",
        "ifsc_code": "SBIN0001700", "account_no": f"77{uuid.uuid4().int % 10**9:09d}", "branch": "HQ", "opening_balance": 0}))["account"]


def closing(owner, bank_id):
    banks = ok(call(owner.get, f"{API}/reports/bank-book", params={"bank_account_id": bank_id, "from_date": TODAY, "to_date": TODAY}))["banks"]
    return abs(float(banks[0].get("closing_balance") or 0)) if banks else 0.0


def supplier_pos(owner, pid):
    return ok(call(owner.get, f"{API}/supplier-settlements/{pid}"))


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    sites = ok(call(owner.get, f"{API}/sites"))
    sites = {s["name"]: s["id"] for s in (sites.get("sites", sites) if isinstance(sites, dict) else sites)}
    site = sites["S1 Site"]
    fx = {"owner": owner, "first": first, "second": second, "site": site, "o": {}}
    o = fx["o"]
    fx["bankA"], fx["bankB"] = bank(owner, "BankA"), bank(owner, "BankB")
    fx["p1"], fx["p2"], fx["p3"] = (party(owner, "supplier", site, n) for n in ("DrParty", "FlagParty", "TaxSupplier"))
    lender = party(owner, "lender", site, "Lender")
    fx["loan"] = ok(call(owner.post, f"{API}/loans-v2", json={"lender_type": "PARTY", "lender_party_id": lender["id"], "loan_name": f"TEST {TAG} Loan",
        "start_date": TODAY, "principal_amount": 1000, "principal_basis": "drawdowns", "interest_rate": 0, "interest_frequency": "MONTHLY",
        "repayment_type": "INTEREST_ONLY", "day_count_convention": "ACTUAL/365", "tenure_months": 12, "site_id": site}))["loan"]
    fx["fd"] = ok(call(owner.post, f"{API}/fd-bg/fd", json={"site_id": site, "bank_account_id": fx["bankB"]["id"], "fd_number": f"TEST{TAG}FD",
        "principal_amount": 400, "start_date": TODAY, "maturity_date": LATER, "funding_basis": "record_only"}))["fd"]
    o["bankA"] = opening(owner, "bank", fx["bankA"]["id"], 1000)
    o["bankB"] = opening(owner, "bank", fx["bankB"]["id"], 2000)
    o["p1"] = opening(owner, "party", fx["p1"]["id"], 800, direction="debit", site_id=site)
    o["p2"] = opening(owner, "party", fx["p2"]["id"], 300, site_id=site)
    o["tax"] = opening(owner, "supplier_tax", fx["p3"]["id"], 120, site_id=site, component="tds")
    o["icredit"] = opening(owner, "loan_interest_credit", fx["loan"]["id"], 90)
    o["fd"] = opening(owner, "fd", fx["fd"]["id"], 400)
    fx["answers"] = {}
    sid = str(uuid.uuid4())
    for entry in o.values():
        ok(call(first.post, f"{API}/checking/opening_balances/{entry['id']}/open", json={"page_session_id": sid}))
    time.sleep(31)
    for key, entry in o.items():
        fx["answers"][(1, key)] = verify(first, "opening_balances", entry["id"], "rejected", f"TEST {TAG} reject round 1")
    # 2nd Opinion still counts (read before the final reject)
    fx["flag_bank_close"] = closing(owner, fx["bankA"]["id"])
    fx["flag_p1"] = supplier_pos(owner, fx["p1"]["id"])
    fx["flag_tax"] = supplier_pos(owner, fx["p3"]["id"])
    fx["flag_status"] = {k: one("opening_balances", e["id"])["checked_status"] for k, e in o.items()}
    # a BG on the FD now stands on the FD opening
    purpose = ok(call(owner.get, f"{API}/fd-bg/purposes"))["purposes"][0]["id"]
    fx["bg"] = call(owner.post, f"{API}/fd-bg/bg", json={"purpose_id": purpose, "site_id": site, "bg_number": f"TEST{TAG}BG", "bank_account_id": fx["bankB"]["id"],
        "beneficiary_name": f"TEST {TAG}", "bg_amount": 300, "issue_date": TODAY, "expiry_date": LATER, "linked_fd_id": fx["fd"]["id"], "lien_amount": 300})
    sid = str(uuid.uuid4())
    for entry in o.values():
        ok(call(second.post, f"{API}/checking/opening_balances/{entry['id']}/open", json={"page_session_id": sid}))
    time.sleep(31)
    for key in ("bankA", "p1", "tax", "icredit", "fd"):
        fx["answers"][(2, key)] = verify(second, "opening_balances", o[key]["id"], "rejected", f"TEST {TAG} reject round 2")
    return fx


def test_first_reject_is_2nd_opinion_and_still_counts(env):
    for key in env["o"]:
        assert env["answers"][(1, key)].status_code == 200, (key, env["answers"][(1, key)].text[:300])
        assert env["flag_status"][key] == "flagged", (key, env["flag_status"][key])
    assert env["flag_bank_close"] == 1000, env["flag_bank_close"]
    assert abs(env["flag_p1"]["party"]["opening_balance"]) == 800, env["flag_p1"]["party"]
    assert env["flag_tax"]["summary"]["withheld"] == 120, env["flag_tax"]["summary"]


def test_flagged_bank_and_party_count_after_other_final_rejects(env):
    owner = env["owner"]
    assert closing(owner, env["bankB"]["id"]) == 2000
    pos = supplier_pos(owner, env["p2"]["id"])
    assert pos["party"]["opening_balance"] == 300 and pos["party"]["opening_balance_type"] == "cr", pos["party"]
    assert one("bank_accounts", env["bankB"]["id"])["opening_balance"] == 2000


def test_fd_with_bg_waits(env):
    assert env["bg"].status_code == 200, env["bg"].text[:300]
    r = env["answers"][(2, "fd")]
    assert r.status_code == 409 and "Final Reject tab tak ruka" in r.text and "BG" in r.text, r.text[:300]
    assert one("opening_balances", env["o"]["fd"]["id"])["checked_status"] == "flagged"
    assert one("fd_master", env["fd"]["id"])["funding_basis"] == "opening_balance"


def test_final_rejects_withdrawn(env):
    o = env["o"]
    for key in ("bankA", "p1", "tax", "icredit"):
        assert env["answers"][(2, key)].status_code == 200, (key, env["answers"][(2, key)].text[:300])
        entry = one("opening_balances", o[key]["id"])
        assert entry["checked_status"] == "rejected" and entry.get("withdrawn_at"), (key, entry)
    owner = env["owner"]
    assert closing(owner, env["bankA"]["id"]) == 0
    b = one("bank_accounts", env["bankA"]["id"])
    assert b["opening_balance"] == 0 and not b.get("source_opening_balance_id")
    p1 = one("parties", env["p1"]["id"])
    assert p1["opening_balance"] == 0 and not p1.get("opening_events")
    assert supplier_pos(owner, env["p1"]["id"])["party"]["opening_balance"] == 0
    tax = supplier_pos(owner, env["p3"]["id"])
    assert tax["summary"]["withheld"] == 0 and tax["summary"]["opening"] == 0, tax["summary"]
    assert not any(b.get("source_opening_balance_id") == o["tax"]["id"] for b in tax.get("bills", []))
    loan = one("loans_v2", env["loan"]["id"])
    assert not any(i.get("source_id") == o["icredit"]["id"] for i in loan.get("interest_openings", []) or []), loan.get("interest_openings")


def test_refusals_and_position(env):
    owner, o = env["owner"], env["o"]
    r = call(owner.post, f"{API}/opening-balances/{o['bankA']['id']}/verify", json={})
    assert r.status_code == 409 and "Edit" in r.text, r.text[:300]
    r = call(owner.post, f"{API}/opening-balances/{o['bankB']['id']}/verify", json={})
    assert r.status_code == 409 and "2nd Opinion" in r.text, r.text[:300]
    r = call(owner.post, f"{API}/opening-balances/{o['tax']['id']}/settlements",
             json={"action": "remit", "amount": 10, "date": TODAY, "bank_account_id": env["bankB"]["id"], "reference": "TEST remit", "reason": "TEST remit try"})
    assert r.status_code == 409 and ("Edit" in r.text or "Rejected" in r.text), r.text[:300]
    pos = ok(call(owner.get, f"{API}/opening-balances/{o['tax']['id']}/position"))
    assert pos.get("effective") is False and pos["remaining"] == 0, pos


def test_new_opening_for_rejected_party_allowed_old_cannot_repost(env):
    owner, o = env["owner"], env["o"]
    new = opening(owner, "party", env["p1"]["id"], 650, direction="debit", site_id=env["site"])
    env["o_new_p1"] = new
    p1 = one("parties", env["p1"]["id"])
    assert p1["opening_balance"] == 650 and p1["source_opening_balance_id"] == new["id"]
    r = edit(owner, o["p1"], 800, direction="debit")
    assert r.status_code == 409, r.text[:300]
    assert one("parties", env["p1"]["id"])["opening_balance"] == 650


def test_edit_reposts_bank_and_tax(env):
    owner, o = env["owner"], env["o"]
    got = ok(edit(owner, o["bankA"], 1500))["entry"]
    assert got["checked_status"] == "unchecked" and not got.get("withdrawn_at") and got["amount"] == 1500
    assert closing(owner, env["bankA"]["id"]) == 1500
    r = edit(owner, o["bankA"], 1600, effective_date=(date.fromisoformat(TODAY) - timedelta(days=1)).isoformat())
    assert r.status_code in (400, 409), r.text[:300]
    got = ok(edit(owner, o["tax"], 140))["entry"]
    assert got["checked_status"] == "unchecked"
    assert supplier_pos(owner, env["p3"]["id"])["summary"]["withheld"] == 140
    got = ok(edit(owner, o["icredit"], 95))["entry"]
    loan = one("loans_v2", env["loan"]["id"])
    assert any(i.get("source_id") == o["icredit"]["id"] for i in loan.get("interest_openings", []) or []), loan.get("interest_openings")


def test_second_checker_closes_waiting_ones(env):
    for key in ("fd", "bankB", "p2"):
        r = verify(env["second"], "opening_balances", env["o"][key]["id"], "checked", f"TEST {TAG} approve after test")
        assert r.status_code == 200, (key, r.text[:300])
