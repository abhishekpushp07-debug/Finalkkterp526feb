"""Phase 4: the figures of the speed-changed reports still agree with themselves (read-only, in-process).
    python figures_agree.py"""
import asyncio
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
logging.disable(logging.CRITICAL)
import httpx  # noqa: E402
import server  # noqa: E402

TOKENS = Path("/root/speed_baseline")
OWNERS = ["NI0901_9111100901", "FU1750_9017532522", "JO2026_9000000201", "WA2606_9111102606", "ST7301_9111107301"]


def near(a, b):
    return abs(round((a or 0) - (b or 0), 2)) <= 0.01


async def main():
    bad = 0
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as c:
        for who in OWNERS:
            h = {"Authorization": "Bearer " + (TOKENS / f"t_{who}").read_text().strip()}
            get = lambda path: c.get("/api/" + path, headers=h)  # noqa: E731
            lines = []
            # 1. Site Profit: total row = sum of site rows
            sp = (await get("reports/site-profit")).json()
            rows = sp.get("sites") or []
            for row_key, total_key in (("total_cost", "total_cost"), ("total_revenue", "total_revenue"), ("net_receipts", "total_receipts"), ("profit", "total_profit"), ("net_profit", "total_profit")):
                if rows and row_key in rows[0] and total_key in sp:
                    ok = near(sum(r.get(row_key) or 0 for r in rows), sp[total_key])
                    lines.append((f"site-profit {total_key}: {len(rows)} rows add to {round(sum(r.get(row_key) or 0 for r in rows), 2)} vs total {sp[total_key]}", ok))
            # 2. Current Status: grand total and the trace of the grand card
            trace = (await get("simple-reports/company/site-trace")).json()
            if "lines" in trace:
                off = [f"{l['label']} card {l['card_value']} vs entries {l['entries_total']}" for l in trace["lines"] if l["difference"] not in (None, 0)]
                off += [f"bridge {b['label']} diff {b['difference']}" for b in trace["bridges"] if not b["matches"]]
                lines.append((f"current-status grand card trace: {len(trace['lines'])} lines, {len(trace['bridges'])} bridges" + (f" -> OFF: {off}" if off else ""), not off))
            else:
                lines.append((f"site-trace answer: {str(trace)[:120]}", None))
            # 3. Company Insights: grand totals = sum of its site table
            ins = (await get("simple-reports/company/detailed-analysis")).json()
            table, grand = ins.get("site_table") or [], ins.get("grand_totals") or {}
            keys = [k for k in grand if table and isinstance(grand[k], (int, float)) and isinstance(table[0].get(k), (int, float))]
            # company-level cost that belongs to no site sits only in the grand card (company_other_cost), by design
            company_only = round((grand.get("company_other_cost") or 0) - sum(r.get("other_cost") or 0 for r in table), 2) if "company_other_cost" in grand else 0
            carries = {"other_cost", "total_cost", "total_expense", "company_other_cost"}
            off = [f"{k}: rows {round(sum(r.get(k) or 0 for r in table), 2)} vs grand {grand[k]}" for k in keys
                   if not near(sum(r.get(k) or 0 for r in table) + (company_only if k in carries else 0), grand[k])]
            lines.append((f"insights grand totals vs {len(table)} site rows on {len(keys)} figures (company-only cost {company_only})" + (f" -> OFF: {off[:6]}" if off else ""), not off if keys else None))
            # 4. Party register closing = that party's own ledger closing
            reg = (await get("simple-reports/people/transactions")).json()
            parties = (reg.get("sections") or {}).get("parties") or []
            checked = off = 0
            for p in parties[:12]:
                led = (await get(f"ledgers/{p['party_id']}?limit=10000")).json()
                if "summary" not in led:
                    continue
                checked += 1
                off += 0 if near(led["summary"]["closing_balance"], p["closing_balance"]) else 1
            lines.append((f"party register vs own ledger: {checked} parties compared, {off} different", (off == 0) if checked else None))
            # 5. Operations summary opens with its sections
            ops = (await get("reports/operations/summary-dashboard?period=fy")).json()
            lines.append((f"operations summary sections: {sorted((ops.get('sections') or {}).keys())}", bool(ops.get("sections"))))
            print(who)
            for text, ok in lines:
                bad += ok is False
                print(f"   {'OK  ' if ok else ('??  ' if ok is None else 'BAD ')}{text[:230]}")
    print("\nALL AGREE" if not bad else f"\n{bad} DISAGREE")

asyncio.run(main())
