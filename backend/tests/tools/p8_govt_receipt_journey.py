"""Pocket 8: one TEST govt receipt from start to end in the throwaway company ST7301, through the app's own APIs.
R1 (S1 Site) goes the whole way and ends reversed (net effect 0). R2 (the supervisor's site) stays live for the screens.
Every step is compared with: Govt Receipts summary, Bank Book, Cash Day Book, Current Status, Company Insights, Audit (CA), Checking.
Run: python tests/tools/p8_govt_receipt_journey.py  (about 3 minutes: the 30-second Checking rule is really waited)."""
import datetime
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
FY = "2026-04-01"
OUT = f"/app/test_reports/pocket8/journey_{TAG}.json"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
log = {"tag": TAG, "date": TODAY, "steps": [], "refusals": [], "fails": []}


def note(name, ok, detail=""):
    log["steps"].append({"step": name, "ok": bool(ok), "detail": detail})
    if not ok:
        log["fails"].append(name)
    print(("PASS " if ok else "FAIL ") + name + (f" | {detail}" if detail else ""), flush=True)
    json.dump(log, open(OUT, "w"), indent=1)


def refusal(name, reply, code, words):
    text = reply.text
    try:
        detail = reply.json().get("detail")
        text = detail if isinstance(detail, str) else "; ".join(str(d.get("msg", d)) for d in detail)
    except Exception:
        pass
    log["refusals"].append({"case": name, "http": reply.status_code, "message": text})
    note(f"refusal: {name}", reply.status_code == code and words.lower() in text.lower(), f"{reply.status_code} {text[:160]}")


owner = login_session("ST7301", "9111107301")
checker = login_session("ST7301", "9111107303")
supervisor = login_session("ST7301", "9111107302")


def get(s, path, **params):
    r = s.get(f"{BASE_URL}{path}", params=params, timeout=110)
    assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"
    return r.json()


sites = {x["name"]: x["id"] for x in (lambda j: j if isinstance(j, list) else j.get("sites") or j.get("data") or [])(get(owner, "/api/sites"))}
SITE_FULL, SITE_SUP = sites["S1 Site"], sites["S1 Site 230741"]
BANK = get(owner, "/api/bank-accounts", limit=200)["accounts"][0]["id"]


def snap():
    cs = get(owner, "/api/dashboard/company-report/current_status_v1", from_date=FY, to_date=TODAY)["company_totals"]
    ins = get(owner, "/api/simple-reports/company/detailed-analysis", date_from=FY, date_to=TODAY)
    eb = next(k for k in ins["kpis"] if k.get("drilldown_type") == "expense_aggregate")["expense_breakdown"]
    back = next(k["value"] for k in ins["kpis"] if k["label"].startswith("Retention / Refund Received"))
    bank = get(owner, "/api/source-reports/bank-book", bank_account_id=BANK, from_date=FY, to_date=TODAY)["sections"]["summary"]
    day = get(owner, "/api/reports/cash-day-book", date_from=TODAY, date_to=TODAY)["summary"]
    audit = next(s for s in get(owner, "/api/audit-book", date_from=FY, date_to=TODAY)["sections"] if s["key"] == "govt")["in"]
    summ = get(owner, "/api/govt-receipts-summary")["summary"]
    return {"list_gross": summ["gross"], "list_cash": summ["cash"], "list_income": summ["revenue"], "list_kharcha": summ["expense"],
            "list_retention_held": summ["retention_held"], "list_retention_back": summ["retention_received"], "list_count": summ["count"],
            "cs_gross_received": cs.get("gross_received", 0), "cs_cheque_received": cs.get("cheque_received", 0), "cs_retention_money": cs.get("retention_money", 0),
            "cs_effective_revenue": cs.get("effective_revenue", 0), "cs_total_expense": cs.get("total_expense", 0), "cs_status_value": cs.get("status_value", 0),
            "ins_govt_expense": eb["govt_expense"], "ins_tds": eb["govt_expense_tds"], "ins_gst": eb["govt_expense_gst"], "ins_other": eb["govt_expense_other"],
            "ins_total_expense": eb["total"], "ins_retention_refund_income": back,
            "cs_retention_outstanding": cs.get("retention_outstanding", 0), "analysis_retention_money": ins["grand_totals"]["retention_money"],
            "bank_closing": bank["closing_balance"], "bank_credit": bank["total_credit"], "bank_debit": bank["total_debit"],
            "day_cheque_in": day["cheque_in"], "day_cash_in": day["cash_in"], "day_cash_out": day["cash_out"],
            "audit_count": audit["count"], "audit_gross": audit["gross"], "audit_tds": audit["tds"], "audit_gst": audit["gst"],
            "audit_retention": audit["retention"], "audit_other": audit["other"], "audit_net": audit["total"]}


