"""Pocket 9, part 2: a P2 collection is cancelled by a dated minus entry, and that entry is checked like any other.
Runs in the throwaway company ST7301 through the app's own APIs (about 7 minutes; the 30-second rule is really waited).
Money is compared before and after on the deal, the bank book, the cash wallet, the Cash Day Book and the P2 reports."""
import datetime
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
OUT = f"/app/test_reports/pocket9/cancel_{TAG}.json"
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


owner, checker = login_session("ST7301", "9111107301"), login_session("ST7301", "9111107303")


def get(s, path, **params):
    r = s.get(f"{BASE_URL}{path}", params=params, timeout=110)
    assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"
    return r.json()


def post(s, path, body):
    return s.post(f"{BASE_URL}{path}", json=body, timeout=110)


users = get(owner, "/api/access-control/users", limit=100)["users"]
CHECKER_ID = next(u["id"] for u in users if u["phone"] == "9111107303")
WALLET = get(owner, "/api/p2/collection-options")["wallets"][0]["id"]
BANK = get(owner, "/api/bank-accounts", limit=200)["accounts"][0]["id"]
SUPPLIER = next(p["id"] for p in get(owner, "/api/parties", search="TEST P9 P2 Supplier", limit=50)["data"] if p["name"] == "TEST P9 P2 Supplier")


def pending(session=None):
    return [e for e in get(session or checker, "/api/checking/pending")["entries"] if e.get("_module") in P2]


def counts():
    screen = pending(owner)
    flow = [w for w in get(owner, "/api/reports/operations/approval-workflow")["sections"]["waiting"] if w["ref"].startswith("P2 ")]
    status = [m for m in get(owner, "/api/reports/operations/checking-status", period="fy")["sections"]["by_module"] if m["kind"].startswith("P2")]
    summary = [m for m in get(owner, "/api/reports/checking-summary")["sections"]["by_module"] if m["kind"].startswith("P2")]
    aging = [r for r in get(owner, "/api/reports/operations/document-aging")["sections"]["pending"] if r.get("module") in P2]
    live = lambda box: sum(m["unchecked"] + m["flagged"] for m in box)  # noqa: E731
    return {"checking_screen": len(screen), "approval_workflow": sum(w["stage"] in ("checking", "senior review") for w in flow), "checking_status": live(status),
            "checking_summary": live(summary), "document_aging": len(aging)}, sum(w["stage"] == "correction" for w in flow)


def same(name, want):
    c, _ = counts()
    note(name, set(c.values()) == {want}, f"{c} | wanted {want}")


def verify(session, module, entry, label, status="checked", wait=True):
    opened = post(session, f"/api/checking/{module}/{entry}/open", {"page_session_id": f"p9c {TAG} {label}"}).json()
    if wait:
        time.sleep((opened.get("remaining_seconds") or 0) + 1)
    return post(session, f"/api/checking/{module}/{entry}/verify", {"checked_status": status, "checkbox_confirmed": True, "comment": f"TEST p9c {label}",
                "request_id": f"p9c {TAG} {label}"})


def money():
    """Every place where a P2 collection shows as money."""
    bank = next(b for b in get(owner, "/api/reports/bank-book", to_date=TODAY)["sections"]["by_bank"] if b.get("bank_id") == BANK)
    wallet = next(w for w in get(owner, "/api/roznamcha/wallets")["wallets"] if w["id"] == WALLET)
    book = get(owner, "/api/reports/cash-day-book", date_from=TODAY, date_to=TODAY)
    register = get(owner, "/api/p2-reports/receipts", date_from=TODAY, date_to=TODAY)["tiles"]
    statement = get(owner, "/api/p2-reports/party-statement", party_id=SUPPLIER, date_to=TODAY)["tiles"]
    return {"bank": bank["closing"], "wallet": wallet["current_balance"], "day_book_cash_closing": book["summary"]["closing"],
            "day_book_cheque_in": book["summary"]["cheque_in"], "register_total": register["total_received"], "register_cash": register["cash_received"],
            "register_bank": register["bank_received"], "statement_received": statement["received"], "statement_pending": statement["pending"]}


