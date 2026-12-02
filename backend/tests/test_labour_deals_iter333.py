"""Labour Register deals, pockets L1-L6 (owner plan 2026-11-29). Real HTTP, throwaway company ST7301 only.
The site supervisor gets Labour Register rights (then the bill right) for the run and loses them at the end. Entries are cancelled, never deleted;
the TEST installment bills stay (a bill is never deleted)."""
import datetime
import time
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

import pytest
import requests
from auth_session_helper import BASE_URL, login_session

TAG = f"ld{int(time.time()) % 100000}"
API = f"{BASE_URL}/api/labour-register"
NOW = datetime.datetime.now(ZoneInfo("Asia/Kolkata"))
TODAY, DAY, MONTH = NOW.date().isoformat(), (NOW.date() - datetime.timedelta(days=1)).isoformat(), (NOW.date() - datetime.timedelta(days=1)).isoformat()[:7]
LR_KEYS = {"operations.labour_register.view", "operations.labour_register.create", "operations.labour_register.edit"}
MONEY = ("fixed_amount", "billed", "balance", "bills", "compare_attendance", "compare_work", "month_kist")
W = {"entries": []}
# S8 (owner 2026-12-03): Deals are frozen, so this file can no longer make deals / parts / kist. Freeze rules: test_labour_deals_frozen_s8.py
pytestmark = pytest.mark.skip(reason="S8: Labour Register Deals frozen by the owner (2026-12-03)")


def access(owner, uid):
    return owner.get(f"{BASE_URL}/api/access-control/users/{uid}", timeout=60).json()


def give(owner, uid, keys):
    now = access(owner, uid)
    r = owner.put(f"{BASE_URL}/api/access-control/users/{uid}", timeout=60,
                  json={"role_ids": now["role_ids"], "direct_permission_keys": sorted(keys), "expected_revision": now["access_revision"]})
    assert r.status_code == 200, r.text


def together(session, calls):
    def one(body):
        return requests.post(f"{API}/kist-bill", headers=dict(session.headers), json=body, timeout=120)
    with ThreadPoolExecutor(max_workers=len(calls)) as pool:
        return list(pool.map(one, calls))


@pytest.fixture(scope="module")
def w():
    s, sup = login_session("ST7301", "9111107301"), login_session("ST7301", "9111107302")
    me = sup.get(f"{BASE_URL}/api/auth/me").json()
    me = me.get("user") or me
    uid = next(u["id"] for u in s.get(f"{BASE_URL}/api/access-control/users", params={"limit": 100}).json()["users"] if u["phone"] == "9111107302")
    kept = set(access(s, uid)["direct_permission_keys"])
    sites = {x["id"]: x for x in s.get(f"{BASE_URL}/api/sites").json()["sites"] if x.get("status", "active") == "active"}
    site = sites[me["assigned_site_ids"][0]]
    other = next(x for x in sites.values() if x["id"] != site["id"])
    unit = next(u for u in s.get(f"{BASE_URL}/api/masters/units").json()["units"] if u.get("status", "active") == "active")
    cat = s.post(f"{BASE_URL}/api/masters/item-categories", json={"name": f"TEST Deal labour {TAG}", "kind": "service", "unit_ids": [unit["id"]]}).json()["category"]
    item = s.post(f"{BASE_URL}/api/items", json={"name": f"TEST Deal Mistri {TAG}", "category_id": cat["id"]}).json()["item"]
    party = s.post(f"{BASE_URL}/api/parties", json={"name": f"TEST Deal Petidar {TAG}", "party_type": "subcontractor", "item_category_ids": [cat["id"]],
                                                    "opening_balance": 0, "opening_balance_type": "cr"}).json()["party"]
    supplier = s.post(f"{BASE_URL}/api/parties", json={"name": f"TEST Deal Supplier {TAG}", "party_type": "supplier", "item_category_ids": [],
                                                       "opening_balance": 0, "opening_balance_type": "cr"}).json()["party"]
    give(s, uid, kept | LR_KEYS)
    W.update(s=s, sup=sup, uid=uid, kept=kept, site=site, other=other, unit=unit["symbol"], item=item, party=party, supplier=supplier)
    yield W
    for e in W["entries"]:
        s.post(f"{API}/entries/{e}/cancel", json={"reason": f"TEST cleanup {TAG}"})
    give(s, uid, kept)
    assert set(access(s, uid)["direct_permission_keys"]) == kept


def part(name, method, fixed=0, rates=None, **more):
    return {"name": name, "method": method, "fixed_amount": fixed, "rates": rates or [], **more}


