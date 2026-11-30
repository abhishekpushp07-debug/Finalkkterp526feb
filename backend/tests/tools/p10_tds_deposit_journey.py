"""Pocket 10: "Individual TDS deposited" proved with a real entry, in the throwaway company ST7301, through the app's own APIs.
Route used = the one on screen: challan -> supplier invoice (bill) -> "Tax withheld" on the bill -> Checking -> "Remit tax" on the bill.
Every place that shows the deposit is read before and after each step. About 5 minutes (the 30-second checking rule is really waited)."""
import datetime
import io
import json
import os
import re
import sys
import time
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
YESTERDAY = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=1)).isoformat()
FY = "2026-04-01"
OUT = f"/app/test_reports/pocket10/journey_{TAG}.json"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
log = {"tag": TAG, "date": TODAY, "steps": [], "refusals": [], "fails": [], "seen": {}}
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site


def note(name, ok, detail=""):
    log["steps"].append({"step": name, "ok": bool(ok), "detail": str(detail)[:900]})
    if not ok:
        log["fails"].append(name)
    print(("PASS " if ok else "FAIL ") + name + (f" | {str(detail)[:330]}" if detail != "" else ""), flush=True)
    json.dump(log, open(OUT, "w"), indent=1, default=str)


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


owner, checker, supervisor = login_session("ST7301", "9111107301"), login_session("ST7301", "9111107303"), login_session("ST7301", "9111107302")


def get(s, path, **params):
    r = s.get(f"{BASE_URL}{path}", params=params, timeout=110)
    assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"
    return r.json()


def post(s, path, body=None):
    return s.post(f"{BASE_URL}{path}", json=body, timeout=110)


def made(reply, what):
    assert reply.status_code == 200, f"{what}: {reply.status_code} {reply.text[:300]}"
    return reply.json()


# ── masters (made once, reused by later runs) ──
unit = next(u for u in get(owner, "/api/masters/units")["units"] if u["symbol"] == "bag")
cats = get(owner, "/api/masters/item-categories")
cat = next((c for c in (cats.get("categories") or cats.get("data") or []) if c["name"] == "TEST P10 Material"), None) or \
    made(post(owner, "/api/masters/item-categories", {"name": "TEST P10 Material", "unit_ids": [unit["id"]]}), "category")["category"]
items = get(owner, "/api/items", search="TEST P10 Cement", limit=20)
item = next((i for i in (items if isinstance(items, list) else items.get("items") or items.get("data") or []) if i["name"] == "TEST P10 Cement"), None)
if not item:
    item = made(post(owner, "/api/items", {"name": "TEST P10 Cement", "category_id": cat["id"]}), "item")
    item = item.get("item", item)
party = next((p for p in get(owner, "/api/parties", search="TEST P10 TDS Supplier", limit=20)["data"] if p["name"] == "TEST P10 TDS Supplier"), None) or \
    made(post(owner, "/api/parties", {"name": "TEST P10 TDS Supplier", "party_type": "supplier", "item_category_ids": [cat["id"]], "pan": "AAAPT1010T",
                                      "opening_balance": 0, "opening_balance_type": "cr"}), "party")["party"]
PARTY = party["id"]
BANK = get(owner, "/api/bank-accounts", limit=200)["accounts"][0]
BANK_ID, BANK_NAME = BANK["id"], f"{BANK['bank_name']} {BANK['account_no'][-4:]}"


def section(book, key):
    return next(s for s in book["sections"] if s["key"] == key)