def moved(name, before, **want):
    now = money()
    got = {k: round(now[k] - before[k], 2) for k in now}
    expect = {k: want.get(k, 0) for k in now}
    note(name, got == expect, f"moved {({k: v for k, v in got.items() if v})} | wanted {({k: v for k, v in expect.items() if v})}")
    return now


def deal_of(deal_id):
    box = get(owner, f"/api/p2/deals/{deal_id}")
    return box["deal"], box["receipts"]


def cancel(session, receipt_id, reason="TEST p9c rakam galat thi", day=TODAY, action="cancel_collection"):
    return post(session, f"/api/p2/receipts/{receipt_id}/cancel", {"action": action, "date": day, "reason": reason})


start, corrections = counts()
note("before: P2 waiting is the same on the five screens", len(set(start.values())) == 1, start)
BASE = start["checking_screen"]

# ── D3 with a bank and a cash collection, all passed by the checker ──
d3 = post(owner, "/api/p2/deals", {"deal_date": TODAY, "counterparty_party_id": SUPPLIER, "bill_amount": 30000, "commission_type": "PERCENT",
          "commission_rate_or_amount": 3, "notes": f"TEST P9 cancel deal {TAG}"}).json()["deal"]
D3 = d3["id"]
m0 = money()
got = {}
for key, amount, more in (("bank", 10000, {"mode": "bank", "bank_account_id": BANK}), ("cash", 4000, {"mode": "cash", "cash_wallet_id": WALLET})):
    got[key] = post(owner, "/api/p2/receipts", {"p2_deal_id": D3, "receipt_date": TODAY, "amount_received": amount, "reference_no": f"P9C-{TAG}-{key}", **more}).json()["receipt"]
log["d3"] = {"id": D3, "no": d3["deal_no"], "collections": {k: v["receipt_no"] for k, v in got.items()}}
m1 = moved("two collections: bank +10,000, cash wallet +4,000, receivable down 14,000", m0, bank=10000, wallet=4000, day_book_cash_closing=4000, day_book_cheque_in=10000,
           register_total=14000, register_cash=4000, register_bank=10000, statement_received=14000, statement_pending=-14000)
for name, module, entry in (("deal", "p2_deals", D3), ("bank collection", "p2_receipts", got["bank"]["id"]), ("cash collection", "p2_receipts", got["cash"]["id"])):
    r = verify(checker, module, entry, f"pass {name}")
    note(f"D3 {name} passed by the checker", r.status_code == 200, words(r))
same("all of D3 passed: nothing new waits", BASE)

# ── cancel the cash collection ──
yesterday = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=1)).isoformat()
refusal("the checker (P2 view only) cancels a collection", cancel(checker, got["cash"]["id"]), 403, "finance.p2.edit")
refusal("cancel dated before the collection", cancel(owner, got["cash"]["id"], day=yesterday), 409, "on or after")
refusal("cancel without a real reason", cancel(owner, got["cash"]["id"], reason="x"), 422, "at least 3")
refusal("cancel with a wrong action word", cancel(owner, got["cash"]["id"], action="cancel_recorded_posting"), 400, "tareekh aur wajah")
refusal("cancel of a collection that does not exist", cancel(owner, "no-such-collection"), 404, "not found")
r = cancel(owner, got["cash"]["id"])
note("cash collection cancelled by the owner", r.status_code == 200, words(r) if r.status_code != 200 else r.json()["message"])
minus = r.json()["receipt"]
log["cash_cancel"] = {"id": minus["id"], "no": minus["receipt_no"]}
note("the cancel entry: its own number, minus 4,000, today, unchecked, pointing at the original",
     (minus["amount_received"], minus["receipt_date"], minus["checked_status"], minus["reverses_receipt_id"], minus["reverses_receipt_no"]) ==
     (-4000, TODAY, "unchecked", got["cash"]["id"], got["cash"]["receipt_no"]) and minus["receipt_no"] != got["cash"]["receipt_no"],
     (minus["receipt_no"], minus["amount_received"], minus["checked_status"], minus["reverses_receipt_no"]))
