"""Pocket 9: P2 fully in Checking, in the throwaway company ST7301, through the app's own APIs.
D1 (percent commission) is collected by bank, UPI and cash wallet; its entries are flagged, rejected and passed.
D2 (flat commission) is passed, then cancelled: it must come back to Checking unchecked, and the canceller cannot pass it.
Counts are compared between the Checking screen, Approval Workflow (Report se Checking), Checking Status, Checking Summary,
Document Aging and "Kisne kya check kiya". Run in the background: about 6 minutes (the 30-second rule is really waited)."""
import datetime
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
OUT = f"/app/test_reports/pocket9/journey_{TAG}.json"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
log = {"tag": TAG, "date": TODAY, "steps": [], "refusals": [], "fails": []}
P2 = ("p2_deals", "p2_receipts")


def note(name, ok, detail=""):
    log["steps"].append({"step": name, "ok": bool(ok), "detail": str(detail)[:600]})
    if not ok:
        log["fails"].append(name)
    print(("PASS " if ok else "FAIL ") + name + (f" | {str(detail)[:260]}" if detail != "" else ""), flush=True)
    json.dump(log, open(OUT, "w"), indent=1)


def words(reply):
    try:
        detail = reply.json().get("detail")
        return detail if isinstance(detail, str) else "; ".join(str(d.get("msg", d)) for d in detail)
    except Exception:
        return reply.text[:200]


def refusal(name, reply, code, text):
    said = words(reply)
    log["refusals"].append({"case": name, "http": reply.status_code, "message": said})
    note(f"refusal: {name}", reply.status_code == code and text.lower() in said.lower(), f"{reply.status_code} {said}")


owner = login_session("ST7301", "9111107301")


def get(s, path, **params):
    r = s.get(f"{BASE_URL}{path}", params=params, timeout=110)
    assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"
    return r.json()


def post(s, path, body):
    return s.post(f"{BASE_URL}{path}", json=body, timeout=110)


# ── setup (kept, idempotent): the checker may see P2, one cash wallet, one P2 supplier ──
users = get(owner, "/api/access-control/users", limit=100)["users"]
checker_id = next(u["id"] for u in users if u["phone"] == "9111107303")
access = get(owner, f"/api/access-control/users/{checker_id}")
if "finance.p2.view" not in access["permission_keys"]:
    r = owner.put(f"{BASE_URL}/api/access-control/users/{checker_id}", timeout=60, json={"role_ids": access["role_ids"], "expected_revision": access["access_revision"],
                  "direct_permission_keys": sorted(set(access["direct_permission_keys"]) | {"finance.p2.view"})})
    note("setup: Step Checker gets P2 view (a checker checks only what he may see)", r.status_code == 200, r.text[:120])
checker = login_session("ST7301", "9111107303")
wallets = get(owner, "/api/p2/collection-options")["wallets"]
if not wallets:
    r = post(owner, "/api/roznamcha/wallets", {"wallet_type": "OFFICE", "owner_id": "office", "name": "TEST P9 Office Cash", "opening_balance": 0, "opening_date": TODAY})
    note("setup: office cash wallet made", r.status_code == 200, r.text[:160])
    wallets = get(owner, "/api/p2/collection-options")["wallets"]
WALLET = wallets[0]["id"]
BANK = get(owner, "/api/bank-accounts", limit=200)["accounts"][0]["id"]
found = [p for p in get(owner, "/api/parties", search="TEST P9 P2 Supplier", limit=50)["data"] if p["name"] == "TEST P9 P2 Supplier"]
SUPPLIER = found[0]["id"] if found else post(owner, "/api/parties", {"party_type": "supplier", "name": "TEST P9 P2 Supplier"}).json()["party"]["id"]
OWNER_ID = get(owner, "/api/auth/me")["user"]["id"]


def pending(session=None):
    rows = get(session or checker, "/api/checking/pending")["entries"]
    return [e for e in rows if e.get("_module") in P2]


