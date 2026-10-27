"""Dated deposit asset/cash bridge used only by the existing FD ledger."""
from fastapi import HTTPException
from deps import db
from ledger_periods import validate_period
from transaction_queries import site_scope
from supplier_settlement import money


async def deposit_ledger(user, site_ids=None, start=None, end=None):
    validate_period(start, end)
    query = {"company_id": user["company_id"], **site_scope(user, site_ids)}
    if end:
        query["start_date"] = {"$lte": end}
    deposits = await db.fd_master.find(query, {"_id": 0}).limit(1001).to_list(1001)
    if len(deposits) > 1000:
        raise HTTPException(409, "Narrow the deposit ledger scope; no partial balances returned")
    funded = {r["id"]: r for r in deposits if r.get("funding_basis") != "record_only"}
    events = [{"id": r["id"], "date": r["start_date"], "site": r.get("site_name", ""), "bank": r.get("bank_name", ""),
               "fd_no": r["fd_number"], "out_create": r["principal_amount"], "in_close": 0, "principal_released": 0,
               "interest": 0, "principal_loss": 0, "funding_basis": r.get("funding_basis", "legacy_funded_assumption")}
              for r in funded.values() if r.get("funding_basis") != "opening_balance"]
    for fd in funded.values():
        for event in fd.get("opening_events", []) if fd.get("funding_basis") == "opening_balance" else []:
            events.append({"id": event["source_id"], "date": event["effective_date"], "site": fd.get("site_name", ""),
                "bank": fd.get("bank_name", ""), "fd_no": fd["fd_number"], "out_create": 0,
                "opening_introduced": event["amount"], "in_close": 0, "principal_released": 0,
                "interest": 0, "principal_loss": 0, "funding_basis": "opening_balance"})
    movements = await db.fd_cash_movements.find({"company_id": user["company_id"], "fd_id": {"$in": list(funded)}}, {"_id": 0}).limit(5001).to_list(5001)
    if len(movements) > 5000:
        raise HTTPException(409, "Narrow the deposit movement scope; no partial balances returned")
    for row in movements:
        fd = funded[row["fd_id"]]
        events.append({"id": row["id"], "date": row["movement_date"], "site": fd.get("site_name", ""),
            "bank": fd.get("bank_name", ""), "fd_no": fd["fd_number"], "out_create": 0, "in_close": row["amount"],
            "principal_released": row["principal_returned"], "interest": row.get("interest_received", 0),
            "principal_loss": row.get("principal_loss", 0), "reverses_movement_id": row.get("reverses_movement_id")})
    opening = money(sum(r["out_create"] + r.get("opening_introduced", 0) - r["principal_released"] for r in events if start and r["date"] < start))
    period = sorted([r for r in events if (not start or r["date"] >= start) and (not end or r["date"] <= end)], key=lambda r: (r["date"], r["id"]))
    totals = {k: money(sum(r[k] for r in period)) for k in ("out_create", "in_close", "principal_released", "interest", "principal_loss")}
    return {"report_name": "FD Ledger (dated cash / principal)", "tiles": {"created_amount": totals["out_create"],
        "closed_amount": totals["in_close"], "opening_principal": opening,
        "opening_introduced": money(sum(r.get("opening_introduced", 0) for r in period)),
        "net_blocked": money(opening + totals["out_create"] + sum(r.get("opening_introduced", 0) for r in period) - totals["principal_released"]),
        "principal_released": totals["principal_released"], "interest_received": totals["interest"], "principal_loss": totals["principal_loss"]},
        "data": period, "record_only_count": len(deposits) - len(funded),
        "basis": "Opening principal + funded deposits - principal released = closing asset. Cash receipts separately include actual interest and subtract explicit loss. Record-only excluded."}