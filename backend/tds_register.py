"""TDS Register: one quarter (or the whole year), individual-wise.
Individual TDS = TDS we cut from a party: on a bill ("Individual TDS withheld") or on a payment (Payment + Individual TDS / Only Individual TDS).
Salary TDS = the "Salary TDS" line of a salary slip, cut on the last day of the salary month (salary_tds.py).
Govt TDS = TDS the Govt cut from our receipts. Same sources as CA Master Book "TDS with Govt" and Audit (CA); nothing is saved."""
import asyncio

from fastapi import HTTPException

import salary_tds
from audit_book import Book
from ca_book import tax
from deps import db
from party_control_reports import tax_ids
from payment_tds import KINDS, PAYMENT, kind_of, tds_of
from supplier_settlement import external_bill_query, money
from rejected_rule import counting

QUARTERS = {"Q1": ("04-01", "06-30", "Apr–Jun"), "Q2": ("07-01", "09-30", "Jul–Sep"), "Q3": ("10-01", "12-31", "Oct–Dec"),
            "Q4": ("01-01", "03-31", "Jan–Mar"), "FY": ("04-01", "03-31", "Whole year")}
BILL_FIELDS = {"_id": 0, "id": 1, "bill_no": 1, "supplier_invoice_no": 1, "party_id": 1, "site_id": 1, "bill_date": 1, "gst_amount": 1, "tax_amount": 1,
               "total_amount": 1, "grand_total": 1, "withholding_amount": 1, "is_audit": 1}
PAY_FIELDS = {"_id": 0, "id": 1, "payment_no": 1, "payment_date": 1, "party_id": 1, "site_id": 1, "amount": 1, "tds_amount": 1, "tds_challan_no": 1,
              "payment_kind": 1, "bank_account_id": 1, "status": 1, "source_module": 1}
WITH_KINDS = [k for k in KINDS if k != PAYMENT]


def period(fy, quarter):
    first = int(fy[:4]) if len(fy or "") == 7 and fy[:4].isdigit() and fy[4] == "-" else None
    if first is None or fy[5:] != str(first + 1)[2:]:
        raise HTTPException(400, "fy must look like 2026-27")
    if quarter not in QUARTERS:
        raise HTTPException(400, "quarter must be Q1, Q2, Q3, Q4 or FY")
    a, z, words = QUARTERS[quarter]
    start, end = f"{first + (quarter == 'Q4')}-{a}", f"{first + (quarter in ('Q4', 'FY'))}-{z}"
    return {"fy": fy, "quarter": quarter, "from": start, "to": end, "label": f"{'' if quarter == 'FY' else quarter + ' · '}{words} · FY {fy}"}


def bank_name(account):
    return " ".join(t for t in ((account or {}).get("bank_name"), ((account or {}).get("account_no") or "")[-4:]) if t)


async def names(collection, cid, ids, fields):
    ids = [i for i in set(ids) if i]
    rows = await db[collection].find({"company_id": cid, "id": {"$in": ids}}, {"_id": 0, "id": 1, **{f: 1 for f in fields}}).to_list(len(ids) + 1) if ids else []
    return {r["id"]: r for r in rows}


def status_of(tds, deposited):
    return "Deposited" if money(tds - deposited) == 0 else "Not deposited" if deposited == 0 else "Part deposited"


