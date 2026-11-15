"""Batch2 · Suppliers step (incl. labour contractors + subcontractors) — FU1750 0→full journey, GET-only.

Every supplier-family report is tied three ways for several windows/cutoffs:
  1. each party's own ledger (/api/ledgers) — closing, opening and payable/retention/tax/advance split;
  2. raw native source rows in Mongo (bills, payments, openings, retention releases, tax remittances);
  3. sibling reports that must share the same numbers (Q01=L01=V37, V39/V40/Q14 subsets, V41/L06/F11 families,
     Current Status concurrent suppliers, V48 per-party summary).
Rupee tolerance (user: "Rupaye tak"); every mismatch is listed with expected vs got.
"""
import asyncio
import json
import sys
from collections import defaultdict
from datetime import date, timedelta

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from dbq import db  # noqa: E402

TODAY = date.today().isoformat()
TRADE = ("supplier", "labour_contractor", "subcontractor", "government", "bank")  # govt/bank settle like suppliers (user rule 2026-11-15)
WINDOWS = [("2000-01-01", TODAY), ("2026-04-01", TODAY), ("2026-01-01", "2026-01-31"), ("2026-03-06", "2026-03-17"),
           ("2026-01-26", "2026-01-27"), ("2026-04-11", "2026-04-13"), ("2026-07-01", "2026-09-30"), ("2025-04-01", "2026-03-31")]
POS = ("payable_now", "held_retention", "supplier_liability", "tax_due", "unapplied_advance", "net_position")
PERIOD = ("opening_net_position", "period_invoice_face", "period_opening_liability", "period_opening_withholding",
          "period_withholding", "period_cash_paid", "period_allocations_net", "period_retention_released_net", "period_tax_remitted")


def r0(v):
    return round(v or 0)


def prev_day(d):
    return (date.fromisoformat(d) - timedelta(days=1)).isoformat()


async def raw_sources(cid):
    parties = {p["id"]: p for p in await db.parties.find({"company_id": cid, "party_type": {"$in": list(TRADE)}}, {"_id": 0}).to_list(None)}
    ids = list(parties)
    bills = await db.bills.find({"company_id": cid, "party_id": {"$in": ids}, "status": {"$ne": "cancelled"},
                                 "bill_type": {"$ne": "site_transfer_bill"}, "document_type": {"$ne": "site_to_site"}}, {"_id": 0}).to_list(None)
    pays = await db.payments.find({"company_id": cid, "party_id": {"$in": ids}}, {"_id": 0}).to_list(None)
    opens = await db.opening_balances.find({"company_id": cid, "status": "posted", "entity_id": {"$in": ids},
                                            "kind": {"$in": ["supplier_retention", "supplier_tax"]}}, {"_id": 0}).to_list(None)
    bill_ids = [b["id"] for b in bills]
    rel = await db.bill_retention_events.find({"company_id": cid}, {"_id": 0}).to_list(None)
    rem = await db.bill_withholding_remittances.find({"company_id": cid}, {"_id": 0}).to_list(None)
    sites = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(None)}
    return {"parties": parties, "bills": bills, "pays": pays, "opens": opens, "bill_ids": bill_ids, "rel": rel, "rem": rem, "sites": sites}


def generic_openings(party, upto, after=None):
    events = party.get("opening_events")
    if events is None:
        if not party.get("opening_balance") or not party.get("opening_balance_date"):
            return 0.0
        sign = -1 if party.get("opening_balance_type") == "dr" else 1
        events = [{"amount": sign * party["opening_balance"], "effective_date": party["opening_balance_date"]}]
    return sum(e["amount"] for e in events if e["effective_date"] <= upto and (after is None or e["effective_date"] > after))


