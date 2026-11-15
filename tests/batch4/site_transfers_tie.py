"""Batch4 · Site Transfers T01–T10 + I17 + N10 + D09 — FU1750 GET-only deep tie (owner decision 2026-11-14).

1. Every transfer on BOTH sites: what the sender loses = what the receiver gains (+ what is still on the road / returned),
   in the transfer reports, in the stock movements and in the Current Status site cards (counted when received).
2. Company total for internal transfers is ZERO: card company transfer net = 0, T07 company net change = 0, no income/expense.
3. Every report recomputed from RAW Mongo rows (site_transfers_v2 + stock_transactions) for 14 windows x 7 site scopes,
   and its Excel export (the exact on-screen payload) carries the same rows and totals; PDF opens.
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
from site_tie import A, B, OFFICE, close  # noqa: E402
from exports_tie import tables  # noqa: E402
sys.path.insert(0, '/app/backend')
from access_control.report_export import export_label, READABLE_HIDDEN  # noqa: E402

CID = "ba520f66-00a8-4cb7-be9f-2a16f3841947"
F_OFFICE = "043c81f8-38ac-4a8a-b99a-c4312b2f4244"
TODAY = date.today().isoformat()
WINDOWS = [(None, TODAY), ("2026-04-01", TODAY), ("2026-01-01", "2026-01-31"), ("2026-03-01", "2026-03-31"),
           ("2026-03-15", "2026-03-15"), ("2026-03-16", "2026-03-16"), ("2026-07-20", "2026-07-20"), ("2026-07-21", "2026-08-01"),
           ("2026-08-03", "2026-08-13"), ("2026-08-14", "2026-08-14"), ("2026-07-01", "2026-09-30"), ("2025-04-01", "2026-03-31"),
           (None, "2026-03-15"), (None, "2026-08-04")]
SCOPES = [{}, {"site_ids": A}, {"site_ids": B}, {"site_ids": OFFICE}, {"site_ids": f"{A},{B}"},
          {"source_sites": A}, {"dest_sites": A}]
VIEWS = ("summary", "in-transit", "by-source", "by-destination", "by-item", "register", "value-impact",
         "warehouse-movement", "delayed-receipts", "exceptions")
MOVES = ("transfer_out", "transfer_in", "return_in")
NAMES = {A: "Full175 Site A", B: "Full175 Site B", OFFICE: "OFFICE", F_OFFICE: "Full175 Office"}


def ev_value(e):
    total = 0.0
    for line in e.get("items") or []:
        amount = line.get("amount")
        if amount is None and line.get("rate") is not None:
            amount = (line.get("quantity") or 0) * line["rate"]
        total += amount or 0
    return round(total, 2)


def within(day, start, end):
    return bool(day) and (not start or day >= start) and day <= end


async def load():
    transfers = await db.site_transfers_v2.find({"company_id": CID}, {"_id": 0}).to_list(None)
    events = await db.stock_transactions.find({"company_id": CID, "transfer_id": {"$nin": [None, ""]},
                                               "txn_type": {"$in": list(MOVES)}}, {"_id": 0}).to_list(None)
    challans = await db.challans.find({"company_id": CID, "transfer_id": {"$nin": [None, ""]}}, {"_id": 0}).to_list(None)
    bills = await db.bills.find({"company_id": CID, "$or": [{"transfer_id": {"$nin": [None, ""]}}, {"bill_type": "site_transfer_bill"}]},
                                {"_id": 0, "id": 1}).to_list(None)
    by_t = defaultdict(list)
    for e in events:
        if not e.get("is_deleted"):
            by_t[e["transfer_id"]].append(e)
    return transfers, by_t, challans, bills


def oracle(transfers, by_t, start, end, scope, allowed=None):
    """Independent dated position of every transfer visible in the scope at the cutoff."""
    sel = set((scope.get("site_ids") or "").split(",")) - {""}
    if allowed and not sel:
        sel = set(allowed)
    out = []
    for t in transfers:
        if t["transfer_date"] > end:
            continue
        src, dst = t["source_site_id"], t["destination_site_id"]
        if sel and src not in sel and dst not in sel:
            continue
        if scope.get("source_sites") and src not in scope["source_sites"].split(","):
            continue
        if scope.get("dest_sites") and dst not in scope["dest_sites"].split(","):
            continue
        ev = [e for e in by_t[t["id"]] if e["txn_date"] <= end]
        tot = {k: round(sum(ev_value(e) for e in ev if e["txn_type"] == k), 2) for k in MOVES}
        per = {k: round(sum(ev_value(e) for e in ev if e["txn_type"] == k and within(e["txn_date"], start, end)), 2) for k in MOVES}
        before = round(sum(ev_value(e) * (1 if e["txn_type"] == "transfer_out" else -1) for e in ev if start and e["txn_date"] < start), 2)
        transit = round(tot["transfer_out"] - tot["transfer_in"] - tot["return_in"], 2)
        if start and not (within(t["transfer_date"], start, end) or any(per.values()) or transit):
            continue
        qty = defaultdict(float)
        for e in ev:
            for i, line in enumerate(e.get("items") or []):
                idx = line.get("transfer_line_index", i if e["txn_type"] == "transfer_out" else 0)
                qty[idx] += (line.get("quantity") or 0) * (1 if e["txn_type"] == "transfer_out" else -1)
        pending = any(round(q, 4) > 0 for q in qty.values())
        settled = any(e["txn_type"] != "transfer_out" for e in ev)
        outs = [e["txn_date"] for e in ev if e["txn_type"] == "transfer_out"]
        status = ("partially_received" if pending and settled else "dispatched" if pending else "received") if outs else t.get("status")
        def name(s):
            return NAMES.get(s) if allowed is None or s in allowed else "Restricted site"
        out.append({"id": t["id"], "no": t["transfer_no"], "src": src, "dst": dst, "from": name(src), "to": name(dst),
                    "sent": tot["transfer_out"], "recv": tot["transfer_in"], "ret": tot["return_in"], "transit": transit,
                    "p_sent": per["transfer_out"], "p_recv": per["transfer_in"], "p_ret": per["return_in"], "opening": before,
                    "status": status, "days": (date.fromisoformat(end) - date.fromisoformat(min(outs))).days if outs else None,
                    "events": ev, "lines": t.get("line_items") or []})
    return out


class Run:
    def __init__(self, s):
        self.s, self.failures, self.checks = s, [], 0

    def get(self, path, params):
        r = self.s.get(f"{BASE_URL}{path}", params={k: v for k, v in params.items() if v is not None}, timeout=180)
        if r.status_code != 200:
            self.failures.append(f"HTTP {r.status_code} {path} {params} {r.text[:160]}")
            return None
        return r.json()

    def eq(self, tag, want, have, tol=0.011):
        self.checks += 1
        if not close(want, have, tol):
            self.failures.append(f"{tag}: expected {round(want or 0, 2)} got {have}")

    def true(self, tag, ok, detail=""):
        self.checks += 1
        if not ok:
            self.failures.append(f"{tag} {detail}")


def tie_views(run, exp, start, end, scope, tag, sel):
    payloads = {}
    for view in VIEWS:
        params = {"date_from": start, "date_to": end, **scope}
        d = run.get(f"/api/site-transfer-reports/{view}", params)
        if not d:
            continue
        payloads[view] = d
        rows = exp
        if view in ("in-transit", "delayed-receipts"):
            rows = [p for p in exp if p["transit"] > 0]
        if view == "delayed-receipts":
            rows = [p for p in rows if p["days"] is None or p["days"] >= 3]
        s = d["sections"]["summary"]
        vt = f"{tag} {view}"
        run.eq(f"{vt} count", len(rows), s["total_transfers"])
        for key, field in (("known_dispatched_value", "sent"), ("period_dispatched_value", "p_sent"), ("in_transit_value", "transit"),
                           ("period_received_value", "p_recv"), ("period_returned_value", "p_ret")):
            run.eq(f"{vt} {key}", sum(p[field] for p in rows), s[key])
        run.eq(f"{vt} company profit impact", 0, s["company_profit_impact"])
        run.eq(f"{vt} missing history", 0, s["missing_history_count"])
        got = {p["source_id"]: p for p in d["sections"]["positions"]}
        run.true(f"{vt} rows", set(got) == {p["id"] for p in rows}, f"{sorted(x[:6] for x in got)} vs {sorted(p['id'][:6] for p in rows)}")
        for p in rows:
            g = got.get(p["id"])
            if not g:
                continue
            for key, field in (("dispatched_value", "sent"), ("received_value", "recv"), ("returned_value", "ret"), ("in_transit_value", "transit"),
                               ("period_dispatched", "p_sent"), ("period_received", "p_recv"), ("period_returned", "p_ret")):
                run.eq(f"{vt} {p['no']} {key}", p[field], g[key])
            run.eq(f"{vt} {p['no']} sent = received + returned + on the road", g["dispatched_value"], g["received_value"] + g["returned_value"] + g["in_transit_value"])
            run.true(f"{vt} {p['no']} status", g["status"] == p["status"], f"{g['status']} vs {p['status']}")
            run.true(f"{vt} {p['no']} site names", (g["from"], g["to"]) == (p["from"], p["to"]), f"{(g['from'], g['to'])} vs {(p['from'], p['to'])}")
            if view == "delayed-receipts" or view == "in-transit":
                run.eq(f"{vt} {p['no']} days in transit", p["days"], g["days_in_transit"], 0)
        proof = next(x for x in d["sections"]["reconciliation"] if x["entity_id"] == "selected-in-transit")
        run.eq(f"{vt} proof opening", sum(p["opening"] for p in rows), proof["opening"])
        run.eq(f"{vt} proof closing", sum(p["transit"] for p in rows), proof["closing"])
        run.eq(f"{vt} proof difference", 0, proof["difference"])
        data = d["data"]
        if view in ("by-source", "by-destination"):
            key = "src" if view == "by-source" else "dst"
            groups = defaultdict(list)
            for p in rows:
                if not sel or p[key] in sel:
                    groups[p[key]].append(p)
            got_g = {r["site_id"]: r for r in data}
            run.true(f"{vt} sites", set(got_g) == set(groups), f"{sorted(got_g)} vs {sorted(groups)}")
            for sid, ps in groups.items():
                g = got_g.get(sid, {})
                run.true(f"{vt} {NAMES[sid]} label", g.get("site") == ps[0]["from" if key == "src" else "to"])
                run.eq(f"{vt} {NAMES[sid]} count", len(ps), g.get("count"))
                for k, f in (("period_dispatched_value", "p_sent"), ("period_received_value", "p_recv"), ("period_returned_value", "p_ret"), ("known_pending_value", "transit")):
                    run.eq(f"{vt} {NAMES[sid]} {k}", sum(p[f] for p in ps), g.get(k))
        if view == "warehouse-movement":
            groups = defaultdict(list)
            for p in rows:
                groups[f"{p['from']} → {p['to']}"].append(p)
            got_g = {r["route"]: r for r in data}
            run.true(f"{vt} routes", set(got_g) == set(groups), f"{sorted(got_g)} vs {sorted(groups)}")
            for route, ps in groups.items():
                for k, f in (("period_dispatched_value", "p_sent"), ("period_received_value", "p_recv"), ("known_pending_value", "transit")):
                    run.eq(f"{vt} {route} {k}", sum(p[f] for p in ps), got_g.get(route, {}).get(k))
        if view == "by-item":
            qty = defaultdict(lambda: defaultdict(float))
            for p in rows:
                for e in p["events"]:
                    for line in e.get("items") or []:
                        k = (line.get("item_id"), line.get("unit", ""))
                        qty[k][e["txn_type"]] += line.get("quantity") or 0
                        if e["txn_type"] == "transfer_out":
                            qty[k]["value"] += line.get("amount") or 0
            got_g = {(r["item_id"], r["unit"]): r for r in data}
            run.true(f"{vt} items", set(got_g) == set(qty), f"{sorted(got_g)} vs {sorted(qty)}")
            for k, q in qty.items():
                g = got_g.get(k, {})
                run.eq(f"{vt} {k[1]} dispatched qty", q["transfer_out"], g.get("dispatched_quantity"), 0.0001)
                run.eq(f"{vt} {k[1]} received qty", q["transfer_in"], g.get("received_quantity"), 0.0001)
                run.eq(f"{vt} {k[1]} returned qty", q["return_in"], g.get("returned_quantity"), 0.0001)
                run.eq(f"{vt} {k[1]} qty on the road", q["transfer_out"] - q["transfer_in"] - q["return_in"], g.get("in_transit_quantity"), 0.0001)
                run.eq(f"{vt} {k[1]} dispatched value", q["value"], g.get("dispatched_value"))
        if view == "value-impact":
            site = defaultdict(lambda: {"inc": 0.0, "dec": 0.0})
            for p in rows:
                for e in p["events"]:
                    if within(e["txn_date"], start, end) and (not sel or e["site_id"] in sel):
                        site[e["site_id"]]["dec" if e["txn_type"] == "transfer_out" else "inc"] += ev_value(e)
                        expected_site = p["src"] if e["txn_type"] in ("transfer_out", "return_in") else p["dst"]
                        run.true(f"{vt} {p['no']} {e['txn_type']} booked on the right site", e["site_id"] == expected_site)
            got_g = {r["site_id"]: r for r in data}
            run.true(f"{vt} sites", set(got_g) == set(site), f"{sorted(got_g)} vs {sorted(site)}")
            for sid, v in site.items():
                g = got_g.get(sid, {})
                run.eq(f"{vt} {NAMES.get(sid)} asset increase", v["inc"], g.get("asset_increase"))
                run.eq(f"{vt} {NAMES.get(sid)} asset decrease", v["dec"], g.get("asset_decrease"))
                run.eq(f"{vt} {NAMES.get(sid)} net", v["inc"] - v["dec"], g.get("net_asset_change"))
                run.eq(f"{vt} {NAMES.get(sid)} income", 0, g.get("income"))
                run.eq(f"{vt} {NAMES.get(sid)} expense", 0, g.get("expense"))
            if not sel and not scope:
                change = sum(p["transit"] - p["opening"] for p in rows)
                run.eq(f"{vt} COMPANY site net + goods on the road change = 0", 0, sum(v["inc"] - v["dec"] for v in site.values()) + change)
                run.eq(f"{vt} company_net_change tile", 0, s.get("company_net_change"))
                run.eq(f"{vt} in_transit_change tile", change, s.get("in_transit_change"))
        if view == "exceptions":
            run.true(f"{vt} no over-receipt exceptions", data == [] and all(p["transit"] >= 0 for p in rows), json.dumps(data)[:200])
    return payloads


def tie_twin_sites(run, exp, start, end, tag):
    """Per transfer: sender's card minus = receiver's card plus (counted on receipt) = transfer report period received."""
    cs = run.get("/api/dashboard/company-report/current_status_v1", {"site_id": "all", "from_date": start or "2000-01-01", "to_date": end})
    drill = run.get("/api/simple-reports/company/partb-drilldown", {"field": "transfer_net", "date_from": start or "2000-01-01", "date_to": end})
    if not cs or not drill:
        return
    cards = {r["site_id"]: r for r in cs["site_table"]}
    run.eq(f"{tag} CARD company transfer net = 0", 0, cs["company_totals"]["transfer_net_effect"])
    run.eq(f"{tag} CARD Σ site transfer net = 0", 0, sum(r["transfer_net_effect"] for r in cards.values()))
    run.eq(f"{tag} CARD Σ sent = Σ received", sum(r["transfer_sent"] for r in cards.values()), sum(r["transfer_received"] for r in cards.values()))
    for sid, card in cards.items():
        run.eq(f"{tag} CARD {card['site_name']} sent = report received from it", sum(p["p_recv"] for p in exp if p["src"] == sid), card["transfer_sent"])
        run.eq(f"{tag} CARD {card['site_name']} received = report received into it", sum(p["p_recv"] for p in exp if p["dst"] == sid), card["transfer_received"])
    rows = defaultdict(list)
    for r in drill["rows"]:
        rows[r.get("transfer_id")].append(r)
    run.eq(f"{tag} DRILL company transfer net = 0", 0, drill["meta"]["total"])
    for p in exp:
        mine = rows.get(p["id"], [])
        plus = sum(r["amount"] for r in mine if r["amount"] > 0)
        minus = sum(r["amount"] for r in mine if r["amount"] < 0)
        run.eq(f"{tag} TWIN {p['no']} sender + = receiver − ", plus, -minus)
        run.eq(f"{tag} TWIN {p['no']} sender side = period received", p["p_recv"], plus)
        run.true(f"{tag} TWIN {p['no']} sides on the right sites", all((r["site"] == NAMES[p["src"]]) == (r["amount"] > 0) and r["side"].startswith("Sent" if r["amount"] > 0 else "Received") for r in mine))


def tie_aliases(run, register, start, end, tag):
    want = register["sections"]
    n10 = run.get("/api/inventory-reports/transfers", {"date_from": start, "date_to": end})
    i17 = run.get("/api/reports/inventory/transfer-register", {"period": "custom", "from_date": start or "2000-01-01", "to_date": end})
    d09 = [run.get("/api/detailed-reports/site-transfers", {"date_from": start, "date_to": end, "page": page, "limit": 2}) for page in (1, 2, 3)]
    for name, got in (("N10", n10), ("I17", i17), ("D09", d09[0])):
        if not got:
            continue
        g = got["sections"]
        want_rows = {p["source_id"] for p in want["positions"]}
        run.true(f"{tag} {name} = T06 rows", {p["source_id"] for p in g["positions"]} == want_rows)
        for k in ("total_transfers", "known_dispatched_value", "period_dispatched_value", "in_transit_value", "period_received_value", "period_returned_value"):
            run.eq(f"{tag} {name} {k} = T06", want["summary"][k], g["summary"][k])
    if all(d09):
        cards = [c["source_id"] for d in d09 for c in d["cards"]]
        run.true(f"{tag} D09 pages cover every transfer once", sorted(cards) == sorted(p["source_id"] for p in want["positions"]) and d09[0]["total"] == len(want["positions"]))
    return {"N10": n10, "I17": i17, "D09": d09[0]}


def tie_export(run, name, payload, tag):
    r = run.s.post(f"{BASE_URL}/api/export/report", json={"report_name": name, "data": payload, "format": "excel", "readable": True}, timeout=180)
    pdf = run.s.post(f"{BASE_URL}/api/export/report", json={"report_name": name, "data": payload, "format": "pdf", "readable": True}, timeout=180)
    run.true(f"{tag} {name} PDF opens", pdf.status_code == 200 and pdf.content.startswith(b"%PDF"), str(pdf.status_code))
    if r.status_code != 200:
        run.true(f"{tag} {name} excel", False, f"HTTP {r.status_code} {r.text[:120]}")
        return
    sheet = tables(openpyxl.load_workbook(io.BytesIO(r.content)))
    # Readable export: human headings, no raw ID columns, values still numeric with paise.
    summary = {row.get("Field"): row.get("Value") for row in sheet.get("Summary", [])}
    for k, v in payload["sections"]["summary"].items():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            run.eq(f"{tag} {name} export summary {k}", v, float(summary.get(export_label(k)) if summary.get(export_label(k)) is not None else -999999))
    for section, title in (("positions", "Transfers"), ("breakdown", "Breakdown"), ("item_lines", "Item Lines"), ("sources", "Stock Movements")):
        want, got = payload["sections"].get(section) or [], sheet.get(title, [])
        if section == "breakdown" and want == payload["sections"].get("positions"):
            want = []  # readable export prints identical Breakdown rows once, under Transfers
        run.true(f"{tag} {name} export {section} row count", len(want) == len(got), f"{len(got)} vs {len(want)}")
        if got:
            run.true(f"{tag} {name} export {section} has no raw ID column", not any(h.endswith((" Id", " Ids")) or h == "Id" for h in got[0]), str(list(got[0])))
        for w, g in zip(want, got):
            for col, value in w.items():
                if isinstance(value, (int, float)) and not isinstance(value, bool) and not READABLE_HIDDEN.search(col):
                    run.eq(f"{tag} {name} export {section} {w.get('transfer_no') or w.get('site') or w.get('route') or w.get('item')} {col}", value, float(g.get(export_label(col)) or 0), 0.005)


def main():
    transfers, by_t, challans, bills = asyncio.run(load())
    owner = Run(login_session("FU1750", "9017532522"))
    proof = {"transfers": [{"no": t["transfer_no"], "date": t["transfer_date"], "from": NAMES[t["source_site_id"]], "to": NAMES[t["destination_site_id"]],
                            "status": t["status"], "movements": [(e["txn_date"], e["txn_type"], NAMES[e["site_id"]], ev_value(e)) for e in sorted(by_t[t["id"]], key=lambda x: x["txn_date"])]}
                           for t in sorted(transfers, key=lambda x: x["transfer_date"])], "windows": {}}
    # No internal transfer may create a supplier bill, purchase or income; its challan is internal with no money effect.
    owner.true("RAW no bill created from a transfer", bills == [], str(bills))
    owner.true("RAW transfer challans are internal, no financial effect",
               all(c.get("financial_effect") == "none" and c.get("party_type") == "internal" for c in challans), str(len(challans)))
    for t in transfers:
        for e in by_t[t["id"]]:
            want_site = t["source_site_id"] if e["txn_type"] in ("transfer_out", "return_in") else t["destination_site_id"]
            owner.true(f"RAW {t['transfer_no']} {e['txn_type']} stock movement on the right site", e["site_id"] == want_site)
    for start, end in WINDOWS:
        for scope in SCOPES:
            tag = f"{start or 'ALL'}..{end} {','.join(f'{k}={v[:4]}' for k, v in scope.items()) or 'company'}"
            exp = oracle(transfers, by_t, start, end, scope)
            sel = set((scope.get("site_ids") or "").split(",")) - {""}
            payloads = tie_views(owner, exp, start, end, scope, tag, sel)
            if not scope:
                tie_twin_sites(owner, exp, start, end, tag)
                aliases = tie_aliases(owner, payloads["register"], start, end, tag) if "register" in payloads else {}
                if (start, end) in ((None, TODAY), ("2026-07-21", "2026-08-01"), ("2026-08-03", "2026-08-13")):
                    for view, payload in payloads.items():
                        tie_export(owner, f"Transfer {view}", payload, tag)
                    for name, payload in aliases.items():
                        if payload:
                            tie_export(owner, name, payload, tag)
                proof["windows"][f"{start or 'ALL'}..{end}"] = {p["no"]: {k: p[k] for k in ("sent", "recv", "ret", "transit", "p_sent", "p_recv", "p_ret", "status")} for p in exp}
        print(start, end, "checks", owner.checks, "failures", len(owner.failures), flush=True)
    # Single-site actors: only transfers touching their site; the other site's name is masked; D09 is scoped too.
    viewers = []
    for role, phone, own in (("site_a_viewer", "9017532602", A), ("site_b_viewer", "9017532603", B)):
        v = Run(login_session("FU1750", phone))
        for start, end in ((None, TODAY), ("2026-07-21", "2026-08-01")):
            exp = oracle(transfers, by_t, start, end, {}, allowed=[own])
            tie_views(v, exp, start, end, {}, f"{role} {start or 'ALL'}..{end}", {own})
            d = v.get("/api/detailed-reports/site-transfers", {"date_from": start, "date_to": end, "limit": 200})
            if d:
                v.true(f"{role} D09 scoped rows", {c["source_id"] for c in d["cards"]} == {p["id"] for p in exp})
        r = v.s.get(f"{BASE_URL}/api/site-transfer-reports/register", params={"site_ids": OFFICE}, timeout=60)
        v.true(f"{role} foreign site refused", r.status_code == 403, str(r.status_code))
        viewers.append({"role": role, "checks": v.checks, "failures": v.failures})
        owner.failures += [f"{role}: {f}" for f in v.failures]
        owner.checks += v.checks
    json.dump({"checks": owner.checks, "failures": owner.failures, "viewers": viewers, "proof": proof},
              open('/app/test_reports/batch4/site_transfers_tie.json', 'w'), indent=1, default=str)
    print("checks", owner.checks, "failures", len(owner.failures))
    for f in owner.failures[:60]:
        print("  ", f)


if __name__ == "__main__":
    main()
