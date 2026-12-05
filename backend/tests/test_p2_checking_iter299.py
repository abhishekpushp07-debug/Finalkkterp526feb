"""Pocket 9 (2026-11-28): P2 fully in Checking. Throwaway company ST7301 only, through the public API.
Commission is checked with its deal; a deal cancel and a collection cancel come to Checking; a refused pass is remembered;
the five screens count the same. Everything this module leaves unchecked is passed by the checker at the end.
Takes about 3 minutes: the 30-second rule is really waited (twice)."""
import datetime
import time

import pytest

from auth_session_helper import BASE_URL, login_session

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
P2 = ("p2_deals", "p2_receipts")
MAKER = "khud check nahi"


def get(s, path, **params):
    r = s.get(f"{BASE_URL}{path}", params=params, timeout=110)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return r.json()


def post(s, path, body):
    return s.post(f"{BASE_URL}{path}", json=body, timeout=110)


def said(reply):
    detail = reply.json().get("detail")
    return detail if isinstance(detail, str) else "; ".join(str(d.get("msg", d)) for d in detail)


def waiting(s):
    return [e for e in get(s, "/api/checking/pending")["entries"] if e.get("_module") in P2]


def screens(owner):
    """P2 waiting for the checker on each screen that shows it, and the 'Correct and send again' count."""
    flow = [w for w in get(owner, "/api/reports/operations/approval-workflow")["sections"]["waiting"] if w["ref"].startswith("P2 ")]
    live = lambda rows: sum(m["unchecked"] + m["flagged"] for m in rows if m["kind"].startswith("P2"))  # noqa: E731
    return {"checking_screen": len(waiting(owner)),
            "approval_workflow": sum(w["stage"] in ("checking", "senior review") for w in flow),
            "checking_status": live(get(owner, "/api/reports/operations/checking-status", period="fy")["sections"]["by_module"]),
            "checking_summary": live(get(owner, "/api/reports/checking-summary")["sections"]["by_module"]),
            "document_aging": sum(r.get("module") in P2 for r in get(owner, "/api/reports/operations/document-aging")["sections"]["pending"])}, \
        sum(w["stage"] == "correction" for w in flow)


def decide(checker, entries, label):
    """entries: (module, id, status). All are opened, the 30 seconds are waited once, then each is decided."""
    for module, entry, _ in entries:
        assert post(checker, f"/api/checking/{module}/{entry}/open", {"page_session_id": f"t299 {TAG} {label}"}).status_code == 200
    time.sleep(31)
    for module, entry, status in entries:
        r = post(checker, f"/api/checking/{module}/{entry}/verify", {"checked_status": status, "checkbox_confirmed": True,
                 "comment": f"TEST t299 {label}", "request_id": f"t299 {TAG} {label} {entry}"})
        assert r.status_code == 200, (module, entry, r.status_code, r.text[:200])


def commission_rows(owner, deal_id):
    rows = get(owner, "/api/expense-reports/summary", date_from=TODAY, date_to=TODAY, limit=500)["sections"]["sources"]
    return sorted((r["amount"], r["checked_status"]) for r in rows if r.get("family") == "commission" and r.get("source_id") == deal_id)


def cash(owner, w):
    bank = next(b for b in get(owner, "/api/reports/bank-book", to_date=TODAY)["sections"]["by_bank"] if b["bank_id"] == w["bank"])
    wallet = next(x for x in get(owner, "/api/roznamcha/wallets")["wallets"] if x["id"] == w["wallet"])
    return bank["closing"], wallet["current_balance"]


def cancel(s, receipt_id, day=TODAY, reason="TEST t299 galat entry"):
    return post(s, f"/api/p2/receipts/{receipt_id}/cancel", {"action": "cancel_collection", "date": day, "reason": reason})


def deal_of(owner, deal_id):
    box = get(owner, f"/api/p2/deals/{deal_id}")
    return box["deal"], {r["id"]: r for r in box["receipts"]}


