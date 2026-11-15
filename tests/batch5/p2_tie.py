"""Batch5 P2 deep tie: P01–P05, D10, P2 module views and exports against an independent raw-source oracle.

Oracle (contract §11): net entitlement N = gross − withheld commission; pending(D) = N − collections ≤ D
(0 once cancelled ≤ D); commission cost = dated Office postings incl. cancellation contras; collections never
gross up to the deal value. Run: python3 tests/batch5/p2_tie.py  → test_reports/batch5/p2_tie.json
"""
import asyncio
import io
import json
import sys
from collections import defaultdict
from datetime import date

import openpyxl

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
sys.path.insert(0, '/app/tests/batch3')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from dbq import db  # noqa: E402
from exports_tie import tables  # noqa: E402

CID = "ba520f66-00a8-4cb7-be9f-2a16f3841947"
OFFICE = "6d725437-a17e-4b13-b815-eecf8ae6efb2"
SITE_A = "784cea58-f95f-4a1a-9ecb-b02c01269803"
P2_SUPPLIER = "c983d7bf-c523-41c4-bae7-95cfb7541371"
OTHER_SUPPLIER = "79776aad-9b9f-4d2f-a0f3-9f848580ae6c"
TODAY = date.today().isoformat()
WINDOWS = [(None, TODAY), ("2026-04-01", TODAY), ("2026-03-01", "2026-03-31"), ("2026-04-01", "2026-04-30"),
           ("2026-04-05", "2026-04-05"), ("2026-04-06", "2026-04-09"), ("2026-04-11", "2026-07-24"),
           ("2026-07-01", "2026-07-31"), ("2026-07-28", "2026-08-01"), ("2026-08-01", "2026-08-31"),
           ("2026-08-05", "2026-08-06"), ("2026-08-07", "2026-08-19"), ("2026-08-20", TODAY),
           (None, "2026-04-04"), (None, "2026-07-27"), (None, "2026-08-06"), ("2026-07-25", "2026-07-25")]
PARTIES = [None, P2_SUPPLIER, OTHER_SUPPLIER]


def r2(x):
    return round((x or 0) + 0.0, 2)


def inside(day, start, end):
    return bool(day) and (not start or day >= start) and day <= end


def close(a, b, tol=0.011):
    return a is None and b is None or (a is not None and b is not None and abs(float(a) - float(b)) <= tol)


async def load():
    deals = await db.p2_deals.find({"company_id": CID}, {"_id": 0}).to_list(None)
    receipts = await db.p2_receipts.find({"company_id": CID}, {"_id": 0}).to_list(None)
    posts = await db.p2_expenses.find({"company_id": CID}, {"_id": 0}).to_list(None)
    banks = {b["id"]: b for b in await db.bank_accounts.find({"company_id": CID}, {"_id": 0}).to_list(None)}
    wallets = {w["id"]: w for w in await db.roznamcha_wallets.find({"company_id": CID}, {"_id": 0}).to_list(None)}
    return deals, receipts, posts, banks, wallets


