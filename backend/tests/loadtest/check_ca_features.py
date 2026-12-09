"""A1 / A2 / H2 check on ST7301 (read only: no write except the audit line of one Excel download).
A2: Tax Office payments and Income Tax / GST refunds -> own ledgers, own section; A1: Govt receipt named deductions -> own ledgers;
pocket 8: changed sent vouchers come in Sudhaar; H2: batch entry list + Excel; a CA outside the batch period gets 404."""
import asyncio
import io
import os
import sys

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

sync = fixture.mongo()
import httpx  # noqa: E402
from auth import create_access_token  # noqa: E402
from ca_book import tally, tally_register as tr, tally_settings as ts  # noqa: E402
from server import app  # noqa: E402
from tax_office import office_id  # noqa: E402

real_load = ts.load


async def all_on(cid):
    s = await real_load(cid)
    return {**s, "start_date": None, "books_from": None, "sections": {k: True for k in s["sections"]}}


async def main():
    out, cid = {}, sync.companies.find_one({"code": "ST7301"})["id"]
    owner = sync.users.find_one({"company_id": cid, "is_owner": True})
    token = create_access_token({"user_id": owner["id"], "company_id": cid, "pv": owner.get("pin_version", 0)})
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", headers={"Authorization": f"Bearer {token}"}, timeout=120) as c:
        ts.load = all_on
        try:
            full = await resolve(token)
            m = await tally.Maker(full, "2025-04-01", "2026-12-31").load()
        finally:
            ts.load = real_load
        offices = {office_id(cid, h) for h in ("income_tax", "gst")}
        tax_v = [v for v in m.vouchers if v["section"] == "tax_paid" and (v["head"] == "supplier" or v["head"] == "received")]
        names = lambda v: [(m.ledgers[k]["name"], float(x)) for k, x in v["pairs"]]  # noqa: E731
        out["A2_tax_vouchers"] = [(v["head"], v["date"], names(v)) for v in tax_v]
        out["A2_no_party_ledger"] = all(not any(k.startswith("party:") and k[6:] in offices for k, _ in v["pairs"]) for v in tax_v)
        out["A2_no_other_income"] = all(not any(k == "other_income" for k, _ in v["pairs"]) for v in tax_v if v["head"] == "received")
        named = ("Labour Cess", "Royalty / Seigniorage", "Penalty / Time Extension", "Time Extension Held by Department")
        govt = [v for v in m.vouchers if v["head"] == "govt" and any(n in named for n, _ in names(v))]
        out["A1_named_vouchers"] = len(govt)
        out["all_balanced"] = all(sum(tally.paise(x) for _, x in v["pairs"]) == 0 for v in m.vouchers)
        page = await tr.mark(m)   # pocket 8: no old-rule exemption; a changed sent voucher is a Sudhaar item
        out["no_legacy_exemption"] = not any("legacy_fp" in v for v in m.vouchers)
        out["register_view"] = {k: page[k] for k in ("new", "in_file", "in_tally", "changed", "queued")}
        out["vouchers"] = len(m.vouchers)
        # H2
        b = sync.ca_tally_batches.find_one({"company_id": cid, "state": "imported"}, sort=[("number", 1)])
        r = await c.get(f"/api/ca-book/tally/batches/{b['id']}/entries")
        page = r.json()
        reg = sync.ca_tally_register.count_documents({"company_id": cid, "batch_id": b["id"]})
        out["H2_json"] = (r.status_code, len(page.get("rows", [])), reg, page["rows"][0] if page.get("rows") else None)
        f = await c.get(f"/api/ca-book/tally/batches/{b['id']}/entries/file")
        from openpyxl import load_workbook
        sheet = load_workbook(io.BytesIO(f.content)).active
        out["H2_excel"] = (f.status_code, f.headers.get("content-disposition"), sheet.max_row - 1, [x.value for x in sheet[1]])
        out["H2_missing"] = (await c.get("/api/ca-book/tally/batches/not-a-batch/entries")).status_code
        lensed = {**full, "ca_lens": {"date_from": "2020-01-01", "date_to": "2020-12-31", "site_ids": None}}
        try:
            await tr.entries_of(lensed, b["id"])
            out["H2_ca_outside_period"] = "SHOWN (bad)"
        except Exception as e:
            out["H2_ca_outside_period"] = getattr(e, "status_code", str(e))
    for k, v in out.items():
        print(k, v)


async def resolve(token):
    """The same user dict the API builds (rights, sites)."""
    from deps import get_current_user
    from fastapi.security import HTTPAuthorizationCredentials
    return await get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=token))


asyncio.run(main())