def snap():
    """Every place where a TDS deposit should (or should not) show as money."""
    bank = get(owner, "/api/reports/bank-book", from_date=FY, to_date=TODAY)["sections"]
    audit = get(owner, "/api/audit-book", date_from=FY, date_to=TODAY)
    other = get(owner, "/api/audit-book/sections/other_out", date_from=FY, date_to=TODAY)
    ca = get(owner, "/api/ca-book/reports", date_from=FY, date_to=TODAY)
    blocks = [b for b in section(ca, "tds_balance")["blocks"] if b]
    tiles = {t["label"]: t["value"] for b in blocks if b.get("type") == "tiles" for t in b["items"]}
    left = next((m for b in blocks if b.get("type") == "note" for m in [re.search(r"Not counted above: ([\d,]+) bill", b["text"])] if m), None)
    log["seen"]["tds_sheet_note"] = next((b["text"] for b in blocks if b.get("type") == "note" and "Not counted above" in b["text"]), "")
    ledger = get(owner, f"/api/ledgers/{PARTY}")["summary"]
    sup = get(owner, "/api/simple-reports/suppliers/transactions", date_from=FY, date_to=TODAY, supplier_ids=PARTY)["sections"]["summary"]
    bridge = get(owner, "/api/reports/financial/tax-summary", from_date=FY, to_date=TODAY)["sections"]["summary"]
    labels = {"Total Expense (Bills + Payments + Other Cost)": "cost_total_expense", "Total Supplier Bills (excl. Transfer)": "supplier_aggregate",
              "Total Dues (All Party Types)": "total_party_dues"}
    kpis = {labels[k["label"]]: k["value"] for k in get(owner, "/api/simple-reports/company/detailed-analysis", date_from=FY, date_to=TODAY)["kpis"] if k["label"] in labels}
    tally = get(owner, "/api/ca-book/tally", date_from=FY, date_to=TODAY)
    dues = get(owner, "/api/dues-advance-book", party_ids=PARTY)["summary"]
    return {
        "bank_closing": bank["by_bank"][0]["closing"], "bank_book_tds_lines": round(sum(e["debit"] for e in bank["entries"] if e["source"] == "Individual TDS deposited"), 2),
        "audit_tds_deposited": next((k["total"] for k in other["totals"]["by_kind"] if k["kind"] == "Individual TDS deposited"), 0), "audit_paid_from_bank": audit["summary"]["paid_bank"],
        "audit_bank_net": audit["bank_check"]["audit_net"], "bank_book_net": audit["bank_check"]["book_net"], "audit_bills": audit["summary"]["bills"],
        "ca_tds_cut": tiles["Individual TDS we cut"], "ca_tds_deposited": tiles["Individual TDS deposited"], "ca_tds_to_deposit": tiles["Individual TDS still to deposit"],
        "ledger_closing": ledger["closing_balance"], "ledger_tds_due": ledger["withholding_due"],
        "supplier_report_liability": sup["closing_supplier_liability"], "supplier_report_tds_deposited": sup["period_tax_remitted"], "supplier_report_tds_due": sup["closing_tax_due"],
        "tax_report_tds_cut": bridge["period_withholding"], "tax_report_tds_deposited": bridge["period_tax_remitted"], "tax_report_tds_due": bridge["tax_due"],
        "total_expense": kpis["cost_total_expense"], "supplier_bills": kpis["supplier_aggregate"], "total_party_dues_card": kpis["total_party_dues"],
        "dues_book_party_dues": dues["dues"], "tally_vouchers": tally["counts"]["vouchers"], "tally_debit": tally["debit"],
        "tally_tds_payable_uses": next((x["uses"] for x in tally["ledgers"] if x["key"] == "tds_payable"), 0),
        "tds_sheet_left_out_bills": int(left.group(1).replace(",", "")) if left else 0,
    }, {"audit_bank_matches": audit["bank_check"]["matches"], "tally_balanced": tally["balanced"]}


def moved(name, before, **want):
    now, flags = snap()
    got = {k: round(now[k] - before[k], 2) for k in now}
    expect = {k: want.get(k, 0) for k in now}
    note(name, got == expect and all(flags.values()), f"moved {({k: v for k, v in got.items() if v})} | wanted {({k: v for k, v in expect.items() if v})} | {flags}")
    return now


def verify(session, module, entry, label, status="checked", wait=True):
    opened = post(session, f"/api/checking/{module}/{entry}/open", {"page_session_id": f"p10 {TAG} {label}"}).json()
    if wait:
        time.sleep((opened.get("remaining_seconds") or 0) + 1)
    return post(session, f"/api/checking/{module}/{entry}/verify", {"checked_status": status, "checkbox_confirmed": True, "comment": f"TEST p10 {label}",
                "request_id": f"p10 {TAG} {label}"})


def waiting(entry_id):
    return [e for e in get(checker, "/api/checking/pending")["entries"] if e["id"] == entry_id]


