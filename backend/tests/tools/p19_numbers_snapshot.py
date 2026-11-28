"""Pocket 19: the numbers of the test companies' books, read only (GET), with how long each read took.
Run once on the code before Payment-TDS and once on today's code; the two files must hold the same numbers.
Usage: cd <backend dir of the code to read with> && python /app/backend/tests/tools/p19_numbers_snapshot.py OUT.json"""
import asyncio
import json
import os
import sys
import time

sys.path.insert(0, os.getcwd())
import httpx  # noqa: E402
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402

CODES = ("ST7301", "WA2606", "FU1750", "NI0901", "JO2026")
FY, END = "2026-04-01", "2026-11-27"   # every Payment-TDS test entry is dated 2026-11-28, after END
DROP = {"generated_at", "computed_at", "as_of", "request_id", "elapsed_ms", "cache", "cached", "took_ms", "duration_ms"}


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in sorted(value.items()) if k not in DROP}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


async def company(client, code):
    c = await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
    owner = await raw_db.users.find_one({"company_id": c["id"], "is_owner": True}, {"_id": 0})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": c["id"], "pv": owner.get("pin_version", 0)})}
    times, out = {}, {}

    async def get(name, path, **params):
        t = time.perf_counter()
        r = await client.get("/api" + path, headers=h, params=params)
        times[name] = round((time.perf_counter() - t) * 1000)
        return r.json() if r.status_code == 200 else {"status": r.status_code}
    kpis = await get("company_insights", "/simple-reports/company/detailed-analysis", date_from=FY, date_to=END)
    out["company_insights"] = {k["label"]: k["value"] for k in kpis.get("kpis", [])}
    dues = await get("dues_book", "/dues-advance-book", date_from=FY, date_to=END)
    out["dues_book"] = {"summary": dues.get("summary"), "types": [(t["type"], t["total"], sorted((r.get("party_id") or r.get("id") or r.get("name"), r.get("before"), r.get("billed"),
                                                                       r.get("paid"), r.get("baaki"), r.get("status")) for r in t["parties"])) for t in dues.get("types", [])]}
    pay = await get("outstanding_payables", "/reports/financial/outstanding-payables", from_date=FY, to_date=END)
    out["outstanding_payables"] = pay.get("summary") or pay.get("sections", {}).get("summary") or pay
    bank = await get("bank_book", "/reports/bank-book", from_date=FY, to_date=END)
    sec = bank.get("sections", {})
    out["bank_book"] = {"by_bank": sec.get("by_bank"), "entries": len(sec.get("entries") or []),
                        "debit": round(sum(e["debit"] for e in sec.get("entries") or []), 2), "credit": round(sum(e["credit"] for e in sec.get("entries") or []), 2)}
    audit = await get("audit_ca", "/audit-book", date_from=FY, date_to=END)
    out["audit_ca"] = {"summary": audit.get("summary"), "bank_check": audit.get("bank_check")}
    tally = await get("tally", "/ca-book/tally", date_from=FY, date_to=END)
    out["tally"] = {k: tally.get(k) for k in ("counts", "by_type", "debit", "credit", "balanced")}
    ca = await get("ca_master_book", "/ca-book/reports", date_from=FY, date_to=END)
    out["ca_master_book"] = [{"key": s.get("key"), "tiles": [(t["label"], t["value"]) for b in s.get("blocks") or [] if b and b.get("type") == "tiles" for t in b["items"]]}
                             for s in ca.get("sections", [])]
    cur = await get("current_status_individuals", "/simple-reports/company/party-individual-aggregate", date_from=FY, date_to=END)
    out["current_status_individuals"] = cur.get("grand_total")
    sup = await get("current_status_suppliers", "/simple-reports/company/supplier-aggregate", date_from=FY, date_to=END)
    out["current_status_suppliers"] = sup.get("grand_total", sup.get("status"))
    tax = await get("tax_report", "/reports/financial/tax-summary", from_date=FY, to_date=END)
    out["tax_report"] = tax.get("sections", {}).get("summary")
    parties = await raw_db.parties.find({"company_id": c["id"]}, {"_id": 0, "id": 1}).sort("id", 1).to_list(60)
    ledgers, t = {}, time.perf_counter()
    for p in parties:
        r = await client.get(f"/api/ledgers/{p['id']}", headers=h, params={"to_date": END, "page_size": 10000})
        body = r.json() if r.status_code == 200 else {}
        ledgers[p["id"]] = {"summary": body.get("summary"), "lines": [(e.get("date"), e.get("type"), e.get("debit"), e.get("credit"), e.get("balance")) for e in body.get("entries") or []]}
    times["ledgers_all_parties"] = round((time.perf_counter() - t) * 1000)
    out["ledgers"] = ledgers
    return clean(out), times


async def main(path):
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=300)
    numbers, times = {}, {}
    for code in CODES:
        numbers[code], times[code] = await company(client, code)
    await client.aclose()
    json.dump({"numbers": numbers, "times_ms": times}, open(path, "w"), indent=1, sort_keys=True, default=str)
    print("saved", path)


asyncio.run(main(sys.argv[1]))
