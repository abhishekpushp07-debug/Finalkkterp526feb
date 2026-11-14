"""Batch2 · Current Status comparisons (#33-#36) vs each party's own ledger. Read-only, existing data only.

For every party in each report: Balance till end == -(ledger closing to end date) and
Period Status == -(ledger closing - ledger opening) for the same window and site filter (rupee tolerance).
"""
import json
import sys
import time

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session, BASE_URL  # noqa: E402

OWNERS = {"FU1750": "9017532522", "JO2026": "9000000201"}  # GC0001/XX0000 deleted 2026-11-14 (user-approved cleanup)
WINDOWS = [("2000-01-01", "2099-12-31"), ("2026-04-01", "2026-06-30"), ("2025-04-01", "2026-03-31")]
ENDPOINTS = ("supplier-aggregate", "party-individual-aggregate", "concurrent-suppliers", "concurrent-parties")


def party_positions(ep, body):
    if ep == "supplier-aggregate":
        return {s["supplier_id"]: (s["subtotal"], s["rows"], s.get("ledger_error")) for s in body["suppliers"]}
    if ep == "party-individual-aggregate":
        return {i["party_id"]: (i["subtotal"], i["rows"], i.get("ledger_error")) for t in body["party_types"] for i in t["individuals"]}
    key = "suppliers" if ep == "concurrent-suppliers" else "parties"
    idk = "supplier_id" if key == "suppliers" else "party_id"
    return {p[idk]: (p, p["site_breakdown"], p.get("ledger_error")) for p in body[key]}


def internal_checks(pos, rows, failures, label):
    if round(pos["status"] - (pos["pay_total"] - pos["bill_total"])) != 0:
        failures.append(f"{label}: status != paid - bill")
    if round(pos["balance"] - (pos["before_balance"] + pos["status"])) != 0:
        failures.append(f"{label}: balance != before + status")
    if round(sum(pos["bill_parts"].values()) - pos["bill_total"]) or round(sum(pos["pay_parts"].values()) - pos["pay_total"]):
        failures.append(f"{label}: parts do not add to totals")
    for key in ("bill_total", "pay_total", "before_balance"):
        if rows and round(sum(r[key] for r in rows) - pos[key]):
            failures.append(f"{label}: site rows {key} do not add to subtotal")


def run(code, window, site_ids="all", phone=None):
    s = login_session(code, phone or OWNERS[code])
    start, end = window
    params = {"date_from": start, "date_to": end, "site_ids": site_ids}
    failures, timings, ledgers, checked, data_errors = [], {}, {}, 0, set()
    for ep in ENDPOINTS:
        t = time.time()
        r = s.get(f"{BASE_URL}/api/simple-reports/company/{ep}", params=params, timeout=180)
        timings[ep] = round(time.time() - t, 2)
        if r.status_code != 200:
            failures.append(f"{ep} HTTP {r.status_code}: {r.text[:200]}")
            continue
        body = r.json()
        for pid, (pos, rows, error) in party_positions(ep, body).items():
            internal_checks(pos, rows, failures, f"{ep}/{pid}")
            if pid not in ledgers:
                lp = {"from_date": start, "to_date": end, "page_size": 10000}
                if site_ids != "all":
                    lp["site_ids"] = site_ids
                resp = s.get(f"{BASE_URL}/api/ledgers/{pid}", params=lp, timeout=120)
                ledgers[pid] = resp.json()["summary"] if resp.status_code == 200 else {"error": resp.json().get("detail")}
            led = ledgers[pid]
            if error or "error" in led:
                if not (error and led.get("error") == error and not pos["bill_total"] and not pos["pay_total"]):
                    failures.append(f"{ep}/{pid}: ledger error mismatch report={error} ledger={led.get('error')}")
                else:
                    data_errors.add((pid, error))
                continue
            checked += 1
            if round(pos["balance"] + led["closing_balance"]) != 0:
                failures.append(f"{ep}/{pid}: balance {pos['balance']} vs ledger closing {led['closing_balance']}")
            if round(pos["status"] + led["closing_balance"] - led["opening_balance"]) != 0:
                failures.append(f"{ep}/{pid}: period status {pos['status']} vs ledger movement {led['closing_balance'] - led['opening_balance']}")
            if round(pos["before_balance"] + led["opening_balance"]) != 0:
                failures.append(f"{ep}/{pid}: before {pos['before_balance']} vs ledger opening {led['opening_balance']}")
        gt = body["grand_total"]
        internal_checks(gt, [], failures, f"{ep}/grand")
    return {"company": code, "window": window, "site_ids": site_ids, "checked": checked,
            "timings": timings, "failures": failures, "data_errors": sorted(data_errors)}


if __name__ == "__main__":
    results = []
    for code in (sys.argv[1:] or OWNERS):
        for window in WINDOWS:
            res = run(code, window)
            results.append(res)
            print(code, window, "checked", res["checked"], "fail", len(res["failures"]), "data_errors", res["data_errors"], res["timings"])
            for f in res["failures"][:15]:
                print("   ", f)
    json.dump(results, open('/app/test_reports/batch2/cs_ledger_tie.json', 'w'), indent=1)