def bill_with_tds(label, amount, tds, audit):
    """The screen's own route: challan -> approve -> supplier invoice -> 'Tax withheld' typed on the bill."""
    qty, rate = amount // 100, 100
    challan = made(post(owner, "/api/challans", {"challan_date": TODAY, "site_id": SITE, "party_id": PARTY, "party_type": "supplier", "company_challan_no": f"P10-{label}-{TAG}",
                        "vehicle_no": "UP32 TS 1010", "remarks": f"TEST P10 TDS {label} {TAG}", "grand_total": amount,
                        "line_items": [{"item_id": item["id"], "item_name": item["name"], "unit": unit["symbol"], "quantity": qty, "rate": rate, "amount": amount}]}), "challan")["challan"]
    made(post(owner, f"/api/challans/{challan['id']}/approve"), "approve")
    bill = made(post(owner, "/api/bills/invoice-group/create", {"party_id": PARTY, "challan_ids": [challan["id"]], "bill_date": TODAY, "supplier_invoice_no": f"P10INV-{label}-{TAG}",
                     "remarks": f"TEST P10 TDS {label} {TAG}"}), "invoice")["bills"][0]
    full = get(owner, f"/api/bills/{bill['id']}")["bill"]
    keep = ("bill_date", "bill_type", "site_id", "party_id", "party_type", "source_challan_id", "line_items", "subtotal", "discount_type", "discount_value", "discount_amount",
            "transport_charge", "labour_charge", "other_charge", "gst_percent", "gst_amount", "tax_amount", "total_amount", "grand_total", "due_date", "remarks", "supplier_invoice_no")
    body = {**{k: full[k] for k in keep if full.get(k) is not None}, "withholding_amount": tds, "is_audit": audit}
    r = owner.put(f"{BASE_URL}/api/bills/{bill['id']}", json=body, timeout=110)
    assert r.status_code == 200, f"bill edit: {r.status_code} {r.text[:300]}"
    return challan, get(owner, f"/api/bills/{bill['id']}")["bill"]


def deposit(session, bill_id, amount, ref, day=TODAY, reason="TEST p10 TDS challan jama", bank=None):
    return post(session, f"/api/supplier-settlements/bills/{bill_id}/withholding-remittances",
                {"effective_date": day, "amount": amount, "reason": reason, "bank_account_id": bank or BANK_ID, "reference": ref})


def position(bill_id):
    return get(owner, f"/api/supplier-settlements/bills/{bill_id}/position")


s0, flags0 = snap()
log["seen"]["start"] = {**s0, **flags0}
note("before: Audit's bank total is the Bank Book's, Tally file balances", all(flags0.values()), flags0)

# ── 1. a supplier bill of 10,000 with TDS 200, shown to the Govt (In Audit) ──
challan, bill = bill_with_tds("A", 10000, 200, True)
B1 = bill["id"]
log["bill_a"] = {"id": B1, "no": bill["bill_no"], "challan": challan["challan_no"]}
note("bill: 10,000 with TDS 200 saved, party is owed 9,800, In Audit, unchecked",
     (bill["grand_total"], bill["withholding_amount"], bill["party_liability_amount"], bill.get("is_audit"), bill["checked_status"]) == (10000, 200, 9800, True, "unchecked"),
     (bill["bill_no"], bill["grand_total"], bill["withholding_amount"], bill.get("party_liability_amount"), bill.get("is_audit"), bill["checked_status"]))
# The old "Total Party Dues" card is bills minus payments: it does not take the TDS off, so it moves by the whole bill. Owner's rule: that card is not changed; the gap is written down.
s1 = moved("the bill: expense +10,000, party dues +9,800 (ledger, supplier report, Dues Book), TDS to deposit +200; no bank money moved; the Total Party Dues card +9,800 (bill TDS taken off since 2026-11-30)", s0,
           audit_bills=10000, ca_tds_cut=200, ca_tds_to_deposit=200,
           ledger_closing=9800, ledger_tds_due=200, supplier_report_liability=9800, supplier_report_tds_due=200, tax_report_tds_cut=200, tax_report_tds_due=200,
           total_expense=10000, supplier_bills=10000, total_party_dues_card=9800, dues_book_party_dues=9800, tally_vouchers=1, tally_debit=10000, tally_tds_payable_uses=1)