deal, rows = deal_of(D3)
original = next(x for x in rows if x["id"] == got["cash"]["id"])
note("the original stays as it was: +4,000, still checked, now marked cancelled", (original["amount_received"], original["checked_status"], original.get("reversal_date"), original.get("reversal_id")) ==
     (4000, "checked", TODAY, minus["id"]), (original["amount_received"], original["checked_status"], original.get("reversal_date")))
note("D3: received 10,000, pending 19,100, OPEN", (deal["received_total"], deal["pending_amount"], deal["status"]) == (10000, 19100, "OPEN"), (deal["received_total"], deal["pending_amount"], deal["status"]))
m2 = moved("cancel of the cash collection: wallet -4,000, receivable back up 4,000, bank untouched", m1, wallet=-4000, day_book_cash_closing=-4000, register_total=-4000,
           register_cash=-4000, statement_received=-4000, statement_pending=4000)
waiting = [e for e in pending() if e["id"] == minus["id"]]
note("the cancel waits in Checking as 'P2 collection cancel', minus 4,000, under the deal number",
     len(waiting) == 1 and (waiting[0]["_label"], waiting[0]["_amount"], waiting[0]["_ref"]) == ("P2 collection cancel", -4000, f"{d3['deal_no']} · {minus['receipt_no']}"),
     [(e["_label"], e["_amount"], e["_ref"]) for e in waiting])
note("the wallet's minus line is not a second entry in Checking", not [e for e in get(checker, "/api/checking/pending")["entries"]
     if e.get("_module") == "roznamcha_entries" and e.get("source_receipt_id") == minus["id"]])
same("one more waits on every screen", BASE + 1)
refusal("the same collection cancelled twice", cancel(owner, got["cash"]["id"]), 409, "pehle hi cancel")
refusal("the cancel entry itself cancelled", cancel(owner, minus["id"]), 409, "khud cancel ki entry")
refusal("the person who cancelled passes his own cancel", verify(owner, "p2_receipts", minus["id"], "self", wait=False), 403, "khud check nahi")
window = {f["label"]: f["value"] for f in get(checker, f"/api/checking/p2_receipts/{minus['id']}/detail")["fields"]}
note("the checker's window shows the minus amount, the reason and which collection it cancels",
     (window.get("Amount received"), window.get("Remarks"), window.get("Reverses receipt no")) == (-4000, "TEST p9c rakam galat thi", got["cash"]["receipt_no"]),
     {k: window.get(k) for k in ("Amount received", "Remarks", "Reverses receipt no", "Receipt date", "Mode")})
r = verify(checker, "p2_receipts", minus["id"], "pass cash cancel")
note("the checker passes the cancel", r.status_code == 200, words(r))
same("after the pass nothing new waits", BASE)
m2 = moved("checking moved no money", m2)

# ── a page refresh starts the 30 seconds again; refused tries are remembered ──
r = cancel(owner, got["bank"]["id"], reason="TEST p9c galat bank me likha")
note("bank collection cancelled", r.status_code == 200, words(r) if r.status_code != 200 else r.json()["message"])
bank_minus = r.json()["receipt"]
m3 = moved("cancel of the bank collection: bank -10,000, receivable back up 10,000, wallet untouched", m2, bank=-10000, day_book_cheque_in=-10000, register_total=-10000,
           register_bank=-10000, statement_received=-10000, statement_pending=10000)
first = post(checker, f"/api/checking/p2_receipts/{bank_minus['id']}/open", {"page_session_id": f"p9c {TAG} page one"}).json()
time.sleep(4)
again = post(checker, f"/api/checking/p2_receipts/{bank_minus['id']}/open", {"page_session_id": f"p9c {TAG} page one"}).json()
fresh = post(checker, f"/api/checking/p2_receipts/{bank_minus['id']}/open", {"page_session_id": f"p9c {TAG} page two"}).json()
note("same page: the 30 seconds keep running; after a page refresh they start again", again["remaining_seconds"] <= 26 and fresh["remaining_seconds"] >= 29,
     f"first {first['remaining_seconds']}, same page after 4s {again['remaining_seconds']}, refreshed page {fresh['remaining_seconds']}")
refusal("a pass tried before 30 seconds", post(checker, f"/api/checking/p2_receipts/{bank_minus['id']}/verify", {"checked_status": "checked", "checkbox_confirmed": True,
        "comment": "TEST p9c too fast", "request_id": f"p9c {TAG} too fast"}), 429, "30 seconds")
