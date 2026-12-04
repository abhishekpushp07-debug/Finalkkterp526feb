"""Batch15 control population: every entry the Checking screen covers + Roznamcha, as ONE scoped list.

Q05 O50 O51 O55 O56 O58 O60 L08 read these rows, so the same scope always gives the same counts. A challan that became a
bill is checked on its bill (same rule as the Checking screen), so it is not counted twice."""
import asyncio
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from access_control.salary_scope import salary_scope
from challan_numbers import refs_of, joined, source_challans
from financial_report_common import complete, requested_sites, scoped
from register_reports import entry_kind, face
from supplier_settlement import money

IST = ZoneInfo("Asia/Kolkata")
# collection -> (label, entry-date field, link type, reference field)
MODULES = {
    "challans": ("Challan", "challan_date", "challan", "challan_no"),
    "bills": ("Bill", "bill_date", "bill", "bill_no"),
    "payments": ("Payment", "payment_date", "payment", "payment_no"),
    "expenses": ("Other expense", "expense_date", "expense", "expense_no"),
    "govt_receipts": ("Govt receipt", "receipt_date", "receipt", "receipt_no"),
    "staff_advances": ("Staff advance", "advance_date", "staff_advance", "advance_no"),
    "salary_slips": ("Salary slip", "salary_date", "salary_slip", None),
    "roznamcha_expenses": ("Roznamcha", "expense_date", "wallet", None),
}
PENDING = ("unchecked", "flagged")
HEAVY = {"_id": 0, "line_items": 0, "attachments": 0, "allocations": 0, "earnings": 0, "deductions": 0, "employer_contributions": 0,
         "receipts": 0, "returns": 0, "invoiced_quantities": 0, "bill_references": 0}


def today_ist():
    return datetime.now(IST).date().isoformat()


def ist(stamp, minutes=False):
    """UTC ISO stamp -> IST date (or 'YYYY-MM-DD HH:MM')."""
    if not stamp:
        return None
    try:
        moment = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except ValueError:
        return str(stamp)[:16 if minutes else 10]
    moment = (moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)).astimezone(IST)
    return moment.strftime("%Y-%m-%d %H:%M") if minutes else moment.date().isoformat()


def utc_window(start, end):
    """IST calendar days -> UTC ISO bounds for created_at style stamps."""
    edge = lambda day: (datetime.combine(date.fromisoformat(day), datetime.min.time(), IST).astimezone(timezone.utc)).isoformat()  # noqa: E731
    return (edge(start) if start else None), edge((date.fromisoformat(end) + timedelta(days=1)).isoformat())


def days(since, until):
    return (date.fromisoformat(until) - date.fromisoformat(since)).days if since and until else None


def site_ids_of(user, site_ids=None):
    return scoped(user, site_ids).get("site_id", {}).get("$in")


async def names(company_id, collection, keys, field="name"):
    keys = [k for k in set(keys) if k]
    if not keys:
        return {}
    docs = await complete(collection, {"company_id": company_id, "id": {"$in": keys}}, limit=50000, projection={"_id": 0, "id": 1, field: 1})
    return {d["id"]: d.get(field) or "" for d in docs}


def amount_of(module, doc):
    if module in ("challans", "bills"):
        return face(doc)
    if module == "govt_receipts":
        return money(doc.get("gross_amount") or 0)
    if module == "salary_slips":
        return money(doc.get("salary_entitlement") if doc.get("salary_entitlement") is not None else doc.get("net_salary") or 0)
    return money(doc.get("amount") or 0)


def reversal_of(module, doc):
    """'reversal' = a minus/undo row, 'cancelled' = an original that was undone later, None = normal."""
    if module == "payments":
        kind = entry_kind(doc)
        return "reversal" if kind != "payment" else "cancelled" if doc.get("status") == "reversed" else None
    if module == "roznamcha_expenses":
        return "reversal" if doc.get("reverses_expense_id") else "cancelled" if doc.get("reversal_date") else None
    if module == "govt_receipts":
        return "reversal" if doc.get("record_type") == "collection_reversal" else None
    return "cancelled" if doc.get("status") == "cancelled" else None


