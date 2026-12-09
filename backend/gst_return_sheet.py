"""1M GST Return Sheet, month by month: RA bill GST, Govt GST TDS, supplier ITC, GST we deposited. Only information: the CA files the return."""
import asyncio
import calendar
import hashlib
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from deps import db
from supplier_settlement import money
from universal_book import blocks as b
from universal_book.filters import day_text, period_text

R = "rupee"
PARTS = ("ra", "missing", "govt_cut", "itc", "itc_no_gstin", "deposited")
HIDDEN = {"itc": "Supplier ITC (bills)", "itc_no_gstin": "ITC, bina GSTIN (bills)", "deposited": "GST jama (payments)"}
FILES = {"pdf": ("application/pdf", "pdf"), "excel": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx")}


def _sum(rows, key="amount"):
    return money(sum(r.get(key) or 0 for r in rows))


def summary_rows(data: dict, hidden=()) -> list[dict]:
    """RA bill GST − ITC (GSTIN) − Govt GST TDS − deposited = bacha (aur dena) or zyada; a hidden part leaves the result blank."""
    out = []
    for m in sorted({r["month"] for k in PARTS for r in data[k]}):
        of = lambda k, key="amount", m=m: _sum([r for r in data[k] if r["month"] == m], key)
        row = {"month": m, "ra_gst": of("ra", "gst"), "itc": of("itc"), "govt_cut": of("govt_cut"), "deposited": of("deposited"),
               "itc_no_gstin": of("itc_no_gstin"), "missing": sum(1 for r in data["missing"] if r["month"] == m)}
        net = None if hidden else money(row["ra_gst"] - row["itc"] - row["govt_cut"] - row["deposited"])
        out.append({**row, "net": net, "verdict": "Poora haq nahi" if net is None else "Bacha: aur dena" if net > 0 else "Zyada: aage" if net < 0 else "Barabar"})
    return out


def section(data: dict, hidden=(), key="gst_return", title="GST Return Sheet") -> dict:
    rows = summary_rows(data, hidden)
    when, ref, orig = b.col("month", "Month", "month"), b.col("ref", "No"), b.col("orig", "Cancel: asli mahina")
    t = lambda name, cols, items, fields: b.table(name, cols, items, total={"month": "Total", **{f: _sum(items, f) for f in fields}})
    return b.section(key, title, "Mahine ka GST: RA bill ka GST, Govt ka kaata GST TDS, supplier ITC aur humne jama kiya", [
        b.tiles([b.tile("RA bill ka GST", _sum(data["ra"], "gst")), b.tile("Supplier ITC (GSTIN)", _sum(data["itc"])), b.tile("Govt ne kaata GST TDS", _sum(data["govt_cut"])),
                 b.tile("Humne jama kiya", _sum(data["deposited"])), b.tile("RA bill GST nahi bhara", len(data["missing"]), "count", sub="receipts")]),
        b.heading("Saar (sirf jaankari, faisla CA karega)"),
        t("Saar", [when, b.col("ra_gst", "RA bill ka GST", R), b.col("itc", "Supplier ITC (GSTIN)", R), b.col("govt_cut", "Govt GST TDS", R), b.col("deposited", "Jama kiya", R),
                   b.col("net", "Bacha (+) / Zyada (−)", R), b.col("verdict", "Matlab"), b.col("itc_no_gstin", "ITC bina GSTIN (alag, ghataya nahi)", R), b.col("missing", "GST nahi bhara", "count")],
          rows, ["ra_gst", "itc", "govt_cut", "deposited", "itc_no_gstin"]),
        b.heading("RA bill ka GST"),
        t("RA bill ka GST", [when, b.col("date", "Date", "date"), b.col("ra_bill", "RA bill no"), ref, orig, b.col("site", "Site"), b.col("gross", "Gross", R), b.col("gst", "GST", R),
                             b.col("net", "Bina GST", R)], data["ra"], ["gross", "gst", "net"]),
        b.heading("Govt ne kaata GST TDS"),
        t("Govt GST TDS", [when, b.col("date", "Date", "date"), ref, orig, b.col("party", "RA bill"), b.col("site", "Site"), b.col("amount", "GST TDS", R)], data["govt_cut"], ["amount"]),
        b.heading("Supplier ITC (GSTIN wale bills)"),
        t("Supplier ITC", [when, b.col("date", "Date", "date"), ref, b.col("party", "Party"), b.col("gstin", "GSTIN"), b.col("site", "Site"), b.col("amount", "GST", R)], data["itc"], ["amount"]),
        b.heading("ITC, bina GSTIN (alag)"),
        t("ITC bina GSTIN", [when, b.col("date", "Date", "date"), ref, b.col("party", "Party"), b.col("site", "Site"), b.col("amount", "GST", R)], data["itc_no_gstin"], ["amount"]),
        b.heading("Humne jama kiya"),
        t("GST jama", [when, b.col("date", "Date", "date"), ref, b.col("challan", "Challan / UTR"), b.col("site", "Site"), b.col("amount", "Amount", R)], data["deposited"], ["amount"]),
        b.heading("RA bill GST nahi bhara"),
        t("RA bill GST nahi bhara", [when, b.col("date", "Date", "date"), ref, orig, b.col("ra_bill", "RA bill no"), b.col("site", "Site"), b.col("gross", "Gross", R)], data["missing"], ["gross"]),
        hidden and b.note("Yeh dekhne ka haq nahi: " + ", ".join(HIDDEN[k] for k in hidden if k in HIDDEN) + ". Isliye Saar ka bacha / zyada khaali hai."),
        b.note("Sirf jaankari. Rejected entry nahi gini. GST jama us GST mahine me gina hai jo payment par likha hai. "
               "Bina GSTIN wale bill ka ITC alag dikhaya hai, Bacha / Zyada me ghataya nahi (GSTIN ke bina ITC claim nahi hota). "
               "Opening (app se pehle ka) GST TDS yahan kisi mahine me nahi gina: woh Tax Office ke ledger me ek baar Opening b/f hai. "
               "Cancel: usi mahine cancel hui receipt nahi dikhti; baad ke mahine (ya agle FY) me cancel hui to apne mahine me rehti hai aur cancel ke mahine me minus line aati hai. "
               "RA bill ka GST receipt par bhara box hai (khaali ho to 'nahi bhara' list me); app andaza nahi lagata. Asli return CA bharega."),
    ])


async def tax_office_data(user: dict, month: str) -> tuple[dict, list]:
    """Tax Office side: the same entries as its GST month table (same FY window), plus each receipt's RA bill GST box."""
    from receipt_reports import receipt_report
    from tax_office import GST_PARTS, PART_RIGHT, cancel_dates, gst_months, sees
    y = int(month[:4]) if month[5:] >= "04" else int(month[:4]) - 1
    end = f"{y + 1}-03-31"
    found, report = await asyncio.gather(gst_months(user, f"{y}-04-01", end, None, items=True), receipt_report(user, None, end, None))
    items = next((r["items"] for r in found if r["month"] == month), {k: [] for k in GST_PARTS})
    receipts = [r for r in report["sections"]["positions"] if r["source_type"] == "receipt" and r.get("status") != "not_yet_effective"]
    gone = await cancel_dates(user["company_id"], [r["source_id"] for r in receipts])
    live = []   # G3: (receipt, +1 its own month / -1 a later cancel month, asli mahina); cancelled in its own month = left out
    for r in receipts:
        m, cancel = r["date"][:7], gone.get(r["source_id"])
        if cancel and cancel[:7] == m:
            continue
        if m == month:
            live.append((r, 1, "", r["date"]))
        if cancel and cancel[:7] == month:
            live.append((r, -1, m, cancel))
    docs = {d["id"]: d async for d in db.govt_receipts.find({"company_id": user["company_id"], "id": {"$in": [r["source_id"] for r, *_ in live]}}, {"_id": 0, "id": 1, "ra_bill_gst": 1})}
    data = {k: [{**i, "month": month} for i in items[k]] for k in GST_PARTS}
    data["ra"], data["missing"] = [], []
    for r, sign, orig, day in live:
        gst = (docs.get(r["source_id"]) or {}).get("ra_bill_gst")
        row = {"month": month, "date": day, "ref": r["receipt_no"], "orig": orig, "ra_bill": r["ra_bill_no"], "site": r["site"], "gross": sign * r["recorded_gross"],
               "link": f"/receipts/{r['source_id']}"}
        if gst is None:
            data["missing"].append(row)
        else:
            data["ra"].append({**row, "gst": sign * money(gst), "net": sign * money(r["recorded_gross"] - gst)})
    return data, [k for k, right in PART_RIGHT.items() if not sees(user, right)]


def desk_data(d) -> dict:
    """CA Master Book side: only the In Audit entries of the CA's period and sites (same rows as its Tax Credit section)."""
    from tax_office import office_id
    month = lambda r: r["date"][:7]
    data = {k: [] for k in PARTS}
    orig = lambda r: ((d.ra_gst.get(r.get("source_id")) or {}).get("receipt_date") or "")[:7]
    # G3: a receipt cancelled in its own month leaves no line; a later cancel keeps the receipt's month and takes it back in the cancel month.
    same = {r.get("source_id") for r in d.rows["govt"] if r.get("record_type") == "receipt_reversal" and orig(r) == month(r)}
    for r in d.rows["govt"]:
        if r.get("source_id") in same:
            continue
        src = d.ra_gst.get(r.get("source_id")) or {}
        back = r.get("record_type") == "receipt_reversal"
        base = {"month": month(r), "date": r["date"], "ref": r["ref"], "orig": orig(r) if back else "", "ra_bill": r.get("ra_bill") or "", "site": r.get("site") or "",
                "gross": r.get("gross") or 0, "link": r.get("link")}
        if r.get("record_type") == "original" and (r.get("gross") or 0) > 0:
            gst = src.get("ra_bill_gst")
            if gst is None:
                data["missing"].append(base)
            else:
                data["ra"].append({**base, "gst": money(gst), "net": money(base["gross"] - gst)})
        elif back:   # a cancelled receipt takes its RA bill GST back
            if src.get("ra_bill_gst") is None:
                data["missing"].append(base)
            else:
                data["ra"].append({**base, "gst": -money(src["ra_bill_gst"]), "net": money(base["gross"] + src["ra_bill_gst"])})
        if r.get("gst"):
            data["govt_cut"].append({**base, "party": base["ra_bill"] or "Govt receipt", "amount": r["gst"]})
    from ca_book.reports import PAID
    gst_office = office_id(d.cid, "gst")
    for key in PAID:
        for r in d.rows.get(key, []):
            if r.get("pid") == gst_office:
                data["deposited"].append({"month": (r.get("tax_period") or "")[:7] or month(r), "date": r["date"], "ref": r["ref"], "challan": r.get("challan") or "",
                                          "site": r.get("site") or "", "amount": r["amount"], "link": r.get("link")})
    for r in d.register:
        if r["gst"] and (r["status"] or "").lower() != "rejected":
            data["itc" if r["state"] else "itc_no_gstin"].append({"month": month(r), "date": r["date"], "ref": r["ref"], "party": r["party"], "gstin": r["gstin"] if r["state"] else "",
                                                                   "site": r.get("site") or "", "amount": r["gst"]})
    return data


async def tax_office_file(user: dict, month: str, fmt: str) -> tuple[bytes, str, str]:
    from universal_book import pdf, xlsx
    if fmt not in FILES:
        raise HTTPException(404, "Choose pdf or excel")
    data, hidden = await tax_office_data(user, month)
    company = await db.companies.find_one({"id": user["company_id"]}, {"_id": 0, "name": 1}) or {}
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    start, end = f"{month}-01", f"{month}-{calendar.monthrange(int(month[:4]), int(month[5:]))[1]:02d}"
    meta = {"title": f"GST Return Sheet · {month}", "company": company.get("name") or "", "address": "", "scope": "All sites", "period": {"from": start, "to": end, "text": period_text((start, end))},
            "as_of": end, "as_of_text": day_text(end), "compare": None, "unit": "exact", "generated_at": now.strftime("%d %b %Y, %I:%M %p"), "generated_by": user.get("name") or "",
            "ref": hashlib.sha256(f"{user['company_id']}|gst|{month}|{now.isoformat()}".encode()).hexdigest()[:10].upper(), "checks": None, "failed": []}
    book = {"meta": meta, "sections": [{**section(data, hidden), "segment": "GST"}]}
    book["sections"][0]["blocks"] = [x for x in book["sections"][0]["blocks"] if b.filled(x)]
    content = (await asyncio.to_thread(pdf.render, book))[0] if fmt == "pdf" else await asyncio.to_thread(xlsx.render, book)
    return content, FILES[fmt][0], f"GST-Return-Sheet-{month}.{FILES[fmt][1]}"