class Oracle:
    def __init__(self, deals, receipts, posts, banks, wallets):
        self.deals, self.banks, self.wallets = deals, banks, wallets
        self.rec, self.post = defaultdict(list), defaultdict(list)
        for r in receipts:
            self.rec[r["p2_deal_id"]].append(r)
        for p in posts:
            self.post[p["p2_deal_id"]].append(p)
        self.receipts, self.posts = receipts, posts

    def cancel_on(self, d):
        return next((p["expense_date"] for p in self.post[d["id"]] if p.get("reversal_of")), None) or d.get("cancellation_date")

    def pos(self, d, cut, before=False):
        ok = (lambda day: bool(day) and (day < cut if before else day <= cut)) if cut else (lambda day: False)
        if not ok(d["deal_date"]):
            return {"net": 0, "recv": 0, "pending": 0, "excess": 0, "status": "NOT_ORIGINATED", "commission": 0}
        cancelled = bool(self.cancel_on(d)) and ok(self.cancel_on(d))
        net = 0 if cancelled else r2(d["net_receivable_amount"])
        recv = r2(sum(r["amount_received"] for r in self.rec[d["id"]] if ok(r["receipt_date"])))
        signed = r2(net - recv)
        commission = r2(sum(p["amount"] for p in self.post[d["id"]] if ok(p["expense_date"])))
        return {"net": net, "recv": recv, "pending": max(0, signed), "excess": max(0, -signed), "commission": commission,
                "status": "CANCELLED" if cancelled else "CLOSED" if signed <= 0 else "OPEN"}

    def party_deals(self, party):
        return [d for d in self.deals if not party or d["counterparty_party_id"] == party]

    def events(self, party):
        out = []
        for d in self.party_deals(party):
            out.append((d["deal_date"], r2(d["net_receivable_amount"]), 0))
            if self.cancel_on(d):
                out.append((self.cancel_on(d), -r2(d["net_receivable_amount"]), 0))
            out += [(r["receipt_date"], 0, r2(r["amount_received"])) for r in self.rec[d["id"]]]
        return out

    def p01(self, s, e, party):
        rows = [(d, self.pos(d, e)) for d in self.party_deals(party) if inside(d["deal_date"], s, e)]
        return rows, {"total_deals": len(rows), "total_bill": r2(sum(d["bill_amount"] for d, _ in rows)),
                      "total_commission": r2(sum(p["commission"] for _, p in rows)), "net_receivable": r2(sum(p["net"] for _, p in rows)),
                      "received": r2(sum(p["recv"] for _, p in rows)), "pending": r2(sum(p["pending"] for _, p in rows))}

    def p02(self, s, e, party):
        rows = [(d, self.pos(d, e)) for d in self.party_deals(party)]
        rows = [(d, p) for d, p in rows if p["pending"] > 0 or p["excess"] > 0]
        ev = self.events(party)
        opening = r2(sum(n - rc for day, n, rc in ev if s and day < s))
        mv = [(n, rc) for day, n, rc in ev if inside(day, s, e)]
        bridge = {"opening_signed_position": opening, "new_entitlement": r2(sum(n for n, _ in mv if n > 0)),
                  "entitlement_adjustments": r2(sum(n for n, _ in mv if n < 0)), "actual_collections": r2(sum(rc for _, rc in mv))}
        bridge["closing_signed_position"] = r2(opening + bridge["new_entitlement"] + bridge["entitlement_adjustments"] - bridge["actual_collections"])
        tiles = {"open_deals": sum(p["pending"] > 0 for _, p in rows), "total_pending": r2(sum(p["pending"] for _, p in rows)),
                 "excess_collection": r2(sum(p["excess"] for _, p in rows)),
                 "oldest_days": max(((date.fromisoformat(e) - date.fromisoformat(d["deal_date"])).days for d, _ in rows), default=0)}
        return rows, tiles, bridge

    def p03(self, s, e, party):
        ids = {d["id"] for d in self.party_deals(party)}
        rows = [r for r in self.receipts if r["p2_deal_id"] in ids and inside(r["receipt_date"], s, e)]
        tiles = {"total_received": r2(sum(r["amount_received"] for r in rows)), "receipt_count": len(rows),
                 "largest_receipt": max((r["amount_received"] for r in rows), default=0),
                 **{f"{m}_received": r2(sum(r["amount_received"] for r in rows if r["mode"] == m)) for m in ("cash", "bank", "upi")}}
        return rows, tiles

    def p04(self, s, e, party):
        ids = {d["id"] for d in self.party_deals(party)}
        rows = [p for p in self.posts if p["p2_deal_id"] in ids and inside(p["expense_date"], s, e)]
        cut = date.fromisoformat(e)
        fy = f"{cut.year if cut.month >= 4 else cut.year - 1}-04-01"
        origin = [d for d in self.party_deals(party) if inside(d["deal_date"], s, e)]
        gross = sum(d["bill_amount"] for d in origin)
        return rows, {"commission_period": r2(sum(p["amount"] for p in rows)),
                      "commission_ytd": r2(sum(p["amount"] for p in self.posts if p["p2_deal_id"] in ids and inside(p["expense_date"], fy, e))),
                      "origin_weighted_rate_pct": r2(sum(d["commission_amount"] for d in origin) / gross * 100) if gross else None}

    def p05(self, s, e, party):
        ev = sorted(self.events(party))
        opening = r2(sum(n - rc for day, n, rc in ev if s and day < s))
        win = [(day, n, rc) for day, n, rc in ev if inside(day, s, e)]
        closing = r2(opening + sum(n - rc for _, n, rc in win))
        pos = [self.pos(d, e) for d in self.party_deals(party)]
        return win, {"opening_pending": opening, "net_receivable": r2(sum(n for _, n, _ in win)), "received": r2(sum(rc for *_, rc in win)),
                     "closing_signed_position": closing, "pending": r2(sum(p["pending"] for p in pos)), "excess_collection": r2(sum(p["excess"] for p in pos))}