def ref_of(module, doc):
    field = MODULES[module][3]
    if field:
        return doc.get(field) or ""
    if module == "salary_slips":
        return f"{doc.get('staff_name') or 'Staff'} · {doc.get('month') or ''}".strip(" ·")
    return " · ".join(x for x in (doc.get("wallet_name"), doc.get("purpose") or doc.get("category")) if x)


async def fetch(user, module, site_ids, start, end):
    field = MODULES[module][1]
    base = {"company_id": user["company_id"], **salary_scope(user, requested_sites(site_ids))} if module == "salary_slips" else scoped(user, site_ids)
    q = {**base, "is_deleted": {"$ne": True}}
    if end:
        q[field] = {"$lte": end, **({"$gte": start} if start else {})}
    if module == "challans":
        q["status"] = {"$ne": "converted"}
    return await complete(module, q, limit=100000, projection=HEAVY)


async def control_rows(user, start=None, end=None, site_ids=None, modules=tuple(MODULES)):
    """end=None -> every recorded entry (as-of reports); otherwise entry date inside start..end."""
    if modules == tuple(MODULES):
        # The older entry types and the Step-4 types are read side by side, then joined in the same order as before.
        rows, more = await asyncio.gather(_module_rows(user, start, end, site_ids, modules), new_type_rows(user, start, end, site_ids))
        rows += more
    else:
        rows = await _module_rows(user, start, end, site_ids, modules)
    rows.sort(key=lambda r: (r["date"] or "", r["entered_on"] or "", r["entry_id"]))
    return rows


async def _module_rows(user, start, end, site_ids, modules):
    cid = user["company_id"]
    found = dict(zip(modules, await asyncio.gather(*(fetch(user, m, site_ids, start, end) for m in modules))))
    if found.get("challans"):
        billed = await complete("bills", {"company_id": cid, "source_challan_id": {"$in": [c["id"] for c in found["challans"]]}},
                                limit=100000, projection={"_id": 0, "source_challan_id": 1})
        gone = {b["source_challan_id"] for b in billed}
        found["challans"] = [c for c in found["challans"] if c["id"] not in gone]
    docs = [(m, d) for m, rows in found.items() for d in rows]
    bill_challans = await source_challans(cid, found.get("bills") or [])
    company_no = lambda m, d: (d.get("company_challan_no") or "" if m == "challans" else  # noqa: E731
                               joined(refs_of(d, bill_challans.get(d.get("source_challan_id"))))["company_challan_nos"] if m == "bills" else "")
    parties, sites, people = await asyncio.gather(
        names(cid, "parties", [d.get("party_id") or d.get("staff_party_id") for _, d in docs]),
        names(cid, "sites", [d.get("site_id") for _, d in docs]),
        names(cid, "users", [u for _, d in docs for u in (d.get("created_by"), d.get("checked_by"), d.get("flagged_by"))]))
    rows = []
    for module, d in docs:
        label, field, link, _ = MODULES[module]
        party_id = d.get("party_id") or d.get("staff_party_id")
        party = parties.get(party_id) or d.get("staff_name") or d.get("paid_to") or ("Government" if module == "govt_receipts" else "")
        status = d.get("checked_status") or "unchecked"
        rows.append({"module": module, "kind": label, "source_type": link, "source_id": d.get("wallet_id") if module == "roznamcha_expenses" else d["id"],
                     "entry_id": d["id"], "source_entry_id": d["id"] if module == "roznamcha_expenses" else None, "ref": ref_of(module, d),
                     "company_challan_no": company_no(module, d), "party_id": party_id, "party": party, "party_type": d.get("party_type") or "",
                     "site_id": d.get("site_id"), "site": sites.get(d.get("site_id")) or "Unassigned", "date": d.get(field),
                     "entered_on": ist(d.get("created_at")), "entered_by": people.get(d.get("created_by")) or "",
                     "amount": amount_of(module, d), "checked_status": status, "checked_by": people.get(d.get("checked_by") or d.get("flagged_by")) or "",
                     "checker_id": d.get("checked_by") or d.get("flagged_by"), "checked_on": ist(d.get("checked_at") or d.get("flagged_at")),
                     "reversal": reversal_of(module, d), "bill_type": d.get("bill_type") or d.get("document_type") or "",
                     "_gst": money((d.get("gst_amount") or 0) or (d.get("tax_amount") or 0)) if module in ("bills", "challans") else 0.0,
                     "_makers": (d.get("created_by"), d.get("updated_by")), "_first": d.get("flagged_by") if status == "flagged" else None})
    return rows


