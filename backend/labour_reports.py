"""Contractor Haazri Report and the daily site summary (owner 2026-11-26). Read-only over the Labour Register: no money moves.
Headcount = people on full / half days (overtime is the same people, shown apart); man-days = full + ½ × half."""
import calendar
import re
from collections import defaultdict
from datetime import date, timedelta

from fastapi import HTTPException

from deps import db
from labour_register import query_of, today
from rejected_rule import counting
from supplier_settlement import money

LIMIT = 20000
RECENT_DAYS = 7
FIELDS = {"_id": 0, "id": 1, "entry_no": 1, "entry_date": 1, "site_id": 1, "site_name": 1, "party_id": 1, "party_name": 1,
          "attendance": 1, "work": 1, "total_amount": 1, "bill_id": 1, "checked_status": 1, "deal_part_id": 1, "fixed_deal": 1}


def month_bounds(month):
    if not re.fullmatch(r"\d{4}-\d{2}", month or "") or not 1 <= int(month[5:]) <= 12:
        raise HTTPException(400, "Mahina YYYY-MM me")
    last = calendar.monthrange(int(month[:4]), int(month[5:]))[1]
    return f"{month}-01", f"{month}-{last:02d}", last


def heads(entry):
    """(headcount, man-days, overtime count, {service: headcount}) of one entry's attendance."""
    count = man_days = overtime = 0.0
    by_service = defaultdict(float)
    for line in entry.get("attendance") or []:
        n = line.get("count") or 0
        if line.get("day_type") == "overtime":
            overtime += n
            continue
        count += n
        man_days += n * (0.5 if line.get("day_type") == "half" else 1.0)
        by_service[line.get("item_name") or "Service"] += n
    return count, man_days, overtime, by_service


def work_of(entry, into):
    for line in entry.get("work") or []:
        if line.get("quantity"):
            into[(line.get("item_name") or "Kaam", line.get("unit") or "")] += line["quantity"]


def has_work(entry):
    return any(l.get("count") for l in entry.get("attendance") or []) or any(l.get("quantity") for l in entry.get("work") or [])


def qty(n):
    return round(n, 4)


async def contractor_month(user, month, site_ids=None, party_id=None):
    """One row per contractor × site for the month: days, headcount, man-days, work done, billed and still to bill."""
    start, end, last = month_bounds(month)
    rows = await db.labour_register.find(counting(query_of(user, date_from=start, date_to=end, site_ids=site_ids, party_id=party_id, status="active")),
                                         FIELDS).limit(LIMIT + 1).to_list(LIMIT + 1)
    if len(rows) > LIMIT:
        raise HTTPException(409, "Is mahine bahut entries hain; site ya contractor chunkar dekhiye")
    groups = {}
    for e in rows:
        g = groups.setdefault((e["party_id"], e["site_id"]), {
            "party_id": e["party_id"], "party_name": e.get("party_name") or "", "site_id": e["site_id"], "site_name": e.get("site_name") or "",
            "days": set(), "attendance_days": set(), "headcount": 0.0, "man_days": 0.0, "overtime": 0.0, "by_service": defaultdict(float),
            "work": defaultdict(float), "amount": 0.0, "billed": 0.0, "unbilled": 0.0, "entries": 0, "unbilled_entries": 0, "last_date": ""})
        count, man_days, overtime, by_service = heads(e)
        if has_work(e):
            g["days"].add(e["entry_date"])
        if count:
            g["attendance_days"].add(e["entry_date"])
        g["headcount"] += count
        g["man_days"] += man_days
        g["overtime"] += overtime
        for name, n in by_service.items():
            g["by_service"][name] += n
        work_of(e, g["work"])
        amount = e.get("total_amount") or 0
        g["amount"] += amount
        g["billed" if e.get("bill_id") else "unbilled"] += amount
        g["entries"] += 1
        g["unbilled_entries"] += 0 if e.get("bill_id") or e.get("fixed_deal") else 1
        g["last_date"] = max(g["last_date"], e["entry_date"])
    from labour_deals import month_parts
    deals = await month_parts(user, rows, start, end, site_ids, party_id)
    for key, deal in deals.items():     # a deal whose installment was billed this month shows even without an entry this month
        if key not in groups and any(p.get("month_kist") for p in deal["parts"]):
            groups[key] = {"party_id": key[0], "party_name": deal["party_name"], "site_id": key[1], "site_name": deal["site_name"], "days": set(),
                           "attendance_days": set(), "headcount": 0.0, "man_days": 0.0, "overtime": 0.0, "by_service": {}, "work": {}, "amount": 0.0,
                           "billed": 0.0, "unbilled": 0.0, "entries": 0, "unbilled_entries": 0, "last_date": ""}
    out = []
    for g in groups.values():
        days = len(g["days"])
        out.append({**{k: g[k] for k in ("party_id", "party_name", "site_id", "site_name", "entries", "unbilled_entries", "last_date")},
                    "days": days, "headcount": qty(g["headcount"]), "man_days": qty(g["man_days"]), "overtime": qty(g["overtime"]),
                    "avg_headcount": qty(g["headcount"] / len(g["attendance_days"])) if g["attendance_days"] else 0.0,
                    "by_service": [{"service": k, "headcount": qty(v)} for k, v in sorted(g["by_service"].items())],
                    "work": [{"service": k[0], "unit": k[1], "quantity": qty(v)} for k, v in sorted(g["work"].items())],
                    "amount": money(g["amount"]), "billed": money(g["billed"]), "unbilled": money(g["unbilled"]),
                    "parts": (deals.get((g["party_id"], g["site_id"])) or {}).get("parts", [])})
    out.sort(key=lambda r: (r["party_name"].lower(), r["site_name"].lower()))
    totals = {k: money(sum(r[k] for r in out)) for k in ("amount", "billed", "unbilled")}
    totals.update({k: qty(sum(r[k] for r in out)) for k in ("headcount", "man_days", "overtime")})
    totals.update({"contractors": len({r["party_id"] for r in out}), "sites": len({r["site_id"] for r in out}), "rows": len(out),
                   "entries": sum(r["entries"] for r in out), "unbilled_entries": sum(r["unbilled_entries"] for r in out)})
    return {"month": month, "from": start, "to": end, "days_in_month": last, "rows": out, "totals": totals}