def counts():
    """P2 waiting for the checker, counted on every screen that shows it (owner's view = whole company)."""
    screen = pending(owner)
    flow = [w for w in get(owner, "/api/reports/operations/approval-workflow")["sections"]["waiting"] if w["ref"].startswith("P2 ")]
    status = {m["kind"]: m for m in get(owner, "/api/reports/operations/checking-status", period="fy")["sections"]["by_module"] if m["kind"].startswith("P2")}
    summary = {m["kind"]: m for m in get(owner, "/api/reports/checking-summary")["sections"]["by_module"] if m["kind"].startswith("P2")}
    aging = [r for r in get(owner, "/api/reports/operations/document-aging")["sections"]["pending"] if r.get("module") in P2]
    live = lambda box: sum(m["unchecked"] + m["flagged"] for m in box.values())  # noqa: E731
    return {"checking_screen": len(screen), "approval_workflow": sum(w["stage"] in ("checking", "senior review") for w in flow), "checking_status": live(status),
            "checking_summary": live(summary), "document_aging": len(aging)}


def same(name, want=None):
    c = counts()
    ok = len(set(c.values())) == 1 and (want is None or c["checking_screen"] == want)
    note(name, ok, c if want is None else f"{c} | wanted {want}")
    return c["checking_screen"]


def open_(session, module, entry, label):
    return post(session, f"/api/checking/{module}/{entry}/open", {"page_session_id": f"p9 {TAG} {label}"}).json()


def verify(session, module, entry, label, status="checked", wait=True, tick=True, comment=None):
    opened = open_(session, module, entry, label)
    if wait:
        time.sleep((opened.get("remaining_seconds") or 0) + 1)
    return post(session, f"/api/checking/{module}/{entry}/verify", {"checked_status": status, "checkbox_confirmed": tick,
                "comment": f"TEST p9 {label}" if comment is None else comment, "request_id": f"p9 {TAG} {label}"})


def commission_status():
    """Expense report of today: (summary with checked / unchecked kharcha, the P2 commission source rows)."""
    box = get(owner, "/api/expense-reports/summary", date_from=TODAY, date_to=TODAY, limit=500)["sections"]
    return box["summary"], [r for r in box["sources"] if r.get("family") == "commission"]


start = same("before: P2 waiting is the same number on all five screens")

# ── D1: percent commission; the deal window carries bill, commission and net ──
made = post(owner, "/api/p2/deals", {"deal_date": TODAY, "counterparty_party_id": SUPPLIER, "bill_amount": 50000, "commission_type": "PERCENT",
            "commission_rate_or_amount": 2, "notes": f"TEST P9 deal one {TAG}"})
note("D1 saved", made.status_code == 200, made.text[:100])
d1 = made.json()["deal"]
D1 = d1["id"]
log["d1"] = {"id": D1, "no": d1["deal_no"]}
note("D1: commission 1,000 and net 49,000 from bill 50,000 at 2%", (d1["commission_amount"], d1["net_receivable_amount"], d1["checked_status"]) == (1000, 49000, "unchecked"),
     (d1["commission_amount"], d1["net_receivable_amount"], d1["checked_status"]))
mine = [e for e in pending() if e["id"] == D1]
note("D1 waits in Checking as 'P2 deal' with its number, supplier and bill amount",
     len(mine) == 1 and (mine[0]["_label"], mine[0]["_amount"], mine[0]["party_name"], mine[0]["_ref"]) == ("P2 deal", 50000, "TEST P9 P2 Supplier", d1["deal_no"]),
     [(e["_label"], e["_amount"], e["party_name"], e["_ref"]) for e in mine])