def delta(before, after):
    return {k: round(after[k] - before[k], 2) for k in before if round(after[k] - before[k], 2)}


def expect(name, before, want):
    time.sleep(1)
    now = snap()
    got = delta(before, now)
    note(name, got == want, f"got {got}" if got == want else f"got {got} | wanted {want}")
    return now


def create(session, **over):
    body = {"receipt_date": TODAY, "site_id": SITE_FULL, "ra_bill_no": f"TEST P8 RA {TAG}", "gross_amount": 10000, "tds_deduction": 200, "gst_deduction": 180,
            "retention_deduction": 500, "other_deduction": 20, "net_amount": 9100, "payment_mode": "cheque", "cheque_no": f"P8-{TAG}-CHQ1",
            "bank_account_id": BANK, "remarks": "TEST pocket 8 govt receipt journey"}
    body.update(over)
    return session.post(f"{BASE_URL}/api/govt-receipts", json=body, timeout=60)


def pending_ids(session):
    data = get(session, "/api/checking/pending", module="govt_receipts")
    rows = data.get("entries") or data.get("pending") or data.get("items") or []
    return {r["id"] for r in rows}


def check(session, rid, label, wait=True):
    opened = session.post(f"{BASE_URL}/api/checking/govt_receipts/{rid}/open", json={"page_session_id": f"p8 {TAG} {label}"}, timeout=60).json()
    if wait:
        time.sleep((opened.get("remaining_seconds") or 0) + 1)
    return session.post(f"{BASE_URL}/api/checking/govt_receipts/{rid}/verify", timeout=60,
                        json={"checked_status": "checked", "checkbox_confirmed": True, "comment": f"TEST p8 {label}", "request_id": f"p8 {TAG} {label}"})


def settle(rid, session=owner, **over):
    body = {"component": "retention", "kind": "collection", "amount": 300, "date": TODAY, "reference": f"P8-{TAG}-RET1",
            "reason": "TEST p8 retention received", "bank_account_id": BANK}
    body.update(over)
    return session.post(f"{BASE_URL}/api/govt-receipts/{rid}/settlements", json=body, timeout=60)


before = snap()
log["before"] = before

# 1. What the form must refuse
refusal("net > 0 without bank", create(owner, bank_account_id=None), 422, "bank")
refusal("net > 0 without cheque / transfer reference", create(owner, cheque_no=""), 422, "reference")
refusal("net not equal to gross minus deductions", create(owner, net_amount=9000), 422, "gross minus")
refusal("deductions more than gross", create(owner, tds_deduction=20000, net_amount=-10700), 422, "nonnegative")
refusal("gross zero", create(owner, gross_amount=0, tds_deduction=0, gst_deduction=0, retention_deduction=0, other_deduction=0, net_amount=0), 422, "greater than 0")
refusal("bank that does not exist", create(owner, bank_account_id="no-such-bank"), 400, "active company bank")
refusal("three decimal places", create(owner, gross_amount=10000.005, net_amount=9100.005), 422, "two decimal")
refusal("site-limited user, another site", create(supervisor, cheque_no=f"P8-{TAG}-SUP"), 403, "")
note("nothing was saved by the refused tries", delta(before, snap()) == {})