@pytest.fixture(scope="module")
def w():
    owner, checker = login_session("ST7301", "9111107301"), login_session("ST7301", "9111107303")
    second = login_session("ST7301", "9111107304")   # owner rule 2026-12: a reject is final only after a 2nd Opinion by another checker
    box = {"owner": owner, "checker": checker, "left": [],
           "checker_id": next(u["id"] for u in get(owner, "/api/access-control/users", limit=100)["users"] if u["phone"] == "9111107303"),
           "wallet": get(owner, "/api/p2/collection-options")["wallets"][0]["id"],
           "bank": get(owner, "/api/bank-accounts", limit=200)["accounts"][0]["id"],
           "supplier": next(p["id"] for p in get(owner, "/api/parties", search="TEST P9 P2 Supplier", limit=50)["data"] if p["name"] == "TEST P9 P2 Supplier")}
    box["start"], _ = screens(owner)

    def deal(bill, kind, rate):
        r = post(owner, "/api/p2/deals", {"deal_date": TODAY, "counterparty_party_id": box["supplier"], "bill_amount": bill, "commission_type": kind,
                 "commission_rate_or_amount": rate, "notes": f"TEST t299 {TAG}"})
        assert r.status_code == 200, r.text[:200]
        return r.json()["deal"]

    def collect(deal_id, amount, mode):
        place = {"cash_wallet_id": box["wallet"]} if mode == "cash" else {"bank_account_id": box["bank"]}
        r = post(owner, "/api/p2/receipts", {"p2_deal_id": deal_id, "receipt_date": TODAY, "amount_received": amount, "mode": mode,
                 "reference_no": f"T299-{TAG}-{mode}-{amount}", **place})
        assert r.status_code == 200, r.text[:200]
        return r.json()["receipt"]

    box["a"], box["b"], box["c"] = deal(2000, "FLAT", 200), deal(1000, "FLAT", 100), deal(3000, "PERCENT", 10)
    box["b_full"] = collect(box["b"]["id"], 900, "upi")
    box["c_cash"], box["c_bank"], box["c_bad"] = collect(box["c"]["id"], 300, "cash"), collect(box["c"]["id"], 200, "bank"), collect(box["c"]["id"], 100, "cash")
    box["made"], _ = screens(owner)
    box["lines_before"] = [e for e in get(checker, "/api/checking/pending")["entries"] if e.get("_module") in P2 or "ommission" in str(e.get("_label"))]
    box["commission_before"] = commission_rows(owner, box["a"]["id"])
    decide(checker, [("p2_deals", box["a"]["id"], "checked"), ("p2_deals", box["b"]["id"], "checked"), ("p2_deals", box["c"]["id"], "checked"),
                     ("p2_receipts", box["b_full"]["id"], "checked"), ("p2_receipts", box["c_cash"]["id"], "checked"),
                     ("p2_receipts", box["c_bank"]["id"], "checked"), ("p2_receipts", box["c_bad"]["id"], "rejected")], "first round")
    decide(second, [("p2_receipts", box["c_bad"]["id"], "rejected")], "second opinion")
    yield box
    if box["left"]:   # nothing made here stays waiting in the test company
        decide(checker, [(module, entry, "checked") for module, entry in box["left"]], "tidy")
    box["end"], _ = screens(owner)
    assert set(box["end"].values()) == set(box["start"].values()), (box["start"], box["end"])


def test_every_p2_entry_waits_once_and_the_five_screens_agree(w):
    start = w["start"]["checking_screen"]
    assert set(w["start"].values()) == {start}, w["start"]
    assert set(w["made"].values()) == {start + 7}, w["made"]          # 3 deals + 4 collections
    mine = {e["id"]: e for e in w["lines_before"]}
    assert not [e for e in w["lines_before"] if "ommission" in str(e["_label"])]      # commission never waits apart
    assert (mine[w["a"]["id"]]["_label"], mine[w["a"]["id"]]["_amount"]) == ("P2 deal", 2000)
    assert mine[w["c_cash"]["id"]]["_label"] == "P2 collection" and mine[w["c_cash"]["id"]]["_ref"] == f"{w['c']['deal_no']} · {w['c_cash']['receipt_no']}"
    now, _ = screens(w["owner"])
    assert set(now.values()) == {start}, now                           # passed and rejected entries no longer wait


def test_commission_is_checked_with_its_deal(w):
    assert w["commission_before"] == [(200, "unchecked")]
    assert commission_rows(w["owner"], w["a"]["id"]) == [(200, "checked")]


