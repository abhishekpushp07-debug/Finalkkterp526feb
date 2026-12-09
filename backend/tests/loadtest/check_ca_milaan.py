"""Plan 9 Dec pocket 12: Business aur CA ka milaan. Read only (nothing written): totals match their own sources, every line is a real
count / amount, the arithmetic closes, a CA sees only its share, the portal needs a session."""
import asyncio
import os
import sys

import requests

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
import maker_peek  # noqa: E402
from ca_book import lens, tally_match as tm  # noqa: E402
from auth import create_access_token  # noqa: E402

API = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].strip()
START, END = "2026-04-01", "2026-12-09"


def fingerprint(cid):
    return tuple(db[c].count_documents({"company_id": cid}) for c in ("payments", "govt_receipts", "ca_tally_register", "ca_tally_batches", "bills", "deposit_forfeits"))


def owner_token(code="ST7301"):
    c = db.companies.find_one({"code": code})
    u = db.users.find_one({"company_id": c["id"], "is_owner": True})
    return c, create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})


async def main():
    out = {}
    c, tok = owner_token()
    h = {"Authorization": f"Bearer {tok}"}
    before = fingerprint(c["id"])
    r = requests.get(f"{API}/api/ca-book/milaan", params={"date_from": START, "date_to": END}, headers=h, timeout=120)
    d = r.json()
    after = fingerprint(c["id"])
    out["1 read only (200, nothing written)"] = (r.status_code, before == after)

    biz = requests.get(f"{API}/api/simple-reports/company/detailed-analysis", params={"date_from": START, "date_to": END, "include_office": "true"},
                       headers=h, timeout=120).json()
    k = {x.get("drilldown_type"): x for x in biz["kpis"] if x.get("drilldown_type")}
    out["2 business = Dashboard (kharcha, profit)"] = (d["business"]["kharcha"] == round(k["cost_total_expense"]["value"], 2),
                                                       d["business"]["profit"] == round(k["profit_net"]["value"], 2))

    m = await maker_peek.maker(start=START, end=END)   # independent: the plain maker, all sections on
    kh = sum(tm.paise(v) for x in m.vouchers for key, v in x["pairs"] if m.ledgers[key]["group"] in tm.EXPENSE_GROUPS) / 100
    inc = -sum(tm.paise(v) for x in m.vouchers for key, v in x["pairs"] if m.ledgers[key]["group"] in tm.INCOME_GROUPS) / 100
    out["3 Tally totals = plain voucher list"] = (round(kh, 2) == d["tally"]["kharcha"], round(inc, 2) == d["tally"]["income"], len(m.vouchers) == d["tally"]["vouchers"])

    given = [x for x in m.vouchers if x["type"] == "Payment" and any(key.startswith("deposit:") and v > 0 for key, v in x["pairs"])]
    zabt = [x for x in m.vouchers if any(key == "deposit_forfeited" for key, _ in x["pairs"])]
    lines = {x["key"]: x for x in d["lines"]}
    g, z = lines.get("deposit_given") or {}, lines.get("deposit_zabt") or {}
    out["4 jama lines = vouchers (count, amount)"] = ((g.get("count", 0), g.get("amount", 0)) == (len(given), round(sum(x["amount"] for x in given), 2)),
                                                      (z.get("count", 0), z.get("amount", 0)) == (len(zabt), round(sum(x["amount"] for x in zabt), 2)))

    eff_k = round(sum(x["kharcha_effect"] for x in d["lines"]), 2)
    eff_i = round(sum(x["income_effect"] for x in d["lines"]), 2)
    out["5 arithmetic closes"] = (eff_k == d["explained"]["kharcha"], eff_i == d["explained"]["income"],
                                  round(d["gap"]["kharcha"] - d["explained"]["kharcha"], 2) == d["rest"]["kharcha"],
                                  round(d["business"]["kharcha"] - d["tally"]["kharcha"], 2) == d["gap"]["kharcha"])

    site = db.sites.find_one({"company_id": c["id"]}, {"_id": 0, "id": 1})["id"]
    guest = lens.guest({"id": "p12-test", "company_id": c["id"], "label": "CA test", "download": False,
                        "date_from": "2026-12-01", "date_to": "2026-12-09", "site_ids": [site]})
    mine = await tm.build(guest, "2026-12-01", "2026-12-09")
    whole = await tm.build({**guest, "ca_lens": None}, "2026-12-01", "2026-12-09")
    out["6 CA share: own site only"] = (mine["tally"]["vouchers"] <= whole["tally"]["vouchers"], mine["filters"])
    from insights_drilldowns import _insights
    row = next(r for r in (await _insights({**guest, "assigned_site_ids": []}, "2026-12-01", "2026-12-09", [site]))["site_table"] if r["site_id"] == site)
    worker = {**guest, "ca_lens": None, "ca_guest": False, "assigned_site_ids": [site]}
    w = await tm.build(worker, "2026-12-01", "2026-12-09", [site])
    out["8 site-limited: only that site's own figures (CA link + site login)"] = (
        (mine["business"]["kharcha"], mine["business"]["profit"], mine["business"].get("sites_only")) == (round(row["total_expense"], 2), round(row["status_value"], 2), True),
        w["business"]["profit"] == mine["business"]["profit"], round(mine["business"]["income"] - mine["business"]["kharcha"], 2) == mine["business"]["profit"])
    k = tm.Match.refund_part
    out["9 refund ledger of 'other' money back"] = (k(None, {"other_deduction": 300, "seigniorage_fee": 300}), k(None, {"other_deduction": 500, "time_extension_charge": 500}),
                                                    k(None, {"other_deduction": 800, "time_extension_charge": 500, "seigniorage_fee": 300}),
                                                    k(None, {"other_deduction": 800, "time_extension_charge": 500, "time_extension_basis": "held", "seigniorage_fee": 300}),
                                                    k(None, {"other_deduction": 900, "labour_cess": 300}))
    out["10 profit closes"] = (round(d["tally"]["income"] - d["tally"]["kharcha"], 2) == d["tally"]["profit"],
                               round(d["gap"]["income"] - d["gap"]["kharcha"], 2) == d["gap"]["profit"])
    p = requests.get(f"{API}/api/ca-portal/milaan", params={"date_from": START, "date_to": END}, timeout=30)
    out["7 portal without session refused"] = p.status_code
    out["   lines"] = [(x["key"], x["count"], x["amount"]) for x in d["lines"]]
    out["   totals"] = (d["business"], d["tally"], d["gap"], d["explained"], d["rest"])
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