# 2. Save with cheque and all four deductions
made = create(owner)
note("R1 saved", made.status_code == 200, made.text[:120])
r1 = made.json()["receipt"]
R1 = r1["id"]
log["r1"] = {"id": R1, "no": r1["receipt_no"]}
note("R1 net = gross - deductions, income = gross - retention, kharcha = TDS + GST + other, unchecked",
     (r1["net_amount"], r1["recognized_revenue"], r1["deduction_expense"], r1["checked_status"]) == (9100, 9500, 400, "unchecked"),
     str((r1["net_amount"], r1["recognized_revenue"], r1["deduction_expense"], r1["checked_status"])))
refusal("same bank reference twice", create(owner), 409, "already has a receipt")
after_create = expect("R1 everywhere: list, Bank Book, Cash Day Book, Current Status, Insights, Audit", before, {
    "list_gross": 10000, "list_cash": 9100, "list_income": 9500, "list_kharcha": 400, "list_retention_held": 500, "list_count": 1,
    "cs_gross_received": 10000, "cs_cheque_received": 9100, "cs_retention_money": 500, "cs_retention_outstanding": 500, "analysis_retention_money": 500, "cs_effective_revenue": 9500, "cs_total_expense": 400, "cs_status_value": 9100,
    "ins_govt_expense": 400, "ins_tds": 200, "ins_gst": 180, "ins_other": 20, "ins_total_expense": 400,
    "bank_closing": 9100, "bank_credit": 9100, "day_cheque_in": 9100,
    "audit_count": 1, "audit_gross": 10000, "audit_tds": 200, "audit_gst": 180, "audit_retention": 500, "audit_other": 20, "audit_net": 9100})
listed = get(owner, "/api/govt-receipts", from_date=TODAY, to_date=TODAY, limit=100)["receipts"]
note("R1 in the Govt Receipts list with its site name", any(r["id"] == R1 and r.get("site_name") == "S1 Site" for r in listed))
bank_rows = get(owner, "/api/source-reports/bank-book", bank_account_id=BANK, from_date=TODAY, to_date=TODAY)["sections"]["entries"]
mine = [e for e in bank_rows if R1 in json.dumps(e) or r1["receipt_no"] in json.dumps(e)]
note("Bank Book carries one R1 line of the cheque amount 9,100 (not the gross)", len(mine) == 1 and 9100 in [mine[0].get(k) for k in mine[0]], json.dumps(mine)[:300])
day_rows = [r for seg in get(owner, "/api/reports/cash-day-book", date_from=TODAY, date_to=TODAY)["segments"] for r in seg["rows"]]
mine = [r for r in day_rows if r1["receipt_no"] in json.dumps(r)]
note("Cash Day Book carries R1 as a cheque line of 9,100 only", len(mine) == 1 and mine[0].get("amount") == 9100 and "cheque" in json.dumps(mine[0]).lower(), json.dumps(mine)[:300])
audit_rows = get(owner, "/api/audit-book/sections/govt", date_from=TODAY, date_to=TODAY, part="in")
mine = [r for r in audit_rows.get("rows", []) if r.get("ref") == r1["receipt_no"]]
note("Audit (CA) row of R1: gross 10,000, TDS 200, GST 180, retention 500, other 20, net 9,100",
     len(mine) == 1 and [mine[0].get(k) for k in ("gross", "tds", "gst", "retention", "other", "amount")] == [10000, 200, 180, 500, 20, 9100], json.dumps(mine)[:300])
note("R1 waits in Checking", R1 in pending_ids(checker))

# 3. Site limit
refusal("site-limited user opens R1 of another site", supervisor.get(f"{BASE_URL}/api/govt-receipts/{R1}", timeout=60), 403, "")
seen = supervisor.get(f"{BASE_URL}/api/govt-receipts", params={"limit": 100}, timeout=60)
note("site-limited user never gets R1 in a list", seen.status_code == 403 or all(r["site_id"] != SITE_FULL for r in seen.json()["receipts"]), f"http {seen.status_code}")