def test_deal_cancel_comes_back_to_checking_and_its_maker_cannot_pass_it(w):
    owner, deal_id = w["owner"], w["a"]["id"]
    r = post(owner, f"/api/p2/deals/{deal_id}/cancel", {"action": "cancel_recorded_posting", "date": TODAY, "reason": "TEST t299 deal cancel"})
    assert r.status_code == 200, r.text[:200]
    w["left"].append(("p2_deals", deal_id))
    deal, _ = deal_of(owner, deal_id)
    assert (deal["status"], deal["checked_status"]) == ("CANCELLED", "unchecked")
    line = [e for e in waiting(w["checker"]) if e["id"] == deal_id]
    assert [e["_label"] for e in line] == ["P2 deal cancel"]
    assert commission_rows(owner, deal_id) == [(-200, "unchecked"), (200, "unchecked")]
    assert post(owner, f"/api/checking/p2_deals/{deal_id}/open", {"page_session_id": f"t299 {TAG} own"}).status_code == 200
    own = post(owner, f"/api/checking/p2_deals/{deal_id}/verify", {"checked_status": "checked", "checkbox_confirmed": True})
    assert own.status_code == 403 and MAKER in said(own), (own.status_code, own.text[:200])


def test_collection_cancel_is_a_dated_minus_entry_that_waits_for_the_checker(w):
    owner, checker = w["owner"], w["checker"]
    yesterday = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=1)).isoformat()
    assert cancel(checker, w["c_cash"]["id"]).status_code == 403                       # P2 view only
    assert cancel(owner, w["c_cash"]["id"], day=yesterday).status_code == 409           # before the collection
    assert cancel(owner, w["c_cash"]["id"], reason="x").status_code == 422
    bank0, wallet0 = cash(owner, w)
    minus = {}
    for key in ("c_cash", "c_bank"):
        r = cancel(owner, w[key]["id"])
        assert r.status_code == 200, r.text[:200]
        minus[key] = r.json()["receipt"]
        w["left"].append(("p2_receipts", minus[key]["id"]))
    w["minus"] = minus
    bank1, wallet1 = cash(owner, w)
    assert (round(bank1 - bank0, 2), round(wallet1 - wallet0, 2)) == (-200, -300)
    deal, rows = deal_of(owner, w["c"]["id"])
    assert (deal["received_total"], deal["pending_amount"], deal["status"]) == (0, 2700, "OPEN")   # the rejected 100 counts nowhere (Phase 7 rule)
    assert (rows[w["c_cash"]["id"]]["amount_received"], rows[w["c_cash"]["id"]]["checked_status"], rows[w["c_cash"]["id"]]["reversal_date"]) == (300, "checked", TODAY)
    assert (minus["c_cash"]["amount_received"], minus["c_cash"]["reverses_receipt_no"], minus["c_cash"]["checked_status"]) == (-300, w["c_cash"]["receipt_no"], "unchecked")
    lines = {e["id"]: e for e in waiting(checker)}
    assert (lines[minus["c_cash"]["id"]]["_label"], lines[minus["c_cash"]["id"]]["_amount"]) == ("P2 collection cancel", -300)
    assert (lines[minus["c_bank"]["id"]]["_label"], lines[minus["c_bank"]["id"]]["_amount"]) == ("P2 collection cancel", -200)
    again, of_cancel = cancel(owner, w["c_cash"]["id"]), cancel(owner, minus["c_cash"]["id"])
    assert again.status_code == 409 and "pehle hi cancel" in said(again)
    assert of_cancel.status_code == 409 and "khud cancel ki entry" in said(of_cancel)
    own = post(owner, f"/api/checking/p2_receipts/{minus['c_cash']['id']}/verify", {"checked_status": "checked", "checkbox_confirmed": True})
    assert own.status_code == 403 and MAKER in said(own)


def test_a_refused_pass_is_remembered_and_a_page_refresh_restarts_the_clock(w):
    owner, checker, entry = w["owner"], w["checker"], w["minus"]["c_bank"]["id"]
    path = f"/api/checking/p2_receipts/{entry}"
    first = post(checker, f"{path}/open", {"page_session_id": f"t299 {TAG} page one"}).json()
    early = post(checker, f"{path}/verify", {"checked_status": "checked", "checkbox_confirmed": True, "request_id": f"t299 {TAG} early"})
    assert first["remaining_seconds"] >= 29 and early.status_code == 429, (first, early.status_code, early.text[:200])
    time.sleep(3)
    same = post(checker, f"{path}/open", {"page_session_id": f"t299 {TAG} page one"}).json()
    fresh = post(checker, f"{path}/open", {"page_session_id": f"t299 {TAG} page two"}).json()
    assert same["remaining_seconds"] <= 27 and fresh["remaining_seconds"] >= 29, (same, fresh)
    tries = [(c["action"], c["result"]) for c in get(owner, "/api/employee-tracking/checks", user_id=w["checker_id"], day=TODAY)["checks"] if c["entity_id"] == entry]
    assert tries == [("checked", "blocked")], tries
    assert [e["checked_status"] for e in waiting(checker) if e["id"] == entry] == ["unchecked"]