class Run:
    def __init__(self, s, name):
        self.s, self.name, self.failures, self.checks = s, name, [], 0

    def get(self, path, params=None, ok=(200,)):
        r = self.s.get(f"{BASE_URL}{path}", params={k: v for k, v in (params or {}).items() if v not in (None, "")}, timeout=180)
        if r.status_code not in ok:
            self.failures.append(f"{self.name} HTTP {r.status_code} {path} {params} {r.text[:160]}")
            return None
        return r.json() if r.status_code == 200 else {"_status": r.status_code}

    def eq(self, tag, want, have, tol=0.011):
        self.checks += 1
        if not close(want, have, tol):
            self.failures.append(f"{self.name} {tag}: expected {want} got {have}")

    def true(self, tag, ok, detail=""):
        self.checks += 1
        if not ok:
            self.failures.append(f"{self.name} {tag} {detail}")

    def tiles(self, tag, want, have):
        for k, v in want.items():
            self.eq(f"{tag} tile {k}", v, (have or {}).get(k))


def tie_export(run, name, payload, tag):
    r = run.s.post(f"{BASE_URL}/api/export/report", json={"report_name": name, "data": payload, "format": "excel"}, timeout=180)
    pdf = run.s.post(f"{BASE_URL}/api/export/report", json={"report_name": name, "data": payload, "format": "pdf"}, timeout=180)
    run.true(f"{tag} {name} PDF opens", pdf.status_code == 200 and pdf.content.startswith(b"%PDF"), str(pdf.status_code))
    if r.status_code != 200:
        return run.true(f"{tag} {name} excel", False, f"HTTP {r.status_code}")
    sheet = tables(openpyxl.load_workbook(io.BytesIO(r.content)))
    tiles = {row.get("field"): row.get("value") for row in sheet.get("Tiles", [])}
    for k, v in payload["tiles"].items():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            run.eq(f"{tag} {name} export tile {k}", v, tiles.get(k))
    got = sheet.get("Data", [])
    run.true(f"{tag} {name} export row count", len(got) == len(payload["data"]), f"{len(got)} vs {len(payload['data'])}")
    for w, g in zip(payload["data"], got):
        for col, value in w.items():
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                run.eq(f"{tag} {name} export {w.get('deal_no') or w.get('receipt_no') or w.get('ref') or w.get('id')} {col}", value, g.get(col))