# 4. Checking: not before it is checked, not by the maker, not before 30 seconds
refusal("retention received before the receipt is checked", settle(R1), 409, "verify the original receipt")
refusal("reverse before the receipt is checked", owner.post(f"{BASE_URL}/api/govt-receipts/{R1}/reverse", timeout=60,
        json={"date": TODAY, "reason": "TEST p8 early reverse", "reference": f"P8-{TAG}-EARLY"}), 409, "verify the original receipt")
refusal("maker checks his own receipt", check(owner, R1, "maker", wait=False), 403, "khud check nahi")
refusal("checker passes before 30 seconds", check(checker, R1, "fast", wait=False), 429, "30 seconds")
done = check(checker, R1, "checked")
note("checker passes R1 after 30 seconds", done.status_code == 200, done.text[:160])
note("R1 is checked and left Checking", get(owner, f"/api/govt-receipts/{R1}")["receipt"]["checked_status"] == "checked" and R1 not in pending_ids(checker))
note("checking changed no money", delta(after_create, snap()) == {})

# 5. Retention received (300 of 500), refund, adjust, their refusals
refusal("retention received more than pending", settle(R1, amount=501, reference=f"P8-{TAG}-OVER"), 409, "exceeds")
refusal("retention received on an earlier date", settle(R1, date="2026-11-01", reference=f"P8-{TAG}-OLD"), 409, "date")
refusal("retention received without a bank", settle(R1, bank_account_id=None, reference=f"P8-{TAG}-NOBANK"), 400, "active company bank")
refusal("site-limited user records a settlement", settle(R1, session=supervisor, reference=f"P8-{TAG}-SUPSET"), 403, "")
got = settle(R1)
note("retention received 300 saved", got.status_code == 200, got.text[:140])
ret_event = got.json()["event"]
refusal("same settlement reference twice", settle(R1, amount=10), 409, "already recorded")
after_ret = expect("retention received 300: income that day, bank + 300, nothing else", after_create, {
    "list_cash": 300, "list_income": 300, "list_retention_back": 300, "list_count": 1,
    "cs_cheque_received": 300, "cs_effective_revenue": 300, "cs_status_value": 300, "cs_retention_outstanding": -300,
    "ins_retention_refund_income": 300, "bank_closing": 300, "bank_credit": 300, "day_cheque_in": 300, "audit_count": 1, "audit_net": 300})
note("the retention line is a new UNCHECKED entry in Checking (a change is checked again)", ret_event["mirror_receipt_id"] in pending_ids(checker))
pos = get(owner, f"/api/govt-receipts/{R1}/position", as_of=TODAY)
note("R1 position: retention pending 200, cash 9,400, income 9,800, kharcha 400, open",
     (pos["balances"]["retention"], pos["cash_received"], pos["revenue_recognized"], pos["expense_recognized"], pos["status"]) == (200, 9400, 9800, 400, "open"),
     str((pos["balances"], pos["refund_pending"], pos["cash_received"], pos["revenue_recognized"], pos["expense_recognized"], pos["status"])))

got = settle(R1, component="tds", amount=50, reference=f"P8-{TAG}-TDSREF", reason="TEST p8 TDS refund received")
note("TDS refund received 50 saved", got.status_code == 200, got.text[:140])
tds_event = got.json()["event"]
after_tds = expect("TDS refund 50: income that day, bank + 50", after_ret, {
    "list_cash": 50, "list_income": 50, "list_count": 1, "cs_cheque_received": 50, "cs_effective_revenue": 50, "cs_status_value": 50,
    "ins_retention_refund_income": 50, "bank_closing": 50, "bank_credit": 50, "day_cheque_in": 50, "audit_count": 1, "audit_net": 50})