time.sleep(31)
refusal("a pass without the tick", post(checker, f"/api/checking/p2_receipts/{bank_minus['id']}/verify", {"checked_status": "checked", "checkbox_confirmed": False,
        "comment": "TEST p9c no tick", "request_id": f"p9c {TAG} no tick"}), 400, "checkbox")
r = post(checker, f"/api/checking/p2_receipts/{bank_minus['id']}/verify", {"checked_status": "checked", "checkbox_confirmed": True, "comment": "TEST p9c pass bank cancel",
         "request_id": f"p9c {TAG} pass bank cancel"})
note("the checker passes the bank cancel", r.status_code == 200, words(r))
mine = [c for c in get(owner, "/api/employee-tracking/checks", user_id=CHECKER_ID, day=TODAY)["checks"] if c["entity_id"] == bank_minus["id"]]
note("'Kisne kya check kiya' keeps both refused tries and the pass", sorted((c["action"], c["result"]) for c in mine) == [("checked", "blocked"), ("checked", "blocked"), ("checked", "success")],
     [(c["action"], c["result"]) for c in mine])
people = get(owner, "/api/reports/operations/checking-status", period="fy")["sections"]["by_checker"]
note("Checking Status counts the checker's blocked tries", any(p["checker"] == "Step Checker" and p["blocked"] >= 2 for p in people), [(p["checker"], p["decisions"], p["blocked"]) for p in people])

# ── a deal whose every collection was cancelled can itself be cancelled ──
deal, rows = deal_of(D3)
note("D3: nothing received any more, whole 29,100 pending, four lines kept (two collections, two cancels)",
     (deal["received_total"], deal["pending_amount"], deal["status"], sorted(x["amount_received"] for x in rows)) == (0, 29100, "OPEN", [-10000, -4000, 4000, 10000]),
     (deal["received_total"], deal["pending_amount"], deal["status"], sorted(x["amount_received"] for x in rows)))
r = post(owner, f"/api/p2/deals/{D3}/cancel", {"action": "cancel_recorded_posting", "date": TODAY, "reason": "TEST p9c deal galat thi"})
note("the deal can now be cancelled (no live collection is left)", r.status_code == 200, words(r))
r = verify(checker, "p2_deals", D3, "pass deal cancel")
note("the checker passes the deal cancel", r.status_code == 200, words(r))
m4 = moved("deal cancel: nothing is receivable from this deal any more, no cash moved", m3, statement_pending=-29100)

# ── a fully collected (closed) deal opens again when its collection is cancelled ──
d4 = post(owner, "/api/p2/deals", {"deal_date": TODAY, "counterparty_party_id": SUPPLIER, "bill_amount": 1000, "commission_type": "FLAT",
          "commission_rate_or_amount": 100, "notes": f"TEST P9 closed deal {TAG}"}).json()["deal"]
full = post(owner, "/api/p2/receipts", {"p2_deal_id": d4["id"], "receipt_date": TODAY, "amount_received": 900, "mode": "upi", "bank_account_id": BANK,
            "reference_no": f"P9C-{TAG}-full"}).json()["receipt"]
deal, _ = deal_of(d4["id"])
note("D4 fully collected: CLOSED, pending 0", (deal["status"], deal["pending_amount"]) == ("CLOSED", 0), (deal["status"], deal["pending_amount"]))
refusal("a collection above what is left on a closed deal", post(owner, "/api/p2/receipts", {"p2_deal_id": d4["id"], "receipt_date": TODAY, "amount_received": 1, "mode": "upi",
        "bank_account_id": BANK}), 400, "over-receipt")
r = cancel(owner, full["id"], reason="TEST p9c UPI wapas gaya")
upi_minus = r.json()["receipt"]
deal, _ = deal_of(d4["id"])
note("its collection cancelled: D4 is OPEN again with 900 pending", r.status_code == 200 and (deal["status"], deal["pending_amount"], deal["received_total"]) == ("OPEN", 900, 0),
     (deal["status"], deal["pending_amount"], deal["received_total"]))