log["seen"]["card_vs_ledger_after_bill_a"] = {"card_moved": round(s1["total_party_dues_card"] - s0["total_party_dues_card"], 2), "ledger_moved": round(s1["ledger_closing"] - s0["ledger_closing"], 2)}
note("the Total Party Dues card moves exactly like his ledger (bill TDS 200 is not owed to him)",
     round((s1["total_party_dues_card"] - s0["total_party_dues_card"]) - (s1["ledger_closing"] - s0["ledger_closing"]), 2) == 0, log["seen"]["card_vs_ledger_after_bill_a"])
refusal("TDS deposit before the bill is checked", deposit(owner, B1, 120, f"P10-CHLN-{TAG}-1"), 409, "waiting in checking")
for name, module, entry in (("challan", "challans", challan["id"]), ("bill", "bills", B1)):
    r = verify(checker, module, entry, f"pass {name} A")
    note(f"{name} passed by the checker", r.status_code == 200, words(r))

# ── 2. refusals ──
refusal("the checker (no payment right) deposits TDS", deposit(checker, B1, 120, f"P10-CHLN-{TAG}-1"), 403, "")
refusal("a site supervisor deposits TDS", deposit(supervisor, B1, 120, f"P10-CHLN-{TAG}-1"), 403, "")
refusal("deposit more than the TDS cut on the bill", deposit(owner, B1, 200.01, f"P10-CHLN-{TAG}-1"), 409, "more than")
refusal("deposit dated before the bill", deposit(owner, B1, 120, f"P10-CHLN-{TAG}-1", day=YESTERDAY), 400, "before the bill date")
refusal("deposit without a challan reference", deposit(owner, B1, 120, "x"), 422, "at least 3")
refusal("deposit without a reason", deposit(owner, B1, 120, f"P10-CHLN-{TAG}-1", reason="x"), 422, "at least 5")
refusal("deposit from a bank account that does not exist", deposit(owner, B1, 120, f"P10-CHLN-{TAG}-1", bank="no-such-bank"), 400, "valid company bank")
refusal("deposit of zero", deposit(owner, B1, 0, f"P10-CHLN-{TAG}-1"), 422, "greater than 0")
s1 = moved("refused tries wrote nothing", s1)

# ── 3. first deposit: 120 ──
r = deposit(owner, B1, 120, f"P10-CHLN-{TAG}-1")
note("TDS 120 deposited from the bank", r.status_code == 200, words(r) if r.status_code != 200 else r.json()["message"])
d1 = r.json()["remittance"]
s2 = moved("deposit 120: bank -120, 'TDS deposited' +120 everywhere, TDS to deposit -120; expense and party dues untouched", s1, bank_closing=-120, bank_book_tds_lines=120,
           audit_tds_deposited=120, audit_paid_from_bank=120, audit_bank_net=-120, bank_book_net=-120, ca_tds_deposited=120, ca_tds_to_deposit=-120, ledger_tds_due=-120,
           supplier_report_tds_deposited=120, supplier_report_tds_due=-120, tax_report_tds_deposited=120, tax_report_tds_due=-120, tally_vouchers=1, tally_debit=120,
           tally_tds_payable_uses=1)
p = position(B1)
note("the bill itself: TDS 200, deposited 120, still to deposit 80, back to unchecked",
     (p["position"]["withholding_amount"], p["position"]["withholding_remitted"], p["position"]["withholding_due"], p["checked_status"]) == (200, 120, 80, "unchecked"),
     (p["position"]["withholding_remitted"], p["position"]["withholding_due"], p["checked_status"]))
w = waiting(B1)
note("the bill waits in Checking again after the deposit", len(w) == 1 and w[0]["_module"] == "bills", [(e.get("_label"), e.get("_ref"), e.get("_amount")) for e in w])
refusal("the person who deposited passes the bill himself", verify(owner, "bills", B1, "self", wait=False), 403, "khud check nahi")
window = get(checker, f"/api/checking/bills/{B1}/detail")["bill"]
log["seen"]["checker_window_after_deposit"] = {k: window.get(k) for k in ("bill_no", "grand_total", "withholding_amount", "correction_reason", "checked_status", "updated_at")}
note("the checker's window names why the bill came back", window.get("correction_reason") == "TEST p10 TDS challan jama", window.get("correction_reason"))
refusal("another deposit while the bill waits for the checker", deposit(owner, B1, 80, f"P10-CHLN-{TAG}-2"), 409, "waiting in checking")
r = verify(checker, "bills", B1, "pass bill A after deposit 1")
note("the checker passes the bill again", r.status_code == 200, words(r))
refusal("the same challan reference used twice on the same bank", deposit(owner, B1, 80, f"P10-CHLN-{TAG}-1"), 409, "already used")
refusal("deposit above what is left (81 of 80)", deposit(owner, B1, 81, f"P10-CHLN-{TAG}-2"), 409, "more than")