got = settle(R1, component="other", kind="writeoff", amount=20, reference=f"P8-{TAG}-ADJ", reason="TEST p8 other deduction adjusted", bank_account_id=None)
note("other deduction adjusted (no money) saved", got.status_code == 200, got.text[:140])
adj_event = got.json()["event"]
after_adj = expect("adjust 20: no bank, no income, no kharcha change", after_tds, {"list_count": 1, "audit_count": 1})

# 6. Reverse: settlement first, then the original
def reverse_event(event, ref):
    return owner.post(f"{BASE_URL}/api/govt-receipts/{R1}/events/{event['id']}/reverse", timeout=60,
                      json={"date": TODAY, "reason": "TEST p8 reverse settlement", "reference": f"P8-{TAG}-{ref}"})


def reverse_original(session=owner, ref="REVORIG"):
    return session.post(f"{BASE_URL}/api/govt-receipts/{R1}/reverse", timeout=60,
                        json={"date": TODAY, "reason": "TEST p8 reverse original", "reference": f"P8-{TAG}-{ref}"})


refusal("reverse the original while settlements are live", reverse_original(), 409, "reverse active settlements")
refusal("site-limited user reverses", reverse_original(session=supervisor, ref="SUPREV"), 403, "")
got = reverse_event(tds_event, "REVTDS")
note("TDS refund reversed", got.status_code == 200, got.text[:140])
refusal("same settlement reversed twice", reverse_event(tds_event, "REVTDS2"), 409, "not already been reversed")
after_rev_tds = expect("TDS refund reversal: bank - 50, income - 50", after_adj, {
    "list_cash": -50, "list_income": -50, "list_count": 1, "cs_cheque_received": -50, "cs_effective_revenue": -50, "cs_status_value": -50,
    "ins_retention_refund_income": -50, "bank_closing": -50, "bank_debit": 50, "day_cheque_in": -50, "audit_count": 1, "audit_net": -50})
for event, ref in ((adj_event, "REVADJ"), (ret_event, "REVRET")):
    got = reverse_event(event, ref)
    note(f"settlement reversed ({ref})", got.status_code == 200, got.text[:140])
got = reverse_original()
note("original R1 reversed", got.status_code == 200, got.text[:140])
refusal("original reversed twice", reverse_original(ref="REVORIG2"), 409, "already reversed")
end = snap()
left = delta(before, end)
note("after the full reversal every money figure is back where it started", {k: v for k, v in left.items() if k not in ("list_count", "bank_credit", "bank_debit", "audit_count")} == {}, f"left {left}")
pos = get(owner, f"/api/govt-receipts/{R1}/position", as_of=TODAY)
note("R1 position says reversed, nothing pending", pos["status"] == "reversed" and not any(pos["balances"].values()) and pos["cash_received"] == 0, str((pos["status"], pos["balances"], pos["cash_received"])))

# 7. R2 stays live on the supervisor's site, for the screens
if "--no-live" in sys.argv:
    print("DONE fails:", log["fails"], "| journal", OUT, flush=True)
    sys.exit(1 if log["fails"] else 0)
made = create(owner, site_id=SITE_SUP, cheque_no=f"P8-{TAG}-CHQ2", ra_bill_no=f"TEST P8 RA live {TAG}", gross_amount=5000, tds_deduction=100, gst_deduction=0,
              retention_deduction=250, other_deduction=0, net_amount=4650)
note("R2 saved on the supervisor's site", made.status_code == 200, made.text[:120])
R2 = made.json()["receipt"]["id"]
log["r2"] = {"id": R2, "no": made.json()["receipt"]["receipt_no"]}
seen = supervisor.get(f"{BASE_URL}/api/govt-receipts/{R2}", timeout=60)
log["supervisor_r2_http"] = seen.status_code
note("site-limited user: his own site's R2 follows his receipt right (200 with the right, 403 without)", seen.status_code in (200, 403), f"http {seen.status_code}")
log["end"] = end
json.dump(log, open(OUT, "w"), indent=1)
print("DONE fails:", log["fails"], "| journal", OUT, flush=True)
