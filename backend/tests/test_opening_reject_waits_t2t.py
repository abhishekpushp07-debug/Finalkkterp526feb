"""T2T cross test 2 (Phase 3 openings, ST7301, NEW 'TEST T2T' masters; ~1.5 min): the final Reject waits ('Final Reject tab tak ruka',
entry stays flagged) when something stands on the opening: supplier retention release, supplier tax remittance, salary arrears payout,
loan drawdown, loan interest payment, govt receipt event. At the end the second checker approves every waiting opening."""
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY
from test_rejected_openings_iter396 import call, ok, one, verify
from test_opening_reject_cross_t2t import TAG, bank, opening, party

API = f"{BASE_URL}/api"


def settle(owner, entry, action, amount, bank_id):
    return call(owner.post, f"{API}/opening-balances/{entry['id']}/settlements", json={"action": action, "amount": amount, "date": TODAY,
        "bank_account_id": bank_id, "reference": f"TEST {TAG} {action}", "reason": f"TEST {TAG} {action} before reject"})


def loan(owner, lender, site, name):
    return ok(call(owner.post, f"{API}/loans-v2", json={"lender_type": "PARTY", "lender_party_id": lender, "loan_name": f"TEST {TAG} {name}",
        "start_date": TODAY, "principal_amount": 2000, "principal_basis": "drawdowns", "interest_rate": 0, "interest_frequency": "MONTHLY",
        "repayment_type": "INTEREST_ONLY", "day_count_convention": "ACTUAL/365", "tenure_months": 12, "site_id": site}))["loan"]