window = get(checker, f"/api/checking/p2_deals/{D1}/detail")
seen = {f["label"]: f["value"] for f in window["fields"]}
note("the deal's Checking window shows bill, commission and net together",
     (seen.get("Bill amount"), seen.get("Commission amount"), seen.get("Net receivable amount")) == (50000, 1000, 49000), {k: seen.get(k) for k in ("Bill amount", "Commission amount", "Net receivable amount", "Commission type", "Commission rate or amount")})
note("commission is NOT a separate line in Checking", not [e for e in get(checker, "/api/checking/pending")["entries"] if "ommission" in json.dumps({k: e.get(k) for k in ("_label", "_ref", "category", "purpose")})])
same("after D1: one more on every screen", start + 1)

# ── collections: bank, UPI, cash wallet ──
def collect(amount, mode, ref, **more):
    return post(owner, "/api/p2/receipts", {"p2_deal_id": D1, "receipt_date": TODAY, "amount_received": amount, "mode": mode, "reference_no": f"P9-{TAG}-{ref}",
                "remarks": "TEST p9 collection", **more})


refusal("bank collection without a bank", collect(100, "bank", "NOBANK"), 400, "active receiving bank")
refusal("cash collection without a cash wallet", collect(100, "cash", "NOWALLET"), 400, "cash custody")
refusal("cash collection that also names a bank", collect(100, "cash", "BOTH", bank_account_id=BANK, cash_wallet_id=WALLET), 400, "cannot credit a bank")
refusal("UPI collection that also names a cash wallet", collect(100, "upi", "BOTH2", bank_account_id=BANK, cash_wallet_id=WALLET), 400, "cannot also credit a cash wallet")
refusal("collection above what is receivable", collect(49000.01, "bank", "OVER", bank_account_id=BANK), 400, "over-receipt")
got = {}
for key, amount, mode, more in (("bank", 20000, "bank", {"bank_account_id": BANK}), ("upi", 9000, "upi", {"bank_account_id": BANK}), ("cash", 5000, "cash", {"cash_wallet_id": WALLET})):
    r = collect(amount, mode, key.upper(), **more)
    note(f"{key} collection {amount:,} saved", r.status_code == 200, r.text[:100])
    got[key] = r.json()["receipt"]
log["collections"] = {k: {"id": v["id"], "no": v["receipt_no"]} for k, v in got.items()}
deal = get(owner, f"/api/p2/deals/{D1}")["deal"]
note("D1 now: received 34,000, pending 15,000, OPEN", (deal["received_total"], deal["pending_amount"], deal["status"]) == (34000, 15000, "OPEN"), (deal["received_total"], deal["pending_amount"], deal["status"]))
rows = {e["id"]: e for e in pending()}
note("all three collections wait in Checking as 'P2 collection' under the deal number",
     all(got[k]["id"] in rows and rows[got[k]["id"]]["_label"] == "P2 collection" and rows[got[k]["id"]]["_ref"] == f"{d1['deal_no']} · {got[k]['receipt_no']}"
         and rows[got[k]["id"]]["_amount"] == got[k]["amount_received"] for k in got), [(rows.get(got[k]["id"]) or {}).get("_ref") for k in got])
note("the wallet credit of the cash collection is not a second line in Checking",
     not [e for e in get(checker, "/api/checking/pending")["entries"] if e.get("_module") == "roznamcha_entries" and e.get("source_receipt_id") == got["cash"]["id"]])
same("after three collections: four more on every screen", start + 4)