def entry(w, **more):
    return {"entry_date": DAY, "site_id": w["site"]["id"], "party_id": w["party"]["id"],
            "attendance": [{"item_id": w["item"]["id"], "day_type": "full", "count": 5, "rate": 800}],
            "work": [{"item_id": w["item"]["id"], "unit": w["unit"], "quantity": 10, "rate": 30}], "remarks": f"TEST {TAG}", **more}


def save(w, session=None, **more):
    r = (session or w["s"]).post(f"{API}/entries", json=entry(w, **more))
    if r.status_code == 200:
        W["entries"].append(r.json()["entry"]["id"])
    return r


def deal_of(w, session=None):
    data = (session or w["s"]).get(f"{API}/deals", params={"site_id": w["site"]["id"], "party_id": w["party"]["id"]}).json()
    return data, (data["deals"] or [None])[0]


def kist(w, amount, part_name="Plinth", **more):
    return {"deal_id": w["deal"]["id"], "part_id": w["parts"][part_name], "amount": amount, "bill_date": TODAY, "gst_percent": 0, **more}


# L1 — the deal and its parts
def test_only_owner_makes_a_deal_one_per_site_and_contractor(w):
    s, sup = w["s"], w["sup"]
    body = {"site_id": w["site"]["id"], "party_id": w["party"]["id"],
            "parts": [part("Plinth", "fixed", 2000), part("Pehli chhat", "attendance", rates=[{"item_id": w["item"]["id"], "rate": 900}]), part("Doosri chhat", "work")]}
    assert sup.post(f"{API}/deals", json=body).status_code == 403                                      # a register user who is not the Owner / Super Admin
    for wrong, code in (({**body, "parts": [part("Plinth", "fixed", 0)]}, 400), ({**body, "parts": [part("A1", "work"), part("a1", "work")]}, 409),
                        ({**body, "parts": [part("A1", "daily")]}, 400), ({**body, "party_id": w["supplier"]["id"]}, 400), ({**body, "parts": []}, 422),
                        ({**body, "parts": [part("A1", "work", rates=[{"item_id": "nope", "rate": 5}])]}, 400)):
        assert s.post(f"{API}/deals", json=wrong).status_code == code, wrong
    assert deal_of(w)[0]["deals"] == []                                                              # nothing was saved by the refused tries
    r = s.post(f"{API}/deals", json=body)
    assert r.status_code == 200, r.text
    deal = r.json()["deal"]
    w["deal"], w["parts"] = deal, {p["name"]: p["id"] for p in deal["parts"]}
    assert [(p["name"], p["method_label"], p["status"], p["locked"]) for p in deal["parts"]] == [
        ("Plinth", "Fixed amount", "open", False), ("Pehli chhat", "Haazri par", "open", False), ("Doosri chhat", "Kaam par", "open", False)]
    plinth = deal["parts"][0]
    assert (plinth["fixed_amount"], plinth["billed"], plinth["balance"], plinth["bills"]) == (2000, 0, 2000, 0)
    assert deal["parts"][1]["rates"] == [{"item_id": w["item"]["id"], "item_name": w["item"]["name"], "rate": 900, "unit": "din"}]
    assert deal["history"][0]["action"] == "Deal bana"
    assert s.post(f"{API}/deals", json=body).status_code == 409                                       # one deal per site + contractor
    data, _ = deal_of(w)
    assert (data["can_manage"], data["sees_money"], len(data["deals"])) == (True, True, 1)


