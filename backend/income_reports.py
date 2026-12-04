"""D08 Other Income Register: one dated, site-scoped population of other-income entries (cash + bank parts kept separate)."""
from collections import defaultdict

from financial_report_common import complete, scoped, report
from register_reports import bank_label, grouped, ids, lookup, monthly, span, total
from supplier_settlement import money
from rejected_rule import counting

BASIS = ("Every approved other-income entry dated in the period for your sites; amount = cash part + bank part. "
         "Bank parts also appear in the bank book; FD-interest auto entries are listed and marked.")


async def other_income_rows(user, start=None, end=None, site_ids=None, *, sources=None, modes=None, keyword=None, minimum=None, maximum=None):
    end, dates = span(start, end)
    q = {**scoped(user, site_ids), "income_date": dates, "status": "approved"}
    if ids(sources):
        q["income_source"] = {"$in": ids(sources)}
    if ids(modes):
        q["payment_mode"] = {"$in": ids(modes)}
    docs = await complete("other_income", counting(q))
    sites = await lookup(user, "sites", [d.get("site_id") for d in docs])
    banks = await lookup(user, "bank_accounts", [d.get("bank_account_id") for d in docs])
    rows = []
    for d in sorted(docs, key=lambda d: (d.get("income_date") or "", d.get("created_at") or "", d["id"]), reverse=True):
        cash, bank = money(d.get("cash_amount")), money(d.get("bank_amount"))
        rows.append({"source_type": "other_income", "source_id": d["id"], "entry_no": d.get("entry_no") or "", "date": d.get("income_date"),
            "site_id": d.get("site_id"), "site": sites.get(d.get("site_id"), {}).get("name") or d.get("site_name") or "Unassigned",
            "income_source": d.get("income_source") or "Other", "received_from": d.get("received_from") or "", "payment_mode": d.get("payment_mode") or "",
            "bank_account_id": d.get("bank_account_id"), "bank_account": bank_label(banks.get(d.get("bank_account_id"))) if bank else "",
            "cash_amount": cash, "bank_amount": bank, "amount": money(cash + bank), "reference_no": d.get("reference_no") or "",
            "remarks": d.get("remarks") or "", "entry_kind": "fd_interest_auto" if d.get("auto_source") == "fd_interest" else "manual"})
    term = (keyword or "").casefold()
    keep = lambda r: ((minimum is None or r["amount"] >= minimum) and (maximum is None or r["amount"] <= maximum)  # noqa: E731
                      and (not term or term in " ".join(str(r[k]) for k in ("entry_no", "income_source", "received_from", "reference_no", "remarks")).casefold()))
    return end, [r for r in rows if keep(r)]


def income_split(group):
    return {"cash_amount": total(group, "cash_amount"), "bank_amount": total(group, "bank_amount")}


async def other_income_report(user, start=None, end=None, site_ids=None, **filters):
    end, rows = await other_income_rows(user, start, end, site_ids, **filters)
    by_source = grouped(rows, "income_source", extra=income_split)
    summary = {"total_amount": total(rows), "cash_amount": total(rows, "cash_amount"), "bank_amount": total(rows, "bank_amount"),
               "entry_count": len(rows), "source_count": len(by_source), "site_count": len({r["site_id"] for r in rows}),
               "fd_interest_auto_amount": total([r for r in rows if r["entry_kind"] == "fd_interest_auto"]),
               "top_source": by_source[0]["income_source"] if by_source else "", "largest_entry_amount": max((r["amount"] for r in rows), default=0.0)}
    by_mode = defaultdict(list)
    for r in rows:
        if r["cash_amount"]:
            by_mode["Cash"].append({"amount": r["cash_amount"]})
        if r["bank_amount"]:
            by_mode[r["bank_account"] or "Bank"].append({"amount": r["bank_amount"]})
    return report("Other Income Register", start, end, summary, basis=BASIS, entries=rows, by_source=by_source,
                  by_site=grouped(rows, "site_id", "site", extra=income_split),
                  by_mode=sorted([{"mode": k, "count": len(v), "amount": total(v)} for k, v in by_mode.items()], key=lambda r: -r["amount"]),
                  monthly_trend=monthly(rows))