# ── Pass / Reject / Flag with the 30-second rule ──
refusal("maker passes his own deal", verify(owner, "p2_deals", D1, "maker", wait=False), 403, "khud check nahi")
refusal("checker passes before 30 seconds", verify(checker, "p2_deals", D1, "fast", wait=False), 429, "30 seconds")
refusal("flag without a reason", verify(checker, "p2_receipts", got["upi"]["id"], "flag-empty", status="flagged", wait=False, comment=""), 400, "reason")
r = verify(checker, "p2_receipts", got["upi"]["id"], "flag", status="flagged", wait=False)
note("UPI collection flagged at once (no 30-second wait for a flag)", r.status_code == 200, words(r) if r.status_code != 200 else r.json()["message"])
flagged = [e for e in pending() if e["id"] == got["upi"]["id"]]
note("the flagged collection stays in Checking, marked flagged", len(flagged) == 1 and flagged[0]["checked_status"] == "flagged", [e["checked_status"] for e in flagged])
same("flag keeps the count (flagged still waits)", start + 4)
refusal("pass without the tick", verify(checker, "p2_receipts", got["bank"]["id"], "no-tick", tick=False), 400, "checkbox")
r = verify(checker, "p2_receipts", got["bank"]["id"], "pass-bank")
note("bank collection passed after 30 seconds", r.status_code == 200, words(r))
refusal("reject without a reason", verify(checker, "p2_receipts", got["cash"]["id"], "reject-empty", status="rejected", wait=False, comment=""), 400, "reason")
r = verify(checker, "p2_receipts", got["cash"]["id"], "reject", status="rejected")
note("cash collection rejected with a reason", r.status_code == 200, words(r))
r = verify(checker, "p2_receipts", got["upi"]["id"], "pass-upi")
note("the flagged UPI collection passed later", r.status_code == 200, words(r))
before_deal = commission_status()
r = verify(checker, "p2_deals", D1, "pass-deal")
note("D1 passed after 30 seconds", r.status_code == 200, words(r))
same("after flag / pass / reject: nothing of D1 waits (rejected is 'correct and send again', not waiting)", start)
flow = [w for w in get(owner, "/api/reports/operations/approval-workflow")["sections"]["waiting"] if got["cash"]["receipt_no"] in w["ref"]]
note("the rejected collection shows in Approval Workflow as 'correction'", len(flow) == 1 and flow[0]["stage"] == "correction", [(w["stage"], w["ref"]) for w in flow])
deal = get(owner, f"/api/p2/deals/{D1}")["deal"]
note("checking moved no money on D1", (deal["received_total"], deal["pending_amount"], deal["commission_amount"]) == (34000, 15000, 1000), (deal["received_total"], deal["pending_amount"]))

# ── commission is checked with its deal ──
after_deal = commission_status()
log["commission_before_pass"], log["commission_after_pass"] = before_deal[0], after_deal[0]
mine_before = [r for r in before_deal[1] if r.get("source_id") == D1]
mine_after = [r for r in after_deal[1] if r.get("source_id") == D1]
note("D1's commission row in the expense report: unchecked before the deal is passed, checked after",
     [r.get("checked_status") for r in mine_before] == ["unchecked"] and [r.get("checked_status") for r in mine_after] == ["checked"],
     f"before {[r.get('checked_status') for r in mine_before]} after {[r.get('checked_status') for r in mine_after]}")
note("expense report: unchecked kharcha fell by the commission 1,000 and checked rose by 1,000",
     round(before_deal[0].get("unchecked_amount", 0) - after_deal[0].get("unchecked_amount", 0), 2) == 1000
     and round(after_deal[0].get("checked_amount", 0) - before_deal[0].get("checked_amount", 0), 2) == 1000,
     f"unchecked {before_deal[0].get('unchecked_amount')} -> {after_deal[0].get('unchecked_amount')}, checked {before_deal[0].get('checked_amount')} -> {after_deal[0].get('checked_amount')}")

# ── D2: passed, then cancelled → back to Checking, unchecked ──
made = post(owner, "/api/p2/deals", {"deal_date": TODAY, "counterparty_party_id": SUPPLIER, "bill_amount": 10000, "commission_type": "FLAT",
            "commission_rate_or_amount": 500, "notes": f"TEST P9 deal two {TAG}"})