def govt_opening(owner, site_ids):
    """One posted govt opening per site + component: take the first free pair (earlier runs keep theirs)."""
    for sid in site_ids:
        for component in ("retention", "tds", "gst", "other"):
            body = {"kind": "government", "entity_id": sid, "site_id": sid, "effective_date": TODAY, "amount": 150, "direction": "credit",
                    "component": component, "retention_basis": "earned", "reference": f"TEST {TAG} government", "notes": f"TEST {TAG}"}
            r = call(owner.post, f"{API}/opening-balances", json=body, headers={"Idempotency-Key": str(uuid.uuid4())})
            if r.status_code == 409:
                continue
            entry = ok(r)["entry"]
            r = call(owner.post, f"{API}/opening-balances/{entry['id']}/post", json={"confirmed": True})
            if r.status_code == 200:
                return r.json()["entry"]
    pytest.skip("no free site / component for a govt opening")


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    sites = ok(call(owner.get, f"{API}/sites"))
    all_sites = {s["name"]: s["id"] for s in (sites.get("sites", sites) if isinstance(sites, dict) else sites)}
    site = all_sites["S1 Site"]
    o, acts = {}, {}
    b = bank(owner, "PayBank")
    o["bank"] = opening(owner, "bank", b["id"], 5000)
    s1, s2 = party(owner, "supplier", site, "RetSupplier"), party(owner, "supplier", site, "TaxSupplier2")
    lender = party(owner, "lender", site, "Lender2")
    loan1, loan2 = loan(owner, lender["id"], site, "LoanDraw"), loan(owner, lender["id"], site, "LoanPay")
    staff = party(owner, "staff", site, "PayStaff")
    payroll = ok(call(owner.post, f"{API}/salary-v2/staff", json={"name": f"TEST {TAG} Payroll", "phone": f"95{uuid.uuid4().int % 10**8:08d}",
        "designation": "Worker", "joining_date": TODAY, "salary_type": "monthly", "base_salary": 0, "status": "active",
        "site_allocations": [{"site_id": site, "allocation_pct": 100, "effective_from": TODAY}], "masters_party_id": staff["id"]}))["staff"]
    o["retention"] = opening(owner, "supplier_retention", s1["id"], 200, site_id=site)
    o["tax"] = opening(owner, "supplier_tax", s2["id"], 100, site_id=site, component="tds")
    o["arrears"] = opening(owner, "salary_arrears", payroll["id"], 300, site_id=site)
    o["loan"] = opening(owner, "loan", loan1["id"], 1000)
    o["interest"] = opening(owner, "loan_interest_due", loan2["id"], 200)
    o["govt"] = govt_opening(owner, list(all_sites.values()))
    # retention / tax / govt events need a checked opening: check them, record the event, then a reference Edit sends them back to Checking
    sid = str(uuid.uuid4())
    for key in ("retention", "tax", "govt"):
        ok(call(first.post, f"{API}/checking/opening_balances/{o[key]['id']}/open", json={"page_session_id": sid}))
    time.sleep(31)
    pre = {key: verify(first, "opening_balances", o[key]["id"], "checked", f"TEST {TAG} pass first") for key in ("retention", "tax", "govt")}
    acts["retention"] = settle(owner, o["retention"], "release", 50, None)
    acts["tax"] = settle(owner, o["tax"], "remit", 40, b["id"])
    acts["arrears"] = settle(owner, o["arrears"], "pay", 100, b["id"])
    acts["interest"] = settle(owner, o["interest"], "pay", 50, b["id"])
    acts["loan"] = call(owner.post, f"{API}/loans-v2/{loan1['id']}/disbursements", json={"date": TODAY, "amount": 200, "bank_account_id": b["id"],
                                                                                        "reference": f"TEST {TAG} draw", "remarks": f"TEST {TAG}"})
    acts["govt"] = call(owner.post, f"{API}/govt-receipts/{o['govt']['id']}/settlements", json={"date": TODAY, "reason": f"TEST {TAG} collect",
        "reference": f"TEST {TAG} govt", "component": o["govt"]["component"], "kind": "collection", "amount": 50, "bank_account_id": b["id"]})
    edits = {}
    for key in ("retention", "tax", "govt"):
        e = o[key]
        edits[key] = call(owner.put, f"{API}/opening-balances/{e['id']}", json={"site_id": e.get("site_id"), "effective_date": e["effective_date"],
            "amount": e["amount"], "direction": "credit", "component": e.get("component", "other"), "retention_basis": e.get("retention_basis", "earned"),
            "reference": f"TEST {TAG} {key} ref edit", "notes": f"TEST {TAG}", "correction_reason": f"TEST {TAG} reference fix"})
    answers = {}
    for person, round_ in ((first, 1), (second, 2)):
        sid = str(uuid.uuid4())
        for entry in o.values():
            ok(call(person.post, f"{API}/checking/opening_balances/{entry['id']}/open", json={"page_session_id": sid}))
        time.sleep(31)
        for key, entry in o.items():
            if key != "bank":
                answers[(round_, key)] = verify(person, "opening_balances", entry["id"], "rejected", f"TEST {TAG} reject round {round_}")
    return {"owner": owner, "second": second, "o": o, "acts": acts, "answers": answers, "pre": pre, "edits": edits}


@pytest.mark.parametrize("key", ["retention", "tax", "arrears", "loan", "interest", "govt"])
def test_final_reject_waits(env, key):
    act = env["acts"][key]
    assert act.status_code == 200, (key, "setup action", act.status_code, act.text[:300])
    if key in env["pre"]:
        assert env["pre"][key].status_code == 200, env["pre"][key].text[:300]
        assert env["edits"][key].status_code == 200, ("edit after event", env["edits"][key].text[:300])
        assert env["edits"][key].json()["entry"]["checked_status"] == "unchecked", env["edits"][key].json()["entry"]["checked_status"]
    assert env["answers"][(1, key)].status_code == 200, env["answers"][(1, key)].text[:300]
    r = env["answers"][(2, key)]
    assert r.status_code == 409 and "Final Reject tab tak ruka" in r.text, (key, r.status_code, r.text[:300])
    entry = one("opening_balances", env["o"][key]["id"])
    assert entry["checked_status"] == "flagged" and not entry.get("withdrawn_at"), entry["checked_status"]


def test_second_checker_approves_waiting(env):
    for key, entry in env["o"].items():
        if one("opening_balances", entry["id"])["checked_status"] in ("flagged", "unchecked"):
            r = verify(env["second"], "opening_balances", entry["id"], "checked", f"TEST {TAG} approve after test")
            assert r.status_code == 200, (key, r.text[:300])