same("D4 waits as deal + collection + cancel", BASE + 3)
for name, module, entry in (("deal", "p2_deals", d4["id"]), ("collection", "p2_receipts", full["id"]), ("collection cancel", "p2_receipts", upi_minus["id"])):
    r = verify(checker, module, entry, f"pass d4 {name}")
    note(f"D4 {name} passed", r.status_code == 200, words(r))
same("end of D4: nothing new waits", BASE)

# ── a rejected collection leaves 'correction' once it is cancelled ──
rejected = [x for d in get(owner, "/api/p2/deals", limit=200)["deals"] for x in deal_of(d["id"])[1]
            if x["checked_status"] == "rejected" and not x.get("reversal_date") and not x.get("reverses_receipt_id")]
if not rejected:
    spare = post(owner, "/api/p2/receipts", {"p2_deal_id": d4["id"], "receipt_date": TODAY, "amount_received": 200, "mode": "cash", "cash_wallet_id": WALLET}).json()["receipt"]
    r = verify(checker, "p2_receipts", spare["id"], "reject spare", status="rejected")
    note("a fresh cash collection rejected by the checker", r.status_code == 200, words(r))
    rejected = [spare]
target = rejected[0]
_, before_corrections = counts()
r = cancel(owner, target["id"], reason="TEST p9c checker ne galat bataya, cancel")
note("the rejected collection is cancelled by the owner", r.status_code == 200, words(r))
fix = r.json()["receipt"]
box, after_corrections = counts()
note("Approval Workflow: one less under 'Correct and send again', and the cancel waits for the checker", after_corrections == before_corrections - 1
     and set(box.values()) == {BASE + 1}, f"correction {before_corrections} -> {after_corrections}, waiting {box}")
r = verify(checker, "p2_receipts", fix["id"], "pass fix")
note("the checker passes that cancel", r.status_code == 200, words(r))
same("end: nothing new of P2 waits, the five screens agree", BASE)

# ── the books ──
entries = [e for e in get(owner, "/api/reports/bank-book", from_date=TODAY, to_date=TODAY)["sections"]["entries"] if e.get("event_id") in (got["bank"]["id"], bank_minus["id"])]
note("Bank Book: the collection is a credit and its cancel a separate minus line", sorted((e["entry"], e["credit"], e["debit"]) for e in entries) == [("credit", 10000, 0), ("reversal", 0, 10000)],
     [(e["entry"], e["credit"], e["debit"], e["reference"]) for e in entries])
day = [row for seg in get(owner, "/api/reports/cash-day-book", date_from=TODAY, date_to=TODAY)["segments"] for row in seg["rows"]]
kinds = sorted((row["kind"], row["direction"], row["amount"]) for row in day if row.get("entry_no") in (bank_minus["receipt_no"],) or "P2 wapas" in row["kind"])
note("Cash Day Book: cancels show as 'P2 wapas', money out", ("P2 wapas", "out", 10000) in kinds and ("P2 wapas", "out", 4000) in kinds, kinds)
events = [e for e in get(owner, "/api/p2-reports/party-statement", party_id=SUPPLIER, date_to=TODAY)["data"] if e["deal_ref"] == d3["deal_no"]]
note("P2 Party Statement of D3: entitlement, two collections, two 'Collection cancelled', entitlement cancelled; ends at zero",
     sorted(e["event"] for e in events) == ["Actual collection", "Actual collection", "Collection cancelled", "Collection cancelled", "Net entitlement", "Uncollected entitlement cancelled"]
     and round(sum(e["net_receivable"] - e["receipt"] for e in events), 2) == 0, [(e["event"], e["net_receivable"], e["receipt"]) for e in events])
audit = get(owner, "/api/global-audit/effects", module="p2_deals", record_id=D3)
checks = {c.get("key"): c.get("status") for c in audit["reconciliation"]["checks"]}
log["audit_d3"] = checks
note("the deal's own audit: collections, cash custody and cancelled cash all tie", all(checks.get(k) == "matched" for k in ("p2-receipts", "p2-cash-custody", "p2-cash-cancel", "p2-commission")), checks)
print("DONE fails:", log["fails"], "| journal", OUT, flush=True)