def tie_core(run, o, s, e, party, tag, export):
    pp = {"date_from": s, "date_to": e}
    # P01 Deal Summary
    want_rows, want_tiles = o.p01(s, e, party)
    d = run.get("/api/p2-reports/deal-summary", {**pp, "party_ids": party})
    if d:
        run.tiles(f"{tag} P01", want_tiles, d["tiles"])
        got = {r["id"]: r for r in d["data"]}
        run.true(f"{tag} P01 rows", set(got) == {x["id"] for x, _ in want_rows}, f"{sorted(r['deal_no'] for r in d['data'])}")
        for deal, p in want_rows:
            g = got.get(deal["id"]) or {}
            for k, v in (("commission", p["commission"]), ("net_receivable", p["net"]), ("received", p["recv"]), ("pending", p["pending"]),
                         ("excess_collection", p["excess"]), ("bill_amount", deal["bill_amount"])):
                run.eq(f"{tag} P01 {deal['deal_no']} {k}", v, g.get(k))
            run.true(f"{tag} P01 {deal['deal_no']} status", g.get("status") == p["status"], f"{g.get('status')} vs {p['status']}")
        for st in ("OPEN", "CLOSED", "CANCELLED"):
            f = run.get("/api/p2-reports/deal-summary", {**pp, "party_ids": party, "status": st})
            if f:
                run.true(f"{tag} P01 status={st}", sorted(r["id"] for r in f["data"]) == sorted(x["id"] for x, p in want_rows if p["status"] == st))
        if export:
            tie_export(run, "P2 Deal Summary", d, tag)
    # P02 Pending
    rows, tiles, bridge = o.p02(s, e, party)
    d = run.get("/api/p2-reports/pending", {**pp, "party_ids": party})
    if d:
        run.tiles(f"{tag} P02", tiles, d["tiles"])
        run.tiles(f"{tag} P02 bridge", bridge, d.get("period_bridge"))
        signed = r2(sum(o.pos(x, e)["net"] - o.pos(x, e)["recv"] for x in o.party_deals(party)))
        run.eq(f"{tag} P02 bridge closing = cutoff signed position", signed, d["period_bridge"]["closing_signed_position"])
        got = {r["id"]: r for r in d["data"]}
        run.true(f"{tag} P02 rows", set(got) == {x["id"] for x, _ in rows}, str(sorted(got)))
        for deal, p in rows:
            g = got.get(deal["id"]) or {}
            run.eq(f"{tag} P02 {deal['deal_no']} pending", p["pending"], g.get("pending"))
            run.eq(f"{tag} P02 {deal['deal_no']} opening", o.pos(deal, s, before=True)["pending"] if s else 0, g.get("opening_pending"))
        if export:
            tie_export(run, "P2 Pending", d, tag)
    # P03 Receipts
    rows, tiles = o.p03(s, e, party)
    d = run.get("/api/p2-reports/receipts", {**pp, "party_ids": party})
    if d:
        run.tiles(f"{tag} P03", tiles, d["tiles"])
        got = {r["id"]: r for r in d["data"]}
        run.true(f"{tag} P03 rows", set(got) == {r["id"] for r in rows})
        for r in rows:
            g = got.get(r["id"]) or {}
            cash = r["mode"] == "cash"
            bank = o.banks.get(r.get("bank_account_id")) or {}
            run.eq(f"{tag} P03 {r['receipt_no']} amount", r["amount_received"], g.get("amount"))
            run.true(f"{tag} P03 {r['receipt_no']} channel/account", g.get("mode") == r["mode"] and g.get("bank") == ("—" if cash else bank.get("bank_name"))
                     and g.get("cash_custody") == (o.wallets[r["cash_wallet_id"]]["name"] if cash else "—")
                     and g.get("reference_no") == (r.get("reference_no") or "") and g.get("custody_status") == "recorded", json.dumps(g)[:200])
        if export:
            tie_export(run, "P2 Receipts Register", d, tag)
    # P04 Commission Cost
    rows, tiles = o.p04(s, e, party)
    d = run.get("/api/p2-reports/commission-cost", {**pp, "party_ids": party})
    if d:
        run.tiles(f"{tag} P04", tiles, d["tiles"])
        got = {r["id"]: r for r in d["data"]}
        run.true(f"{tag} P04 rows", set(got) == {p["id"] for p in rows})
        for p in rows:
            g = got.get(p["id"]) or {}
            run.eq(f"{tag} P04 {p['expense_date']} amount", p["amount"], g.get("commission_amount"))
            run.true(f"{tag} P04 {p['expense_date']} event/site/cash", g.get("event") == ("Cancellation contra" if p.get("reversal_of") else "Commission")
                     and g.get("site_id") == OFFICE and g.get("cash_effect") == 0)
        if export:
            tie_export(run, "P2 Commission Cost", d, tag)
    # P05 Party Statement
    if party:
        win, tiles = o.p05(s, e, party)
        d = run.get("/api/p2-reports/party-statement", {**pp, "party_id": party})
        if d:
            run.tiles(f"{tag} P05", tiles, d["tiles"])
            run.true(f"{tag} P05 rows", len(d["data"]) == len(win), f"{len(d['data'])} vs {len(win)}")
            run.eq(f"{tag} P05 last running = closing", tiles["closing_signed_position"], d["data"][-1]["running_pending"] if d["data"] else tiles["opening_pending"])
            if export:
                tie_export(run, "P2 Party Statement", d, tag)
    # D10 Detailed P2 (deals / receipts / expenses)
    _, t01 = o.p01(s, e, party)
    d = run.get("/api/detailed-reports/p2-deals", {**pp, "party_ids": party, "limit": 200})
    if d:
        run.eq(f"{tag} D10 deals count", t01["total_deals"], d["summary"]["count"])
        for k, w in (("total_amount", "total_bill"), ("total_commission", "total_commission"), ("total_pending", "pending"), ("total_received", "received")):
            run.eq(f"{tag} D10 deals {k}", t01[w], d["summary"].get(k))
        run.true(f"{tag} D10 deal cards carry office site", all(c.get("site_name") == "OFFICE" for c in d["cards"]), str([c.get("site_name") for c in d["cards"]]))
    _, t03 = o.p03(s, e, party)
    d = run.get("/api/detailed-reports/p2-deals", {**pp, "party_ids": party, "txn_type": "receipts", "limit": 200})
    if d:
        run.eq(f"{tag} D10 receipts count", t03["receipt_count"], d["summary"]["count"])
        run.eq(f"{tag} D10 receipts total", t03["total_received"], d["summary"]["total_amount"])
    _, t04 = o.p04(s, e, party)
    d = run.get("/api/detailed-reports/p2-deals", {**pp, "party_ids": party, "txn_type": "expenses", "limit": 200})
    if d:
        run.eq(f"{tag} D10 expenses net = P04", t04["commission_period"], d["summary"]["total_amount"])
    # P2 module dashboard / supplier summary = P01 rows (cancelled deals listed with reversed commission, zero entitlement)
    rows01, _ = o.p01(s, e, party)
    live = rows01
    d = run.get("/api/p2/dashboard", {**pp, "party_id": party})
    if d:
        run.eq(f"{tag} dashboard deals", len(live), d["tiles"]["total_deals"])
        for k, f in (("total_commission", "commission"), ("net_receivable", "net"), ("received", "recv"), ("pending", "pending")):
            run.eq(f"{tag} dashboard {k}", r2(sum(p[f] for _, p in live)), d["tiles"][k])
        run.eq(f"{tag} dashboard bill", r2(sum(x["bill_amount"] for x, _ in live)), d["tiles"]["total_bill_amount"])