d2 = made.json()["deal"]
D2 = d2["id"]
log["d2"] = {"id": D2, "no": d2["deal_no"]}
note("D2 saved: flat commission 500, net 9,500", made.status_code == 200 and (d2["commission_amount"], d2["net_receivable_amount"]) == (500, 9500))
r = verify(checker, "p2_deals", D2, "pass-d2")
note("D2 passed", r.status_code == 200, words(r))
same("D2 passed: nothing waits", start)
refusal("cancel a deal that has collections", post(owner, f"/api/p2/deals/{D1}/cancel", {"action": "cancel_recorded_posting", "date": TODAY, "reason": "TEST p9 cancel collected"}), 409, "collected cash is never erased")
refusal("cancel without date and reason", owner.post(f"{BASE_URL}/api/p2/deals/{D2}/cancel", timeout=60), 400, "effective date and reason")
refusal("checker (view only) cancels a deal", post(checker, f"/api/p2/deals/{D2}/cancel", {"action": "cancel_recorded_posting", "date": TODAY, "reason": "TEST p9 checker cancel"}), 403, "")
r = post(owner, f"/api/p2/deals/{D2}/cancel", {"action": "cancel_recorded_posting", "date": TODAY, "reason": "TEST p9 cancel uncollected deal"})
note("D2 cancelled by the owner", r.status_code == 200, words(r))
deal = get(owner, f"/api/p2/deals/{D2}")["deal"]
note("a passed deal that is cancelled goes back to unchecked", (deal["status"], deal["checked_status"], deal.get("updated_by")) == ("CANCELLED", "unchecked", OWNER_ID), (deal["status"], deal["checked_status"]))
back = [e for e in pending() if e["id"] == D2]
note("the cancelled deal waits in Checking again, named 'P2 deal cancel'", len(back) == 1 and back[0]["_label"] == "P2 deal cancel", [e["_label"] for e in back])
same("deal cancel: one waits on every screen", start + 1)
refusal("a collection on a cancelled deal", post(owner, "/api/p2/receipts", {"p2_deal_id": D2, "receipt_date": TODAY, "amount_received": 100, "mode": "bank", "bank_account_id": BANK}), 409, "cancelled deal")
refusal("the person who cancelled passes his own cancellation", verify(owner, "p2_deals", D2, "self-cancel", wait=False), 403, "khud check nahi")
summ, rows = commission_status()
mine = sorted(r["amount"] for r in rows if r.get("source_id") == D2)
note("D2's commission in the expense report: +500 and the dated contra -500, both unchecked until the cancel is passed",
     mine == [-500, 500] and {r.get("checked_status") for r in rows if r.get("source_id") == D2} == {"unchecked"}, [(r["amount"], r.get("checked_status")) for r in rows if r.get("source_id") == D2])
r = verify(checker, "p2_deals", D2, "pass-cancel")
note("the checker passes the cancellation", r.status_code == 200, words(r))
summ, rows = commission_status()
note("after that both D2 commission rows are checked", {r.get("checked_status") for r in rows if r.get("source_id") == D2} == {"checked"})
same("end: nothing of P2 waits, same on every screen", start)

# ── Kisne kya check kiya ──
checks = get(owner, "/api/employee-tracking/checks", user_id=checker_id, day=TODAY)["checks"]
ours = [c for c in checks if c["entity_id"] in {D1, D2, *[v["id"] for v in got.values()]}]
done = sorted((c["module"], c["action"], c["result"]) for c in ours)
want = sorted([("p2_deals", "checked", "blocked"), ("p2_deals", "checked", "success"), ("p2_deals", "checked", "success"), ("p2_deals", "checked", "success"),
               ("p2_receipts", "flag", "success"), ("p2_receipts", "checked", "blocked"), ("p2_receipts", "checked", "success"), ("p2_receipts", "checked", "success"),
               ("p2_receipts", "rejected", "success")])
note("'Kisne kya check kiya' lists every P2 decision of the checker: 3 deal passes, 2 collection passes, 1 flag, 1 reject, 2 blocked tries", done == want, done)
print("DONE fails:", log["fails"], "| journal", OUT, flush=True)