# ── 4. second deposit: the remaining 80 ──
r = deposit(owner, B1, 80, f"P10-CHLN-{TAG}-2")
note("the remaining TDS 80 deposited", r.status_code == 200, words(r))
d2 = r.json()["remittance"]
s3 = moved("deposit 80: bank -80, 'TDS deposited' +80 everywhere, nothing left to deposit", s2, bank_closing=-80, bank_book_tds_lines=80, audit_tds_deposited=80,
           audit_paid_from_bank=80, audit_bank_net=-80, bank_book_net=-80, ca_tds_deposited=80, ca_tds_to_deposit=-80, ledger_tds_due=-80, supplier_report_tds_deposited=80,
           supplier_report_tds_due=-80, tax_report_tds_deposited=80, tax_report_tds_due=-80, tally_vouchers=1, tally_debit=80, tally_tds_payable_uses=1)
refusal("a deposit when nothing is left", deposit(owner, B1, 1, f"P10-CHLN-{TAG}-3"), 409, "more than")
r = verify(checker, "bills", B1, "pass bill A after deposit 2")
note("the checker passes the bill after the second deposit", r.status_code == 200 and not waiting(B1), words(r))
p = position(B1)["position"]
note("the bill: TDS 200 = deposited 200, 0 left; the party is still owed 9,800 (TDS is not a payment to the party)",
     (p["withholding_remitted"], p["withholding_due"], p["outstanding_amount"], p["closed"]) == (200, 0, 9800, False), p)

# ── 5. line by line: the same two deposits in every book ──
REFS = {d1["id"]: (f"P10-CHLN-{TAG}-1", 120), d2["id"]: (f"P10-CHLN-{TAG}-2", 80)}
lines = [e for e in get(owner, "/api/reports/bank-book", from_date=TODAY, to_date=TODAY)["sections"]["entries"] if e.get("event_id") in REFS]
note("Bank Book: two debit lines 'TDS deposited' with the challan references, linked to the bill",
     sorted((e["source"], e["reference"], e["debit"], e["credit"], e["source_id"]) for e in lines) == sorted(("Individual TDS deposited", ref, amt, 0, B1) for ref, amt in REFS.values()),
     [(e["source"], e["reference"], e["debit"], e.get("party")) for e in lines])
rows = [x for x in get(owner, "/api/audit-book/sections/other_out", date_from=TODAY, date_to=TODAY)["rows"] if x["id"] in REFS]
log["seen"]["audit_rows"] = rows
note("Audit (CA) 'FD placed and TDS deposited': the two deposits, same references, amounts, bank and party",
     sorted((x["kind"], x["ref"], x["amount"], x["mode"], x["bank"], x["party"], x["date"]) for x in rows) ==
     sorted(("Individual TDS deposited", ref, amt, "Bank", BANK_NAME, "TEST P10 TDS Supplier", TODAY) for ref, amt in REFS.values()),
     [(x["kind"], x["ref"], x["amount"], x["mode"], x["bank"], x["party"], x["site"]) for x in rows])
ca = get(owner, "/api/ca-book/reports", date_from=FY, date_to=TODAY)
tables = {b["title"]: b for b in section(ca, "tds_balance")["blocks"] if b and b.get("type") == "table"}
mine = [x for x in tables["Party-wise"]["rows"] if x["party"] == "TEST P10 TDS Supplier"]
log["seen"]["ca_party_row"] = mine
paid = [x for x in tables.get("Individual TDS deposited in this period", {}).get("rows", []) if x["ref"] in [v[0] for v in REFS.values()]]
note("CA Master Book 'TDS with Govt': the two deposits are listed with bill number, party and bank",
     sorted((x["ref"], x["amount"], x["bill_no"], x["party"], x["bank"], x["date"]) for x in paid) ==
     sorted((ref, amt, bill["bill_no"], "TEST P10 TDS Supplier", BANK_NAME, TODAY) for ref, amt in REFS.values()), paid)