# L2 + L3 — the entry follows its part
def test_entry_follows_the_part_and_no_deal_entry_is_as_before(w):
    s = w["s"]
    plain = save(w).json()["entry"]                                                                   # "Bina deal"
    assert (plain["charge_on"], plain["total_amount"]) == ("attendance", 4000) and not any(k.startswith("deal") or k == "fixed_deal" for k in plain)
    haazri = save(w, deal_part_id=w["parts"]["Pehli chhat"], charge_on="work").json()["entry"]        # the part decides, not the button
    assert (haazri["charge_on"], haazri["total_amount"], haazri["deal_part_name"], haazri["deal_method"], haazri["fixed_deal"]) == ("attendance", 4000, "Pehli chhat", "attendance", False)
    kaam = save(w, deal_part_id=w["parts"]["Doosri chhat"]).json()["entry"]
    assert (kaam["charge_on"], kaam["total_amount"]) == ("work", 300)
    assert save(w, deal_part_id=w["parts"]["Doosri chhat"], work=[]).status_code == 400              # a Kaam part needs a kaam line
    assert save(w, deal_part_id="not-a-part").status_code == 400
    assert save(w, deal_part_id=w["parts"]["Plinth"], site_id=w["other"]["id"]).status_code == 400   # the part belongs to another site's deal
    fixed = save(w, deal_part_id=w["parts"]["Plinth"]).json()["entry"]
    assert (fixed["charge_on"], fixed["total_amount"], fixed["fixed_deal"], fixed["checked_status"]) == ("fixed", 0, True, "unchecked")
    assert (fixed["attendance"][0]["amount"], fixed["work"][0]["amount"]) == (4000, 300)             # the lines keep their rates, for the comparison only
    w.update(plain=plain, haazri=haazri, kaam=kaam, fixed=fixed)
    mine = {"site_ids": w["site"]["id"], "party_id": w["party"]["id"], "status": "active"}
    rows = s.get(f"{API}/entries", params={**mine, "billed": "false"}).json()
    assert {e["id"] for e in rows["entries"]} == {plain["id"], haazri["id"], kaam["id"]}              # a Fixed entry is never "Bill baaki"
    assert s.get(f"{API}/entries", params=mine).json()["totals"] == {"entries": 4, "amount": 8300, "billed": 0, "unbilled": 8300, "cancelled": 0}
    waiting = s.get(f"{BASE_URL}/api/checking/pending", params={"module": "labour_register", "search": fixed["entry_no"]}).json()["entries"]
    assert [(x["id"], x.get("_amount")) for x in waiting if x["id"] == fixed["id"]] == [(fixed["id"], 0)]   # Rs 0, and still goes to Checking
    bill = {"site_id": w["site"]["id"], "party_id": w["party"]["id"], "bill_date": TODAY, "entry_ids": [fixed["id"]]}
    assert s.post(f"{API}/bill", json=bill).status_code == 409                                        # never in a bill made from entries
    assert s.post(f"{API}/bill", json={**bill, "entry_ids": [fixed["id"], haazri["id"]]}).status_code == 409
    assert s.get(f"{API}/entries/{haazri['id']}").json()["entry"].get("bill_id") in (None, "")       # the refused bill claimed nothing


def test_munshi_sees_part_names_not_the_money(w):
    data, deal = deal_of(w, w["sup"])
    assert (data["can_manage"], data["sees_money"]) == (False, False) and "history" not in deal
    assert [(p["name"], p["method"]) for p in deal["parts"]] == [("Plinth", "fixed"), ("Pehli chhat", "attendance"), ("Doosri chhat", "work")]
    assert not any(k in p for p in deal["parts"] for k in MONEY)
    mine = save(w, session=w["sup"], deal_part_id=w["parts"]["Plinth"])                               # he can still fill the Fixed part's entry
    assert mine.status_code == 200 and mine.json()["entry"]["total_amount"] == 0
    w["sup_entry"] = mine.json()["entry"]
    report = w["sup"].get(f"{API}/contractor-report", params={"month": MONTH, "party_id": w["party"]["id"]}).json()["rows"][0]
    assert [p["name"] for p in report["parts"]] == ["Plinth", "Pehli chhat", "Doosri chhat", "Bina deal"]
    assert not any(k in p for p in report["parts"] for k in ("fixed_amount", "balance", "compare_attendance", "compare_work", "month_kist"))
    assert report["parts"][0]["billed"] == 0                                                          # his "bill bana" is of entries only, as before
    for call in (w["sup"].post(f"{API}/deals/{w['deal']['id']}/parts", json=part("Chhajja", "work")),
                 w["sup"].put(f"{API}/deals/{w['deal']['id']}/parts/{w['parts']['Plinth']}", json=part("Plinth", "fixed", 9000, reason="TEST munshi")),
                 w["sup"].post(f"{API}/deals/{w['deal']['id']}/parts/{w['parts']['Plinth']}/status", json={"status": "closed", "reason": "TEST munshi"}),
                 w["sup"].post(f"{API}/kist-bill", json=kist(w, 100))):
        assert call.status_code == 403, call.text