async def site_day(company_id, site_id, day):
    """One site, one day: who worked (headcount, man-days, work) and which recently seen contractors have no entry yet."""
    since = (date.fromisoformat(day) - timedelta(days=RECENT_DAYS)).isoformat()
    base = counting({"company_id": company_id, "site_id": site_id, "status": "active"})
    entries = await db.labour_register.find({**base, "entry_date": day}, FIELDS).to_list(500)
    recent = await db.labour_register.aggregate([
        {"$match": {**base, "entry_date": {"$gte": since, "$lt": day}}},
        {"$group": {"_id": "$party_id", "name": {"$last": "$party_name"}, "last": {"$max": "$entry_date"}}}]).to_list(500)
    people = {}
    for e in entries:
        p = people.setdefault(e["party_id"], {"party_id": e["party_id"], "party_name": e.get("party_name") or "", "entries": 0,
                                              "headcount": 0.0, "man_days": 0.0, "overtime": 0.0, "work": defaultdict(float),
                                              "by_service": defaultdict(float), "unchecked": 0})
        count, man_days, overtime, by_service = heads(e)
        p["entries"] += 1
        p["headcount"] += count
        p["man_days"] += man_days
        p["overtime"] += overtime
        p["unchecked"] += e.get("checked_status") in (None, "", "unchecked")
        for name, n in by_service.items():
            p["by_service"][name] += n
        work_of(e, p["work"])
    contractors = sorted(({**{k: p[k] for k in ("party_id", "party_name", "entries", "unchecked")},
                           "headcount": qty(p["headcount"]), "man_days": qty(p["man_days"]), "overtime": qty(p["overtime"]),
                           "by_service": [{"service": k, "headcount": qty(v)} for k, v in sorted(p["by_service"].items())],
                           "work": [{"service": k[0], "unit": k[1], "quantity": qty(v)} for k, v in sorted(p["work"].items())]}
                          for p in people.values()), key=lambda r: r["party_name"].lower())
    missing = sorted(({"party_id": r["_id"], "party_name": r.get("name") or "", "last_date": r["last"]} for r in recent if r["_id"] not in people),
                     key=lambda r: r["party_name"].lower())
    return {"site_id": site_id, "day": day, "entries": len(entries), "contractors": contractors, "missing": missing,
            "headcount": qty(sum(c["headcount"] for c in contractors)), "man_days": qty(sum(c["man_days"] for c in contractors)),
            "overtime": qty(sum(c["overtime"] for c in contractors)), "future": day > today()}