def raw_party(src, pid, start, end):
    """Independent expected numbers from native rows. Positive net = we owe the party."""
    before = prev_day(start)
    party = src["parties"][pid]
    bills = [b for b in src["bills"] if b["party_id"] == pid]
    opens = [o for o in src["opens"] if o["entity_id"] == pid]
    pays = [p for p in src["pays"] if p["party_id"] == pid]

    def upto(d):
        face = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b["bill_date"] <= d)
        wh = sum(b.get("withholding_amount") or 0 for b in bills if b["bill_date"] <= d)
        ret_open = sum(o["amount"] for o in opens if o["kind"] == "supplier_retention" and o["effective_date"] <= d)
        tax_open = sum(o["amount"] for o in opens if o["kind"] == "supplier_tax" and o["effective_date"] <= d)
        cash = sum(p["amount"] for p in pays if p["payment_date"] <= d)
        gen = generic_openings(party, d)
        return {"face": face, "wh": wh, "ret_open": ret_open, "tax_open": tax_open, "cash": cash, "gen": gen,
                "net": face + ret_open + gen - wh - cash}

    close, open_ = upto(end), upto(before)
    my_ids = {b["id"] for b in bills} | {o["id"] for o in opens}
    ret_held = sum(b.get("retention_amount") or 0 for b in bills if b["bill_date"] <= end) + close["ret_open"]
    ret_held -= sum(e["amount"] * (-1 if "reversal" in e.get("event_type", "") else 1) for e in src["rel"]
                    if e["bill_id"] in my_ids and e["effective_date"] <= end)
    tax_due = close["wh"] + close["tax_open"] - sum(e["amount"] for e in src["rem"] if e["bill_id"] in my_ids and e["remittance_date"] <= end)
    return {"net": close["net"], "opening_net": open_["net"],
            "period_face": close["face"] - open_["face"], "period_opening_liability": close["ret_open"] - open_["ret_open"],
            "period_opening_withholding": close["tax_open"] - open_["tax_open"],
            "period_withholding": (close["wh"] + close["tax_open"]) - (open_["wh"] + open_["tax_open"]),
            "period_cash": close["cash"] - open_["cash"], "period_generic_opening": close["gen"] - open_["gen"],
            "held_retention": ret_held, "tax_due": tax_due}


def by_party(rows, key="supplier_id"):
    out = defaultdict(lambda: defaultdict(float))
    for r in rows:
        for k, v in r.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out[r[key]][k] += v
    return out


def compare(fail, label, got, want):
    if r0(got) != r0(want):
        fail.append(f"{label}: got {round(got or 0, 2)} expected {round(want or 0, 2)}")


def rows_equal(fail, label, a, b):
    key = lambda r: (r["supplier_id"], r.get("site_id") or "")
    ma, mb = {key(r): r for r in a}, {key(r): r for r in b}
    if set(ma) != set(mb):
        fail.append(f"{label}: row sets differ {sorted(set(ma) ^ set(mb))[:4]}")
    for k in set(ma) & set(mb):
        for f in POS + PERIOD[1:]:
            if r0(ma[k].get(f)) != r0(mb[k].get(f)):
                fail.append(f"{label} {ma[k]['supplier']}/{ma[k]['site']} {f}: {ma[k].get(f)} vs {mb[k].get(f)}")


def get(s, path, params):
    r = s.get(f"{BASE_URL}{path}", params=params, timeout=180)
    if r.status_code != 200:
        raise RuntimeError(f"{path} HTTP {r.status_code} {r.text[:200]}")
    return r.json()