entries = [e for e in get(owner, f"/api/ledgers/{PARTY}", from_date=TODAY, to_date=TODAY)["entries"] if e.get("event_id") in REFS]
log["seen"]["ledger_rows"] = entries
note("Supplier ledger: two 'tax remitted' lines of 120 and 80 that do not change what the party is owed",
     sorted((e["type"], e["effect_amount"], e["debit"], e["credit"]) for e in entries) == [("tax_remittance", 80, 0, 0), ("tax_remittance", 120, 0, 0)],
     [(e["type"], e["ref_no"], e.get("effect_amount"), e["debit"], e["credit"], e["description"]) for e in entries])
events = [e for e in get(owner, "/api/reports/financial/tax-summary", from_date=TODAY, to_date=TODAY)["sections"]["supplier_tax_events"] if e.get("bill_no") == bill["bill_no"]]
log["seen"]["tax_report_events"] = events
note("Tax report: the two deposits of this bill, each as bank money out and no new cost",
     sorted((e["type"], e["amount"], e["cash_effect"], e["cost_effect"]) for e in events) == [("withholding_remittance", 80, -80, 0), ("withholding_remittance", 120, -120, 0)],
     [(e["type"], e["amount"], e.get("cash_effect"), e.get("cost_effect")) for e in events])

# ── 6. the CA's files ──
r = owner.get(f"{BASE_URL}/api/ca-book/tally/file", params={"date_from": TODAY, "date_to": TODAY}, timeout=110)
xml = zipfile.ZipFile(io.BytesIO(r.content)).read("2_Tally_Vouchers.xml").decode() if r.status_code == 200 else ""
found = {}
for rid, (ref, amt) in REFS.items():
    m = re.search(r'<VOUCHER REMOTEID="sitepe-[^"]*-other_out-' + rid + r'".*?</VOUCHER>', xml, re.S)
    found[ref] = sorted(re.findall(r"<LEDGERNAME>(.*?)</LEDGERNAME>.*?<AMOUNT>(-?[\d.]+)</AMOUNT>", m.group(0), re.S)) if m else None
log["seen"]["tally_vouchers"] = found
note("Tally file: each deposit is a Payment voucher, TDS Payable debit = bank credit",
     r.status_code == 200 and all(found[ref] and sorted(float(a) for _, a in found[ref]) == [-amt, amt] and any(n == "TDS Payable" and float(a) == -amt for n, a in found[ref])
                                  for ref, amt in REFS.values()), found)
purchase = re.search(r'<VOUCHER REMOTEID="sitepe-[^"]*-bills-' + B1 + r'".*?</VOUCHER>', xml, re.S)
legs = sorted(re.findall(r"<LEDGERNAME>(.*?)</LEDGERNAME>.*?<AMOUNT>(-?[\d.]+)</AMOUNT>", purchase.group(0), re.S)) if purchase else None
note("Tally file: the bill's Purchase voucher credits the party 9,800 and TDS Payable 200 (so TDS Payable ends at zero after both deposits)",
     bool(legs) and ("TDS Payable", "200.00") in legs and ("TEST P10 TDS Supplier", "9800.00") in legs, legs)
r = owner.get(f"{BASE_URL}/api/ca-book/files/excel", params={"date_from": FY, "date_to": TODAY}, timeout=110)
hits = {}
if r.status_code == 200:
    import openpyxl
    for sheet in openpyxl.load_workbook(io.BytesIO(r.content), data_only=True).worksheets:
        for row in sheet.iter_rows(values_only=True):
            cells = [c for c in row if c is not None]
            for ref, amt in REFS.values():
                if ref in cells:
                    hits.setdefault(ref, []).append((sheet.title, amt in cells))
log["seen"]["excel_hits"] = hits
note("CA Excel: each deposit is in the file with its amount",
     r.status_code == 200 and all(hits.get(ref) and all(ok for _, ok in hits[ref]) for ref, _ in REFS.values()), hits)
log["seen"]["end_of_bill_a"] = s3