# L4 — "Fixed deal ki kist"
def test_kist_bill_is_a_register_bill_and_never_passes_the_fixed_amount(w):
    s = w["s"]
    for wrong, code in ((kist(w, 2000.01), 409), (kist(w, 100, "Pehli chhat"), 400), (kist(w, 0), 422),
                        (kist(w, 100, bill_date=(NOW.date() + datetime.timedelta(days=1)).isoformat()), 400), ({**kist(w, 100), "part_id": "nope"}, 404)):
        assert s.post(f"{API}/kist-bill", json=wrong).status_code == code, wrong
    assert deal_of(w)[1]["parts"][0]["bills"] == 0
    r = s.post(f"{API}/kist-bill", json=kist(w, 500, gst_percent=18, contractor_bill_no="TEST-K1"))
    assert r.status_code == 200, r.text
    bill = r.json()["bill"]
    w["bill"] = bill
    assert (bill["subtotal"], bill["gst_amount"], bill["grand_total"], bill["checked_status"], bill["source"], bill["bill_type"], bill["is_audit"]) == (
        500, 90, 590, "unchecked", "labour_register", "subcontractor_bill", True)
    assert (bill["deal_part_name"], bill["register_entry_ids"], bill["line_items"][0]["item_name"], bill["kist"]) == (
        "Plinth", [], "Fixed deal ki kist · Plinth", {"fixed_amount": 2000, "billed": 500, "balance": 1500})
    saved = s.get(f"{BASE_URL}/api/bills/{bill['id']}").json()["bill"]
    assert (saved["bill_no"], saved["grand_total"], saved["party_id"], saved["site_id"]) == (bill["bill_no"], 590, w["party"]["id"], w["site"]["id"])
    answers = together(s, [kist(w, 1000), kist(w, 1000)])                                             # 1,500 left: two people ask 1,000 each at once
    codes = sorted(a.status_code for a in answers)
    assert codes[0] == 200 and codes[1] in (409, 423), [(a.status_code, a.text[:160]) for a in answers]
    plinth = deal_of(w)[1]["parts"][0]
    assert (plinth["billed"], plinth["balance"], plinth["bills"], plinth["locked"]) == (1500, 500, 2, True)
    assert s.post(f"{API}/kist-bill", json=kist(w, 500.01)).status_code == 409
    waiting = s.get(f"{BASE_URL}/api/checking/pending", params={"module": "bills", "search": bill["bill_no"]}).json()["entries"]
    assert bill["id"] in [x["id"] for x in waiting]                                                   # the installment bill is in Checking


def test_kist_bill_amount_and_lines_are_locked_but_it_edits_like_a_register_bill(w):
    s, bill = w["s"], s_bill(w)
    body = {k: bill[k] for k in ("bill_date", "bill_type", "site_id", "party_id", "party_type", "subtotal", "gst_percent", "gst_amount", "tax_amount",
                                 "total_amount", "grand_total", "due_date")}
    line = {k: bill["line_items"][0][k] for k in ("item_id", "item_name", "unit", "quantity", "rate", "amount")}
    more = {**line, "rate": 700, "amount": 700}
    r = s.put(f"{BASE_URL}/api/bills/{bill['id']}", json={**body, "line_items": [more], "subtotal": 700, "total_amount": 700, "gst_amount": 126, "tax_amount": 126, "grand_total": 826})
    assert r.status_code == 409 and "Labour Register" in r.text, r.text                               # the amount is the deal's, not the bill form's
    r = s.put(f"{BASE_URL}/api/bills/{bill['id']}", json={**body, "line_items": [line], "withholding_amount": 5, "remarks": f"TEST kist TDS {TAG}"})
    assert r.status_code == 200, r.text                                                               # Individual TDS withheld, like any register bill
    after = s.get(f"{BASE_URL}/api/bills/{bill['id']}").json()["bill"]
    assert (after["grand_total"], after["withholding_amount"], after["deal_part_id"], after["subtotal"]) == (590, 5, w["parts"]["Plinth"], 500)
    assert deal_of(w)[1]["parts"][0]["billed"] == 1500


def s_bill(w):
    return w["s"].get(f"{BASE_URL}/api/bills/{w['bill']['id']}").json()["bill"]