def test_a_refused_pass_is_remembered_for_the_older_entry_types_too(w):
    owner, checker = w["owner"], w["checker"]
    bills = [e for e in get(checker, "/api/checking/pending", module="bills")["entries"] if e.get("checked_status") == "unchecked"][:5]
    assert bills, "ST7301 has no bill waiting for the checker"
    for bill in bills:
        opened = post(checker, f"/api/checking/bills/{bill['id']}/open", {"page_session_id": f"t299 {TAG} bill {bill['id']}"}).json()
        if opened.get("remaining_seconds", 0) >= 25:      # its 30 seconds have just started: the pass below cannot go through
            break
    else:
        pytest.skip("no waiting bill whose 30 seconds start now; nothing was passed")
    before = len([x for x in get(owner, "/api/checking/audit", module="bills", entity_id=bill["id"], limit=200)["logs"] if x.get("result") == "blocked"])
    early = post(checker, f"/api/checking/bills/{bill['id']}/verify", {"checked_status": "checked", "checkbox_confirmed": True, "request_id": f"t299 {TAG} bill early"})
    assert early.status_code == 429, (early.status_code, early.text[:200])
    logs = get(owner, "/api/checking/audit", module="bills", entity_id=bill["id"], limit=200)["logs"]
    assert len([x for x in logs if x.get("result") == "blocked"]) == before + 1
    assert [e["checked_status"] for e in get(checker, "/api/checking/pending", module="bills")["entries"] if e["id"] == bill["id"]] == ["unchecked"]


def test_a_rejected_collection_is_fixed_by_edit_not_cancel(w):
    # Phase 7 rule (2026-12): a final Rejected collection already counts nowhere; cancel is refused, the fix is Edit
    owner = w["owner"]
    _, before = screens(owner)
    r = cancel(owner, w["c_bad"]["id"], reason="TEST t299 checker ne lautaya")
    assert r.status_code == 409 and "Edit" in said(r), r.text[:200]
    _, after = screens(owner)
    assert after == before, (before, after)
    _, rows = deal_of(owner, w["c"]["id"])
    assert (rows[w["c_bad"]["id"]]["checked_status"], rows[w["c_bad"]["id"]].get("reversal_date")) == ("rejected", None)


def test_a_deal_whose_every_collection_was_cancelled_can_be_cancelled(w):
    owner, deal_id = w["owner"], w["c"]["id"]
    deal, rows = deal_of(owner, deal_id)
    assert (deal["received_total"], deal["pending_amount"], len(rows)) == (0, 2700, 5)
    r = post(owner, f"/api/p2/deals/{deal_id}/cancel", {"action": "cancel_recorded_posting", "date": TODAY, "reason": "TEST t299 poora deal galat"})
    assert r.status_code == 200, r.text[:200]
    w["left"].append(("p2_deals", deal_id))
    live = post(owner, f"/api/p2/deals/{w['b']['id']}/cancel", {"action": "cancel_recorded_posting", "date": TODAY, "reason": "TEST t299 live collection"})
    assert live.status_code == 409, live.text[:200]                    # deal B still holds a live collection


def test_a_closed_deal_opens_again_when_its_collection_is_cancelled(w):
    owner, deal_id = w["owner"], w["b"]["id"]
    deal, _ = deal_of(owner, deal_id)
    assert (deal["status"], deal["pending_amount"]) == ("CLOSED", 0)
    r = cancel(owner, w["b_full"]["id"], reason="TEST t299 UPI wapas")
    assert r.status_code == 200, r.text[:200]
    w["left"].append(("p2_receipts", r.json()["receipt"]["id"]))
    deal, _ = deal_of(owner, deal_id)
    assert (deal["status"], deal["pending_amount"], deal["received_total"]) == ("OPEN", 900, 0)


def test_the_five_screens_still_agree_with_everything_waiting(w):
    now, _ = screens(w["owner"])
    assert set(now.values()) == {w["start"]["checking_screen"] + len(w["left"])}, (now, w["left"])