def new_type_reversal(kind, doc):
    """Same words as reversal_of, for the Step-4 types that have a cancel of their own (P2)."""
    if kind == "p2_receipts":
        return "reversal" if doc.get("reverses_receipt_id") else "cancelled" if doc.get("reversal_date") else None
    return "cancelled" if kind == "p2_deals" and doc.get("status") == "CANCELLED" else None


async def new_type_rows(user, start, end, site_ids):
    """Step-4 entry types (P2, loans, FD, BG, stock, wallet...), same population as the Checking screen."""
    import checking_types
    raw = requested_sites(site_ids)
    docs = await checking_types.control_docs(user, start, end, [x.strip() for x in raw.split(",") if x.strip()] if isinstance(raw, str) else raw)
    people = await names(user["company_id"], "users", [u for _, d in docs for u in (d.get("created_by"), d.get("checked_by"), d.get("flagged_by"))])
    return [{"module": kind, "kind": d["_label"], "source_type": checking_types.LINKS.get(kind), "source_id": d["id"], "entry_id": d["id"], "source_entry_id": None,
             "ref": d["_ref"], "company_challan_no": "", "party_id": d.get("party_id"), "party": d.get("party_name") or "", "party_type": d.get("party_type") or "",
             "site_id": d.get("_site_id"), "site": d.get("site_name") or "Company", "date": d.get("_date"), "entered_on": ist(d.get("created_at")),
             "entered_by": people.get(d.get("created_by")) or "", "amount": money(d["_amount"]), "checked_status": d.get("checked_status") or "unchecked",
             "checked_by": people.get(d.get("checked_by") or d.get("flagged_by")) or "", "checker_id": d.get("checked_by") or d.get("flagged_by"),
             "checked_on": ist(d.get("checked_at") or d.get("flagged_at")), "reversal": new_type_reversal(kind, d), "bill_type": "", "_gst": 0.0,
             "_makers": (d.get("created_by"), d.get("updated_by")), "_first": d.get("flagged_by") if d.get("checked_status") == "flagged" else None} for kind, d in docs]


def pending_at(row, cutoff):
    """Waiting for the checker on the cutoff day (entered by then, not yet passed / rejected by then)."""
    if row["entered_on"] and row["entered_on"] > cutoff:
        return False
    if row["checked_status"] in PENDING:
        return True
    return bool(row["checked_on"]) and row["checked_on"] > cutoff and row["checked_status"] in ("checked", "rejected")


def status_counts(rows):
    pick = lambda s: [r for r in rows if r["checked_status"] == s]  # noqa: E731
    checked, pending = pick("checked"), [r for r in rows if r["checked_status"] in PENDING]
    return {"count": len(rows), "checked": len(checked), "unchecked": len(pick("unchecked")), "flagged": len(pick("flagged")),
            "rejected": len(pick("rejected")), "checked_pct": round(len(checked) * 100 / len(rows), 2) if rows else None,
            "amount": money(sum(r["amount"] for r in rows)), "checked_amount": money(sum(r["amount"] for r in checked)),
            "pending_amount": money(sum(r["amount"] for r in pending))}


def by(rows, key, label_key=None, extra=None):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    out = [{key: k, **({label_key: g[0].get(label_key)} if label_key else {}), **status_counts(g), **(extra(g) if extra else {})} for k, g in groups.items()]
    return sorted(out, key=lambda r: (-r["count"], str(r.get(label_key) or r[key])))


def public(rows):
    return [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]
