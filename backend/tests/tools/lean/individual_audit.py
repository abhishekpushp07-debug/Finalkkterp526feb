"""Read-only business-logic audit (plan 2026-12: Har Individual ka Hisaab). Usage: python individual_audit.py ST7301 [WA2606 ...]
Reads Mongo only; never writes. Prints the measured facts behind each A–Z pocket of the guide."""
import asyncio
import json
import sys
from collections import Counter, defaultdict

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
import kharcha_live
from deps import db, get_payable_party_types
from rejected_rule import counting
from rule_v26 import amount, challan_counts

R = lambda x: round(x or 0)


def origin(b):
    if b.get("bill_type") == "site_transfer_bill":
        return "site_transfer"
    if b.get("source_challan_id"):
        return "challan"
    if b.get("source") == "labour_register":
        return "kist" if b.get("deal_id") else "register"
    if b.get("source") == "subcontract":
        return "subcontract"
    if b.get("adjustment_of_bill_id"):
        return "adjustment"
    if b.get("source_opening_balance_id"):
        return "opening"
    return "direct"


async def audit(code):
    c = await db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
    cid, out = c["id"], {"company": code}
    kinds = {p["id"]: p.get("party_type") for p in await db.parties.find({"company_id": cid}, {"_id": 0, "id": 1, "party_type": 1}).to_list(None)}
    kind = lambda d: kinds.get(d.get("party_id")) or d.get("party_type") or "-"
    types = await db.party_types.find({"company_id": cid}, {"_id": 0, "code": 1, "is_active": 1, "no_bill": 1}).to_list(None)
    payable = await get_payable_party_types(cid)
    out["A_types"] = {t["code"]: {"active": t.get("is_active"), "no_bill": bool(t.get("no_bill")), "payable": t["code"] in payable,
                                  "parties": sum(1 for v in kinds.values() if v == t["code"])} for t in types}

    challans = await db.challans.find(counting({"company_id": cid}), {"_id": 0, "id": 1, "party_id": 1, "party_type": 1, "status": 1,
                                                                    "grand_total": 1, "document_type": 1}).to_list(None)
    out["B_challans_by_type"] = Counter(kind(ch) for ch in challans if ch.get("document_type") != "site_to_site")

    bills = await db.bills.find(counting({"company_id": cid}), {"_id": 0, "party_id": 1, "party_type": 1, "bill_type": 1, "source_challan_id": 1,
                                                              "source": 1, "deal_id": 1, "adjustment_of_bill_id": 1, "source_opening_balance_id": 1,
                                                              "grand_total": 1, "created_at": 1}).to_list(None)
    by = defaultdict(Counter)
    for b in bills:
        by[kind(b)][origin(b)] += 1
    out["C_bills_type_origin"] = {k: dict(v) for k, v in by.items()}
    out["C_direct_bills_after_2026_11_27"] = Counter(kind(b) for b in bills if origin(b) == "direct" and (b.get("created_at") or "") >= "2026-11-27")
    billed = {b["source_challan_id"] for b in bills if b.get("source_challan_id")}
    sup = await db.challans.find({"company_id": cid, "party_type": "supplier"}, {"_id": 0, "id": 1, "status": 1, "grand_total": 1, "total_amount": 1,
                                                                                 "checked_status": 1, "document_type": 1, "is_deleted": 1}).to_list(None)
    unbilled = [ch for ch in sup if challan_counts(ch) and ch["id"] not in billed]
    out["F_unbilled_supplier_challans"] = {"n": len(unbilled), "amount": R(sum(amount(ch) for ch in unbilled)),
                                           "note": "kharcha on the card, not in ledger / dues book"}

    pays = await db.payments.find(counting({"company_id": cid}), {"_id": 0, "party_id": 1, "party_type": 1, "source_module": 1, "cost_basis": 1,
                                                                 "amount": 1, "source_expense_id": 1}).to_list(None)
    g = defaultdict(lambda: {"n": 0, "amt": 0.0, "kharcha_amt": 0.0, "liability_settlement_amt": 0.0})
    for p in pays:
        key = f"{kind(p)} | {p.get('source_module') or 'payment_module'}"
        g[key]["n"] += 1
        g[key]["amt"] += p.get("amount") or 0
        if kharcha_live.is_kharcha_payment(p):
            g[key]["kharcha_amt"] += p.get("amount") or 0
        if p.get("cost_basis") == "liability_settlement":
            g[key]["liability_settlement_amt"] += p.get("amount") or 0
    out["G_payments"] = {k: {kk: R(vv) if kk != "n" else vv for kk, vv in v.items()} for k, v in sorted(g.items())}
    lost = defaultdict(float)
    for p in pays:
        if kind(p) not in ("supplier", "staff", "lender") and p.get("source_module") in (None, "wallet_spend", "payment_reversal") \
                and not kharcha_live.is_kharcha_payment(p):
            lost[kind(p)] += p.get("amount") or 0
    out["G_non_supplier_payment_not_kharcha"] = {k: R(v) for k, v in lost.items()}

    wallet = await db.roznamcha_expenses.find({"company_id": cid}, {"_id": 0, "party_id": 1, "checked_status": 1, "reverses_expense_id": 1,
                                                                    "wallet_payment_id": 1, "amount": 1}).to_list(None)
    with_party = [w for w in wallet if w.get("party_id") and not w.get("reverses_expense_id")]
    out["H_wallet_party_spends"] = {"n": len(with_party), "with_payment_mirror": sum(1 for w in with_party if w.get("wallet_payment_id"))}
    cat = [w for w in wallet if not w.get("party_id") and not w.get("reverses_expense_id")]
    out["I_wallet_category_spends"] = dict(Counter(w.get("checked_status") or "unchecked" for w in cat))
    return out


async def main():
    for code in sys.argv[1:] or ["ST7301"]:
        [print(k, json.dumps(v, default=dict)) for k, v in (await audit(code)).items()]


if __name__ == "__main__":
    asyncio.run(main())
