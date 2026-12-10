"""Plan 9 Dec pocket 7: Salary TDS in Tally only — cut = Journal Salary Dr / TDS Payable Cr (day the salary is first paid),
deposit = TDS Payable Dr / Bank Cr, cancel = the other way. Read-only on ST7301 (settings not saved)."""
import asyncio
import os
import sys
from collections import Counter

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import maker_peek  # noqa: E402
from supplier_settlement import money  # noqa: E402

END = "2026-12-31"


async def main():
    import salary_tds
    m = await maker_peek.maker(end=END)
    out = {"1 balanced": m.preview()["balanced"]}
    bal = Counter()
    for v in m.vouchers:
        for k, x in v["pairs"]:
            bal[m.ledgers[k]["name"]] += round(x * 100)
    cuts = [v for v in m.vouchers if v["entry_id"].startswith("tdscut-")]
    shapes = Counter(tuple(sorted(n for n, _ in maker_peek.names(m, v))) + (v["type"],) for v in cuts)
    out["2 cut journals: shape"] = dict(shapes)
    dep = [v for v in m.vouchers if v["head"] == "other_out" and "Salary TDS" in v["narration"]]
    out["3 deposits / cancels: shape"] = dict(Counter((v["type"], tuple(sorted((n, x > 0) for n, x in maker_peek.names(m, v) if n == "TDS Payable"))) for v in dep))
    from ca_book.tally import tds_events
    events, _, _ = await tds_events(m.cid, "2025-04-01", END)   # plan 10 Dec: booked on the In Audit payment day, opposite on its reversal day
    from ca_book.tally import paise, site_shares
    docs = {s["id"]: s for s in maker_peek.sync.salary_slips.find({"company_id": m.cid, "id": {"$in": list(events)}}, {"_id": 0, "id": 1, "site_costs": 1})}

    def share(k, lane, value):   # each lane books only its own site's share (R-BUG-257)
        return value if not lane else dict(site_shares(paise(value), docs[k].get("site_costs")) or []).get(lane[1:], 0) / 100
    expect = money(sum(share(k, lane, value) * sign for k, lanes in events.items() if k in docs for lane, rows in lanes.items()
                       for d, sign, _, value in rows if d <= END))
    signed = lambda v: sum(x for n, x in maker_peek.names(m, v) if n == "Salary")  # noqa: E731
    days = {(k, d) for k, lanes in events.items() for rows in lanes.values() for d, *_ in rows}
    slips = {v["entry_id"][len("tdscut-"):len("tdscut-") + 36] for v in cuts}   # a multi-site slip = one share journal per site
    out["4 cut total = TDS of the paid slips (booked − reversed), each on an In Audit payment / reversal day"] = (
        money(sum(signed(v) for v in cuts)) == expect, len(slips), all((v["entry_id"][7:43], v["date"]) in days for v in cuts))
    numbers = Counter(v["number"] for v in cuts)
    out["4b every cut journal has its own number"] = (len(numbers) == len(cuts), len(cuts))
    salary_side = sum(round(x * 100) for v in cuts + dep for n, x in maker_peek.names(m, v) if n == "TDS Payable")
    dep_net = sum(round(x * 100) for v in dep for n, x in maker_peek.names(m, v) if n == "TDS Payable")
    out["5 TDS Payable (salary vouchers) = cut − deposited"] = money(-salary_side / 100) == money(sum(signed(v) for v in cuts) - dep_net / 100)
    out["6 Salary ledger has no TDS-deposit voucher"] = not any("Salary" in [n for n, _ in maker_peek.names(m, v)] for v in dep)
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
