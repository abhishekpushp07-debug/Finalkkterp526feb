"""Independent API spot checks for Pocket 8 Govt Receipt (R2 and permission snapshot)."""
import sys
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session, BASE_URL

R2_ID = "bbd10e72-827d-4290-9886-2ef7d617dddd"
DATE = "2026-11-28"

owner = login_session("ST7301", "9111107301")

out = {}
r = owner.get(f"{BASE_URL}/api/govt-receipts/{R2_ID}")
out["detail_status"] = r.status_code
d = r.json() if r.ok else {}
out["detail_number"] = d.get("receipt_number")
out["detail_gross"] = d.get("gross_amount")
out["detail_net"] = d.get("net_amount")
out["detail_tds"] = d.get("tds_amount") or d.get("tds_deduction") or d.get("tds")
out["detail_retention"] = d.get("retention_amount") or d.get("retention_deduction")

r = owner.get(f"{BASE_URL}/api/govt-receipts/{R2_ID}/position", params={"as_of": DATE})
out["position_status"] = r.status_code
p = r.json() if r.ok else {}
out["position"] = {
    "status": p.get("status"),
    "balances": p.get("balances"),
    "cash_received": p.get("cash_received"),
    "revenue_recognized": p.get("revenue_recognized"),
    "expense_recognized": p.get("expense_recognized"),
}

r = owner.get(f"{BASE_URL}/api/govt-receipts-summary")
out["summary_status"] = r.status_code
# find bank for ST7301
r = owner.get(f"{BASE_URL}/api/banks")
banks = r.json() if r.ok else []
bank_id = None
if isinstance(banks, dict):
    banks = banks.get("banks") or banks.get("items") or []
for b in banks:
    if b.get("is_active", True):
        bank_id = b.get("id"); break
# Use bank from receipt detail if present
rb = d.get("bank_account_id") or d.get("bank_id")
if rb: bank_id = rb
out["bank_id"] = bank_id
if bank_id:
    r = owner.get(f"{BASE_URL}/api/source-reports/bank-book",
                  params={"bank_account_id": bank_id, "from_date": DATE, "to_date": DATE})
    out["bankbook_status"] = r.status_code
    bb = r.json() if r.ok else {}
    rows = bb.get("rows") or bb.get("entries") or bb.get("lines") or []
    out["bankbook_rows_matching_R2"] = [
        {"amount": x.get("credit") or x.get("amount"), "narr": x.get("narration") or x.get("description") or x.get("reference")}
        for x in rows if "REC00009" in str(x.get("reference","")) + str(x.get("narration","")) + str(x.get("description",""))
    ]
r = owner.get(f"{BASE_URL}/api/reports/cash-day-book", params={"date_from": DATE, "date_to": DATE})
out["cdb_status"] = r.status_code
cdb = r.json() if r.ok else {}
# flatten to find "Cheque" row of 4650
def _walk(x, acc):
    if isinstance(x, dict):
        for k,v in x.items(): _walk(v, acc)
        if "amount" in x or "credit" in x:
            acc.append(x)
    elif isinstance(x, list):
        for v in x: _walk(v, acc)
rows=[]; _walk(cdb, rows)
out["cdb_cheque_4650"] = any(
    (str(r.get("mode","")).lower()=="cheque" or "cheque" in str(r.get("description","")).lower() or "cheque" in str(r.get("label","")).lower())
    and float(r.get("amount") or r.get("credit") or 0) == 4650
    for r in rows
)

r = owner.get(f"{BASE_URL}/api/audit-book/sections/govt",
              params={"date_from": DATE, "date_to": DATE, "part": "in"})
out["audit_status"] = r.status_code
ab = r.json() if r.ok else {}
# find REC00009 row
def _find_rec(x):
    if isinstance(x, dict):
        if "REC00009" in str(x.get("receipt_number") or x.get("number") or ""):
            return x
        for v in x.values():
            f = _find_rec(v)
            if f: return f
    elif isinstance(x, list):
        for v in x:
            f = _find_rec(v)
            if f: return f
    return None
row = _find_rec(ab)
out["audit_R2_row"] = {
    "gross": row.get("gross_amount") if row else None,
    "tds": (row.get("tds_amount") if row else None) or (row.get("tds") if row else None),
    "retention": (row.get("retention_amount") if row else None) or (row.get("retention") if row else None),
    "net": (row.get("net_amount") if row else None) or (row.get("net") if row else None),
} if row else None

# Permission snapshot: supervisor 9111107302 should have NO finance.receipt.*
r = owner.get(f"{BASE_URL}/api/access-control/users")
out["ac_status"] = r.status_code
users = r.json() if r.ok else []
if isinstance(users, dict):
    users = users.get("users") or users.get("items") or []
sup = None
for u in users:
    if str(u.get("phone","")) == "9111107302":
        sup = u; break
out["supervisor_found"] = bool(sup)
if sup:
    perms = sup.get("permissions") or sup.get("direct_permissions") or []
    if isinstance(perms, dict):
        perms = list(perms.keys()) + [k for k,v in perms.items() if v]
    out["supervisor_receipt_perms"] = [p for p in perms if isinstance(p,str) and "receipt" in p.lower()]

import json
print(json.dumps(out, indent=2, default=str))