# L5 — changes
def test_change_rules_and_history(w):
    s, deal_id, plinth = w["s"], w["deal"]["id"], w["parts"]["Plinth"]
    url = f"{API}/deals/{deal_id}/parts/{plinth}"
    assert s.put(url, json=part("Plinth", "fixed", 3000)).status_code == 400                          # every change needs its reason
    assert s.put(url, json=part("Plinth", "attendance", reason="TEST method")).status_code == 409     # a used part keeps its method
    assert s.put(url, json=part("Plinth", "fixed", 1499.99, reason="TEST less than billed")).status_code == 409
    assert s.put(url, json=part("Plinth", "fixed", 2000, reason="TEST nothing")).status_code == 409   # nothing changed
    assert s.put(url, json=part("Pehli chhat", "fixed", 2000, reason="TEST same name")).status_code == 409
    r = s.put(url, json=part("Plinth tak", "fixed", 2500, reason=f"TEST rate badha {TAG}"))
    assert r.status_code == 200, r.text
    deal = r.json()["deal"]
    assert (deal["parts"][0]["name"], deal["parts"][0]["fixed_amount"], deal["parts"][0]["balance"]) == ("Plinth tak", 2500, 1000)
    last = deal["history"][0]
    assert (last["action"], last["reason"], last["changes"]["fixed_amount"], last["changes"]["name"]) == (
        "Hissa badla", f"TEST rate badha {TAG}", {"from": 2000, "to": 2500}, {"from": "Plinth", "to": "Plinth tak"})
    assert s.get(f"{API}/entries/{w['fixed']['id']}").json()["entry"]["deal_part_name"] == "Plinth tak"
    spare = s.post(f"{API}/deals/{deal_id}/parts", json=part("Spare", "work")).json()["deal"]["parts"][-1]
    assert s.put(f"{API}/deals/{deal_id}/parts/{spare['id']}", json=part("Spare", "fixed", 100, reason="TEST unused part")).status_code == 200   # unused: method may change
    status = f"{url}/status"
    assert s.post(status, json={"status": "closed", "reason": ""}).status_code == 400
    assert s.post(status, json={"status": "open", "reason": "TEST again"}).status_code == 409
    assert s.post(status, json={"status": "closed", "reason": f"TEST band {TAG}"}).json()["deal"]["parts"][0]["status"] == "closed"
    assert save(w, deal_part_id=plinth).status_code == 409                                            # Band: no new entry, no new installment
    assert s.post(f"{API}/kist-bill", json=kist(w, 100, "Plinth")).status_code == 409
    kept = s.put(f"{API}/entries/{w['fixed']['id']}", json=entry(w, deal_part_id=plinth, remarks=f"TEST edit in a closed part {TAG}"))
    assert kept.status_code == 200 and kept.json()["entry"]["total_amount"] == 0                      # an entry already in it may still be corrected
    assert s.put(f"{API}/entries/{w['plain']['id']}", json=entry(w, deal_part_id=plinth)).status_code == 409   # but nothing moves into it
    assert deal_of(w)[1]["parts"][0]["balance"] == 1000                                               # its balance still shows
    assert s.post(status, json={"status": "open", "reason": f"TEST chalu {TAG}"}).json()["deal"]["parts"][0]["status"] == "open"
    moved = s.put(f"{API}/entries/{w['sup_entry']['id']}", json=entry(w, reason="TEST to no deal"))  # Fixed part -> "Bina deal"
    assert moved.status_code == 200, moved.text
    moved = moved.json()["entry"]
    assert (moved["charge_on"], moved["total_amount"], moved["checked_status"]) == ("attendance", 4000, "unchecked")
    assert not any(k in moved for k in ("deal_id", "deal_part_id", "deal_part_name", "deal_method", "fixed_deal"))
    assert [h["action"] for h in deal_of(w)[1]["history"]][:5] == ["Hissa chalu", "Hissa band", "Hissa badla", "Hissa juda", "Hissa badla"]


# L6 — the contractor report, part by part
def test_contractor_report_shows_each_part_and_old_numbers_stay(w):
    row = w["s"].get(f"{API}/contractor-report", params={"month": MONTH, "party_id": w["party"]["id"]}).json()["rows"][0]
    parts = {p["name"]: p for p in row["parts"]}
    assert list(parts) == ["Plinth tak", "Pehli chhat", "Doosri chhat", "Spare", "Bina deal"]
    assert (row["entries"], row["amount"], row["unbilled"], row["unbilled_entries"]) == (5, 12300, 12300, 4)   # the Fixed entry adds Rs 0 and is not "bill baaki"
    assert round(sum(p["amount"] for p in row["parts"]), 2) == row["amount"]
    assert round(sum(p["headcount"] for p in row["parts"]), 2) == row["headcount"]
    plinth = parts["Plinth tak"]
    assert (plinth["entries"], plinth["amount"], plinth["fixed_amount"], plinth["billed"], plinth["balance"], plinth["compare_attendance"], plinth["compare_work"]) == (
        1, 0, 2500, 1500, 1000, 4000, 300)
    assert plinth["month_kist"] == (1500 if TODAY[:7] == MONTH else 0)
    assert (parts["Pehli chhat"]["amount"], parts["Doosri chhat"]["amount"], parts["Bina deal"]["amount"], parts["Bina deal"]["entries"]) == (4000, 300, 8000, 2)
    assert "fixed_amount" not in parts["Pehli chhat"]