def tie_filters(run, o):
    # D10 site/status/keyword filters; P2 list endpoints
    d = run.get("/api/detailed-reports/p2-deals", {"sites": OFFICE, "limit": 200})
    if d:
        run.eq("D10 office-site filter keeps all deals", len(o.deals), d["summary"]["count"])
    d = run.get("/api/detailed-reports/p2-deals", {"sites": SITE_A, "limit": 200})
    if d:
        run.eq("D10 Site A filter has no P2 deals", 0, d["summary"]["count"])
    for st in ("OPEN", "CLOSED", "CANCELLED"):
        d = run.get("/api/detailed-reports/p2-deals", {"statuses": st, "limit": 200})
        if d:
            run.eq(f"D10 status {st}", sum(o.pos(x, TODAY)["status"] == st for x in o.deals), d["summary"]["count"])
    d = run.get("/api/detailed-reports/p2-deals", {"keyword": "P200002", "limit": 200})
    if d:
        run.true("D10 keyword deal no", [c["deal_no"] for c in d["cards"]] == ["P200002/2026-27"], str([c.get("deal_no") for c in d["cards"]]))
    d = run.get("/api/detailed-reports/p2-deals", {"keyword": "P2 Supplier", "limit": 200})
    if d:
        run.eq("D10 keyword party name", len(o.deals), d["summary"]["count"])
    d = run.get("/api/p2/deals", {"limit": 200})
    if d:
        run.eq("P2 list total", len(o.deals), d["total"])
        for deal in d["deals"]:
            p = o.pos(deal, TODAY)
            run.eq(f"P2 list {deal['deal_no']} pending", p["pending"], deal["pending_amount"])
            run.eq(f"P2 list {deal['deal_no']} received", p["recv"], deal["received_total"])
            run.true(f"P2 list {deal['deal_no']} status", deal["status"] == p["status"])
            det = run.get(f"/api/p2/deals/{deal['id']}")
            if det:
                run.eq(f"P2 detail {deal['deal_no']} receipts", p["recv"], r2(sum(r["amount_received"] for r in det["receipts"])))
    d = run.get("/api/p2/receipts", {"limit": 200})
    if d:
        run.eq("P2 receipts list", len(o.receipts), d["total"])
    d = run.get("/api/p2/supplier-summary")
    if d:
        live = o.deals
        run.eq("supplier summary cancelled deals", sum(o.pos(x, TODAY)["status"] == "CANCELLED" for x in live), sum(r.get("cancelled_deals", 0) for r in d["suppliers"]))
        run.eq("supplier summary pending", r2(sum(o.pos(x, TODAY)["pending"] for x in live)), d["summary"]["total_pending"])
        run.eq("supplier summary received", r2(sum(o.pos(x, TODAY)["recv"] for x in live)), d["summary"]["total_received"])