# ── 7. a bill with TDS that is NOT In Audit (no GST, Audit switch off), then its switch is turned ON ──
challan2, bill2 = bill_with_tds("B", 5000, 50, False)
B2 = bill2["id"]
log["bill_b"] = {"id": B2, "no": bill2["bill_no"], "is_audit": bill2.get("is_audit")}
s4 = moved("a non-audit bill of 5,000 with TDS 50: expense and party dues (+4,950) move; Audit, the TDS sheet and Tally leave it out, and the TDS sheet says so; old card +5,000", s3,
           ledger_closing=4950, ledger_tds_due=50, supplier_report_liability=4950, supplier_report_tds_due=50, tax_report_tds_cut=50, tax_report_tds_due=50, total_expense=5000,
           supplier_bills=5000, total_party_dues_card=4950, dues_book_party_dues=4950, tds_sheet_left_out_bills=1)
for name, module, entry in (("challan", "challans", challan2["id"]), ("bill", "bills", B2)):
    r = verify(checker, module, entry, f"pass {name} B")
    note(f"non-audit {name} passed by the checker", r.status_code == 200, words(r))
r = deposit(owner, B2, 50, f"P10-CHLN-{TAG}-B")
note("TDS 50 of the non-audit bill deposited from the bank", r.status_code == 200, words(r))
s5 = moved("its deposit of 50: Bank Book and Audit show it (it is bank money); the TDS sheet does not count it while the bill is not In Audit", s4, bank_closing=-50,
           bank_book_tds_lines=50, audit_tds_deposited=50, audit_paid_from_bank=50, audit_bank_net=-50, bank_book_net=-50, ledger_tds_due=-50, supplier_report_tds_deposited=50,
           supplier_report_tds_due=-50, tax_report_tds_deposited=50, tax_report_tds_due=-50, tally_vouchers=1, tally_debit=50, tally_tds_payable_uses=1)
said = log["seen"]["tds_sheet_note"]
note("the TDS sheet itself explains the gap: bills left out, their TDS and what was deposited on them", "not In Audit" in said and "deposit" in said and "50" in said, said)
ca = get(owner, "/api/ca-book/reports", date_from=FY, date_to=TODAY)
fix = [x for b in section(ca, "summary")["blocks"] if b and b.get("type") == "bullets" for x in b.get("items") or [] if "TDS" in str(x)]
note("the CA book's 'To put right' list names the bill with TDS that is not In Audit", bool(fix), fix)
full = get(owner, f"/api/bills/{B2}")["bill"]
keep = ("bill_date", "bill_type", "site_id", "party_id", "party_type", "source_challan_id", "line_items", "subtotal", "discount_type", "discount_value", "discount_amount",
        "transport_charge", "labour_charge", "other_charge", "gst_percent", "gst_amount", "tax_amount", "total_amount", "grand_total", "due_date", "remarks", "supplier_invoice_no",
        "withholding_amount", "retention_amount")
r = owner.put(f"{BASE_URL}/api/bills/{B2}", json={**{k: full[k] for k in keep if full.get(k) is not None}, "is_audit": True}, timeout=110)
note("the bill's Audit switch is turned ON by editing the bill (allowed after the deposit: no amount changed)", r.status_code == 200, words(r))
s6 = moved("switch ON: the TDS sheet now counts TDS cut 50 and TDS deposited 50, its note goes, Audit gets the bill and Tally its purchase voucher; no money moved", s5,
           audit_bills=5000, ca_tds_cut=50, ca_tds_deposited=50, tally_vouchers=1, tally_debit=5000, tally_tds_payable_uses=1, tds_sheet_left_out_bills=-1)
note("after everything: every book carries the same TDS deposited",
     len({round(s6[k] - s0[k], 2) for k in ("bank_book_tds_lines", "audit_tds_deposited", "ca_tds_deposited", "supplier_report_tds_deposited", "tax_report_tds_deposited")}) == 1
     and round(s6["bank_book_tds_lines"] - s0["bank_book_tds_lines"], 2) == 250 and round(s6["bank_closing"] - s0["bank_closing"], 2) == -250,
     {k: round(s6[k] - s0[k], 2) for k in ("bank_closing", "bank_book_tds_lines", "audit_tds_deposited", "ca_tds_deposited", "supplier_report_tds_deposited", "tax_report_tds_deposited")})
r = verify(checker, "bills", B2, "pass bill B after deposit and switch")
note("the checker passes the bill after its deposit and the switch", r.status_code == 200, words(r))
note("end: nothing of this run waits in Checking", not any(waiting(x) for x in (challan["id"], B1, challan2["id"], B2)))
print("DONE fails:", log["fails"], "| journal", OUT, flush=True)