async def register(user, fy, quarter, site_ids=None):
    when = period(fy, quarter)
    start, end = when["from"], when["to"]
    book = Book(user, start, end, site_ids)
    cid, scope = book.cid, book.scope
    bills, pays, govt, (slips, slip_deposits) = await asyncio.gather(
        db.bills.find({"company_id": cid, "is_deleted": {"$ne": True}, "withholding_amount": {"$gt": 0}, "bill_date": {"$lte": end},
                       **scope, **external_bill_query()}, BILL_FIELDS).to_list(20000),
        db.payments.find(counting({"company_id": cid, "is_deleted": {"$ne": True}, "payment_kind": {"$in": WITH_KINDS}, "payment_date": {"$gte": start, "$lte": end},
                          **scope}), PAY_FIELDS).sort([("payment_date", 1), ("payment_no", 1)]).to_list(20000),
        book.govt(), salary_tds.positions(user, end, site_ids))
    by_bill = {b["id"]: b for b in bills}
    remits = await db.bill_withholding_remittances.find(
        counting({"company_id": cid, "is_deleted": {"$ne": True}, "remittance_date": {"$lte": end}, "bill_id": {"$in": list(by_bill)}}),
        {"_id": 0, "id": 1, "bill_id": 1, "remittance_date": 1, "reference": 1, "amount": 1, "bank_account_id": 1}).sort("remittance_date", 1).to_list(20000) if bills else []
    parties, sites, banks = await asyncio.gather(
        names("parties", cid, [b["party_id"] for b in bills] + [p["party_id"] for p in pays] + [s["party_id"] for s in slips], ("name", "pan", "gstin", "party_type")),
        names("sites", cid, [b.get("site_id") for b in bills] + [p.get("site_id") for p in pays] + [g.get("site_id") for g in govt] + [s["site_id"] for s in slips],
              ("name",)),
        names("bank_accounts", cid, [r.get("bank_account_id") for r in remits] + [p.get("bank_account_id") for p in pays] + [g.get("bank_id") for g in govt]
              + [d.get("bank_account_id") for d in slip_deposits], ("bank_name", "account_no")))
    for s in slips:  # a staff member is shown by the Individual's name; an old staff record without one keeps the slip's name
        parties.setdefault(s["party_id"], {"name": s["staff_name"], "party_type": "staff"})

    def who(pid):
        p = parties.get(pid) or {}
        ids = tax_ids(p) if p else {"pan": "", "pan_status": "missing"}
        return {"party_id": pid, "party": p.get("name") or "", "party_type": p.get("party_type") or "", "pan": ids["pan"], "pan_status": ids["pan_status"]}

    site = lambda sid: (sites.get(sid) or {}).get("name") or ""  # noqa: E731
    paid_by_bill = {}
    for r in remits:
        paid_by_bill.setdefault(r["bill_id"], []).append(r)

    from_bills, deposits, people = [], [], {}

    def person(pid):
        return people.setdefault(pid, {**who(pid), "opening": 0.0, "entries": 0, "credited": 0.0, "bill_tds": 0.0, "payment_tds": 0.0, "salary_tds": 0.0,
                                         "deposited": 0.0})

    for b in sorted(bills, key=lambda x: (x["bill_date"], x.get("bill_no") or "")):
        tds, total = money(b["withholding_amount"]), tax.totals(b)[0]
        done = paid_by_bill.get(b["id"], [])
        g = person(b["party_id"])
        if b["bill_date"] < start:
            g["opening"] += tds - sum(r["amount"] for r in done if r["remittance_date"] < start)
            continue
        paid = money(sum(r["amount"] for r in done))
        g["entries"], g["credited"], g["bill_tds"] = g["entries"] + 1, g["credited"] + total, g["bill_tds"] + tds
        from_bills.append({"id": b["id"], "bill_no": b.get("bill_no") or "", "supplier_invoice_no": b.get("supplier_invoice_no") or "", "date": b["bill_date"],
                           **who(b["party_id"]), "site": site(b.get("site_id")), "bill_amount": total, "tds": tds, "deposited": paid, "due": money(tds - paid),
                           "status": status_of(tds, paid), "in_audit": tax.totals(b)[1] > 0 or b.get("is_audit") is True,
                           "challans": [{"date": r["remittance_date"], "ref": r.get("reference") or "", "amount": money(r["amount"])} for r in done],
                           "link": f"/bills/{b['id']}"})
    for r in remits:
        if r["remittance_date"] < start:
            continue
        b = by_bill[r["bill_id"]]
        person(b["party_id"])["deposited"] += r["amount"]
        deposits.append({"id": r["id"], "date": r["remittance_date"], "ref": r.get("reference") or "", "bill_no": b.get("bill_no") or "", **who(b["party_id"]),
                         "amount": money(r["amount"]), "bank": bank_name(banks.get(r.get("bank_account_id"))), "earlier_bill": b["bill_date"] < start,
                         "link": f"/bills/{b['id']}"})

    from_payments = []
    for p in pays:
        tds, amount = tds_of(p), money(p.get("amount") or 0)
        g = person(p["party_id"])
        g["entries"], g["credited"], g["payment_tds"], g["deposited"] = g["entries"] + 1, g["credited"] + amount, g["payment_tds"] + tds, g["deposited"] + tds
        from_payments.append({"id": p["id"], "payment_no": p.get("payment_no") or "", "date": p["payment_date"], **who(p["party_id"]), "site": site(p.get("site_id")),
                              "kind": KINDS[kind_of(p)], "salary": p.get("source_module") == "salary", "party_part": money(amount - tds), "tds": tds, "total": amount,
                              "challan": p.get("tds_challan_no") or "", "bank": bank_name(banks.get(p.get("bank_account_id"))),
                              "cancel": "Cancel entry" if amount < 0 else "Cancelled" if p.get("status") == "reversed" else "", "link": f"/payments/{p['id']}"})

    from_salary, salary_deposits = [], []
    for s in slips:
        g = person(s["party_id"])
        g["deposited"] += sum(e["amount"] for e in s["events"] if e["date"] >= start)
        if s["date"] < start:  # cut before this period: only what was still to deposit comes forward
            g["opening"] += s["tds"] - sum(e["amount"] for e in s["events"] if e["date"] < start)
            continue
        g["entries"], g["credited"], g["salary_tds"] = g["entries"] + 1, g["credited"] + s["gross"], g["salary_tds"] + s["tds"]
        live = [e for e in s["events"] if not e["cancel"] and not e["undone"]]
        from_salary.append({"id": s["id"], "month": s["month"], "month_label": salary_tds.month_label(s["month"]), "date": s["date"], **who(s["party_id"]),
                            "designation": s["designation"], "site": site(s["site_id"]), "base": s["base"], "gross": s["gross"], "tds": s["tds"],
                            "deposited": s["deposited"], "due": s["due"], "status": salary_tds.status_of(s["tds"], s["deposited"]), "checking": s["checking"],
                            "challans": [{"date": e["date"], "ref": e["ref"], "amount": e["amount"], "no": e["deposit_no"]} for e in live],
                            "deposit_date": live[-1]["date"] if live else "", "link": f"/salary/slips?month={s['month']}"})
    for d in slip_deposits:
        if d["deposit_date"] >= start and d["lines"]:
            salary_deposits.append({"id": d["id"], "date": d["deposit_date"], "deposit_no": d.get("deposit_no") or "", "ref": d.get("reference") or "",
                                    "bank": bank_name(banks.get(d.get("bank_account_id"))), "bank_account_id": d.get("bank_account_id"), "staff_count": len(d["lines"]),
                                    "staff": ", ".join(f"{x.get('staff_name') or ''} ({salary_tds.month_label(x['month'])})" for x in d["lines"]),
                                    "amount": d["amount"], "kind": "Cancel" if d["cancel"] else "Deposit", "cancelled": d["undone"],
                                    "checking": d.get("checked_status") or "unchecked", "remarks": d.get("reason") or d.get("remarks") or ""})

    individuals = []
    for g in people.values():
        cut = money(g["bill_tds"] + g["payment_tds"] + g["salary_tds"])
        row = {**g, **{k: money(g[k]) for k in ("opening", "credited", "bill_tds", "payment_tds", "salary_tds", "deposited")}, "tds": cut}
        row["to_deposit"] = money(row["opening"] + cut - row["deposited"])
        if row["entries"] or row["opening"] or row["deposited"]:
            individuals.append(row)
    individuals.sort(key=lambda r: (-r["tds"], -r["to_deposit"], r["party"].lower()))
    govt_rows = [{"id": g["id"], "date": g["date"], "ref": g["ref"], "ra_bill": g.get("ra_bill") or "", "kind": g["kind"], "site": site(g.get("site_id")),
                  "gross": g["gross"], "tds": g["tds"], "net": g["amount"], "bank": bank_name(banks.get(g.get("bank_id"))), "link": g["link"]}
                 for g in sorted(govt, key=lambda x: (x["date"], x["ref"])) if g["tds"]]
    total = lambda rows, key: money(sum(r[key] for r in rows))  # noqa: E731
    out = [r for r in from_bills if not r["in_audit"]]
    return {
        "period": when,
        "tiles": {"tds": total(individuals, "tds"), "bill_tds": total(individuals, "bill_tds"), "payment_tds": total(individuals, "payment_tds"),
                  "salary_tds": total(individuals, "salary_tds"), "salary_slips": len(from_salary), "salary_deposited": total(salary_deposits, "amount"),
                  "salary_to_deposit": money(sum(s["due"] for s in slips)),
                  "deposited": total(individuals, "deposited"), "opening": total(individuals, "opening"), "to_deposit": total(individuals, "to_deposit"),
                  "individuals": sum(1 for r in individuals if r["tds"]), "pan_missing": sum(1 for r in individuals if r["tds"] and r["pan_status"] not in ("valid", "not needed")),
                  "govt_tds": total(govt_rows, "tds"), "govt_gross": total(govt_rows, "gross"), "govt_receipts": len(govt_rows),
                  "not_in_audit_bills": len(out), "not_in_audit_tds": total(out, "tds")},
        "individuals": individuals, "from_bills": from_bills, "deposits": deposits, "from_payments": from_payments, "from_salary": from_salary,
        "salary_deposits": salary_deposits, "govt": govt_rows,
        "basis": ["Individual TDS: TDS we cut from a party, on a bill or on a payment. Govt TDS: TDS the Govt cut from our receipts, to match with our own 26AS.",
                  "A bill counts in the quarter of its bill date; its deposits count up to the end of the period. A payment's Individual TDS is cut and "
                  "deposited the same day, so it never stays to deposit.",
                  "Salary TDS counts in the quarter of the last day of its salary month, whether or not the staff member is paid yet. It is deposited "
                  "from 'Deposit Salary TDS', from a bank account.",
                  "To deposit = before this period + cut in it - deposited in it. A cancel shows as its own minus line."],
    }