def tie_viewers(o):
    out = []
    for role, phone in (("site_a_viewer", "9017532602"), ("site_b_viewer", "9017532603"), ("read_only", "9017532604")):
        v = Run(login_session("FU1750", phone), role)
        for path, params in (("/api/p2-reports/deal-summary", {}), ("/api/p2-reports/receipts", {}), ("/api/p2-reports/commission-cost", {}),
                             ("/api/p2-reports/pending", {}), ("/api/p2-reports/party-statement", {"party_id": P2_SUPPLIER}),
                             ("/api/detailed-reports/p2-deals", {}), ("/api/detailed-reports/p2-deals", {"txn_type": "receipts"}),
                             ("/api/detailed-reports/p2-deals", {"txn_type": "expenses"}), ("/api/p2/deals", {}), ("/api/p2/dashboard", {})):
            d = v.get(path, params, ok=(200, 403))
            if d and "_status" not in d:
                rows = d.get("data") or d.get("cards") or d.get("deals") or []
                v.true(f"{path} {params} shows no Office P2 to a site-only user", not rows, f"{len(rows)} rows")
        out.append({"role": role, "checks": v.checks, "failures": v.failures})
    return out


def main():
    o = Oracle(*asyncio.run(load()))
    run = Run(login_session("FU1750", "9017532522"), "owner")
    for s, e in WINDOWS:
        for party in PARTIES:
            tag = f"{s or 'ALL'}..{e} party={(party or 'all')[:6]}"
            tie_core(run, o, s, e, party, tag, export=party is None and (s, e) in ((None, TODAY), ("2026-08-01", "2026-08-31"), ("2026-08-05", "2026-08-06")))
        print(s, e, "checks", run.checks, "failures", len(run.failures), flush=True)
    tie_filters(run, o)
    viewers = tie_viewers(o)
    report = {"checks": run.checks + sum(v["checks"] for v in viewers), "failures": run.failures + [f for v in viewers for f in v["failures"]],
              "deals": [{"no": d["deal_no"], "date": d["deal_date"], "bill": d["bill_amount"], "commission": d["commission_amount"],
                         "net": d["net_receivable_amount"], "status_now": o.pos(d, TODAY)["status"]} for d in sorted(o.deals, key=lambda x: x["deal_date"])],
              "receipts": [{"no": r["receipt_no"], "date": r["receipt_date"], "amount": r["amount_received"], "mode": r["mode"]} for r in sorted(o.receipts, key=lambda x: x["receipt_date"])],
              "commission_postings": [{"date": p["expense_date"], "amount": p["amount"], "contra": bool(p.get("reversal_of"))} for p in sorted(o.posts, key=lambda x: x["expense_date"])]}
    with open("/app/test_reports/batch5/p2_tie.json", "w") as f:
        json.dump(report, f, indent=1)
    print("checks", report["checks"], "failures", len(report["failures"]))
    for x in report["failures"][:80]:
        print("  ", x)


if __name__ == "__main__":
    main()