def run_window(s, src, start, end, site_id=None):
    fail, checked = [], 0
    sp = {"site_ids": site_id} if site_id else {}
    q01 = get(s, "/api/simple-reports/suppliers/due-summary", {"date_from": start, "date_to": end, **sp})
    rows = q01["table"]
    tiles = q01["tiles"]
    for k, v in tiles.items():
        if isinstance(v, (int, float)):
            compare(fail, f"Q01 tile {k} = sum(rows)", v, sum((r.get(k) or 0) for r in rows))
    for r in rows:
        compare(fail, f"Q01 {r['supplier']}/{r['site']} liability = payable + held", r["supplier_liability"], r["payable_now"] + r["held_retention"])
        compare(fail, f"Q01 {r['supplier']}/{r['site']} net = liability - advance", r["net_position"], r["supplier_liability"] - r["unapplied_advance"])
    agg = by_party(rows)
    cs = get(s, "/api/simple-reports/company/concurrent-suppliers", {"date_from": start, "date_to": end, "site_ids": site_id or "all"})
    cs_map = {p["supplier_id"]: p for p in cs["suppliers"]}
    for pid, party in src["parties"].items():
        q = agg.get(pid, defaultdict(float))
        lp = {"from_date": start, "to_date": end, "page_size": 10000, **({"site_ids": site_id} if site_id else {})}
        led = get(s, f"/api/ledgers/{pid}", lp)["summary"]
        name = party["name"]
        checked += 1
        compare(fail, f"{name} Q01 net vs ledger closing", q["net_position"], led["closing_balance"])
        compare(fail, f"{name} Q01 opening net vs ledger opening", q["opening_net_position"], led["opening_balance"])
        for qk, lk in (("payable_now", "payable_now"), ("held_retention", "held_retention"), ("tax_due", "withholding_due"), ("unapplied_advance", "unapplied_advance")):
            compare(fail, f"{name} Q01 {qk} vs ledger {lk}", q[qk], led.get(lk))
        c = cs_map.get(pid)
        cs_bal, cs_status, cs_bill, cs_pay = (c["balance"], c["status"], c["bill_total"], c["pay_total"]) if c else (0, 0, 0, 0)
        compare(fail, f"{name} CurrentStatus balance vs -Q01 net", cs_bal, -q["net_position"])
        compare(fail, f"{name} CurrentStatus period status vs -(Q01 net change)", cs_status, -(q["net_position"] - q["opening_net_position"]))
        if site_id is None:
            raw = raw_party(src, pid, start, end)
            compare(fail, f"{name} ledger closing vs RAW", led["closing_balance"], raw["net"])
            compare(fail, f"{name} ledger opening vs RAW", led["opening_balance"], raw["opening_net"])
            compare(fail, f"{name} Q01 held retention vs RAW", q["held_retention"], raw["held_retention"])
            compare(fail, f"{name} Q01 tax due vs RAW", q["tax_due"], raw["tax_due"])
            compare(fail, f"{name} Q01 period invoice face vs RAW", q["period_invoice_face"], raw["period_face"])
            compare(fail, f"{name} Q01 period cash vs RAW", q["period_cash_paid"], raw["period_cash"])
            compare(fail, f"{name} Q01 period withholding vs RAW", q["period_withholding"], raw["period_withholding"])
            compare(fail, f"{name} Q01 period opening liability vs RAW retention openings", q["period_opening_liability"], raw["period_opening_liability"])
            compare(fail, f"{name} Q01 period party opening vs RAW dated party openings", q["period_party_opening"], raw["period_generic_opening"])
            bridge = (q["opening_net_position"] + q["period_invoice_face"] + q["period_opening_liability"] + q["period_opening_withholding"]
                      + q["period_party_opening"] - q["period_withholding"] - q["period_cash_paid"])
            compare(fail, f"{name} Q01 bridge opening+bills+openings-TDS-cash = closing", bridge, q["net_position"])
            compare(fail, f"{name} CurrentStatus Bill vs RAW (bills + openings)", cs_bill, raw["period_face"] + raw["period_opening_liability"] + raw["period_opening_withholding"] + max(raw["period_generic_opening"], 0))
            compare(fail, f"{name} CurrentStatus Paid vs RAW (cash + TDS)", cs_pay, raw["period_cash"] + raw["period_withholding"] + max(-raw["period_generic_opening"], 0))
    # Same-contract siblings
    if site_id is None:
        l01 = get(s, "/api/reports/dues-summary", {"from_date": start, "to_date": end})
        rows_equal(fail, "L01 vs Q01", l01["table"], rows)
        v37 = get(s, "/api/reports/parties/supplier-analysis", {"from_date": start, "to_date": end})
        rows_equal(fail, "V37 vs Q01", v37["sections"]["by_supplier_site"], rows)
        for path, label, types in (("/api/reports/parties/subcontractor-analysis", "V39", ("subcontractor",)),
                                   ("/api/reports/parties/labour-contractor-analysis", "V40", ("labour_contractor",)),
                                   ("/api/simple-reports/people/labour-subcontract", "Q14", ("labour_contractor", "subcontractor"))):
            params = {"date_from": start, "date_to": end} if label == "Q14" else {"from_date": start, "to_date": end}
            body = get(s, path, params)
            got = body["table"] if label == "Q14" else body["sections"]["by_supplier_site"]
            rows_equal(fail, f"{label} vs Q01 subset", got, [r for r in rows if r["type"] in types])
        fam = {"supplier_current": "payable_now", "supplier_retention": "held_retention", "supplier_withholding": "tax_due"}
        for path, label in (("/api/reports/parties/outstanding-summary", "V41"), ("/api/reports/party-outstanding", "L06"), ("/api/reports/financial/outstanding-payables", "F11")):
            body = get(s, path, {"from_date": start, "to_date": end})["sections"]
            pay = defaultdict(float)
            for row in body.get("payables", []):
                if row["family"] in fam:
                    pay[(row["party_id"], fam[row["family"]])] += row["amount"] or 0
            for row in body.get("receivables", []):
                if row["family"] == "supplier_unapplied_advance":
                    pay[(row["party_id"], "unapplied_advance")] += row["amount"] or 0
            for pid in src["parties"]:
                for qk in fam.values():
                    compare(fail, f"{label} {src['parties'][pid]['name']} {qk}", pay[(pid, qk)], agg.get(pid, {}).get(qk, 0))
                if "receivables" in body:
                    compare(fail, f"{label} {src['parties'][pid]['name']} advance", pay[(pid, "unapplied_advance")], agg.get(pid, {}).get("unapplied_advance", 0))
        q03 = get(s, "/api/simple-reports/suppliers/item-spend", {"date_from": start, "date_to": end})["sections"]
        compare(fail, "Q03 summary = sum(rows)", q03["summary"]["verified_selected_line_value"], sum(x["verified_line_value"] for x in q03["by_supplier_item"]))
        names = {p["name"]: pid for pid, p in src["parties"].items()}
        q03_by = defaultdict(float)
        for x in q03["by_supplier_item"]:
            q03_by[names.get(x["supplier"])] += x["verified_line_value"]
        for pid, party in src["parties"].items():
            inside = [b for b in src["bills"] if b["party_id"] == pid and start <= b["bill_date"] <= end]
            lines = sum(li.get("amount") or li.get("total") or 0 for b in inside for li in b.get("line_items") or [])
            header = sum((b.get("gst_amount") or 0) + (b.get("other_charges") or 0) for b in inside)
            compare(fail, f"Q03 {party['name']} line value vs RAW lines", q03_by[pid], lines)
            compare(fail, f"Q03 {party['name']} lines + header tax/charges = Q01 invoice face", lines + header, agg.get(pid, {}).get("period_invoice_face", 0))
        for pid, party in src["parties"].items():
            v48 = get(s, "/api/reports/parties/transaction-summary", {"party_id": pid, "from_date": start, "to_date": end})["sections"]["summary"]
            raw = raw_party(src, pid, start, end)
            compare(fail, f"V48 {party['name']} bill value vs RAW", v48["bill_value"], raw["period_face"])
            compare(fail, f"V48 {party['name']} payment value vs RAW", v48["payment_value"], raw["period_cash"])
            compare(fail, f"V48 {party['name']} outstanding vs ledger closing", v48["outstanding"], raw["net"])
            compare(fail, f"V48 {party['name']} balance before vs RAW", v48["balance_before_period"], raw["opening_net"])
            compare(fail, f"V48 {party['name']} TDS vs RAW", v48["tds_value"], raw["period_withholding"])
            compare(fail, f"V48 {party['name']} opening due vs RAW", v48["opening_due_value"], raw["period_opening_liability"] + raw["period_opening_withholding"] + max(raw["period_generic_opening"], 0))
            compare(fail, f"V48 {party['name']} before + change = till end", v48["balance_before_period"] + v48["period_balance_change"], v48["balance_till_end"])
    return {"window": [start, end], "site": site_id, "checked_parties": checked, "failures": fail}


def main():
    s = login_session("FU1750", "9017532522")
    cid = asyncio.get_event_loop().run_until_complete(db.companies.find_one({"code": "FU1750"}, {"_id": 0, "id": 1}))["id"]
    src = asyncio.get_event_loop().run_until_complete(raw_sources(cid))
    site_ids = sorted({b.get("site_id") for b in src["bills"] if b.get("site_id")})
    results = []
    for start, end in WINDOWS:
        for site in [None, *site_ids]:
            res = run_window(s, src, start, end, site)
            results.append(res)
            print(start, end, src["sites"].get(site, "ALL") if site else "ALL", "parties", res["checked_parties"], "fail", len(res["failures"]))
            for f in res["failures"][:25]:
                print("   ", f)
    json.dump(results, open('/app/test_reports/batch2/sup_tie.json', 'w'), indent=1)


if __name__ == "__main__":
    main()
