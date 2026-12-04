from fastapi import HTTPException
from pydantic import BaseModel, Field

from deps import db, create_audit_log
from material_movements import valid_site, carrying_lines, move_lines, record_movement, validate_stages
from supplier_settlement import money
from ledger_periods import validate_period
from material_usage import post_material_use
from rejected_rule import counting


class ReturnLine(BaseModel):
    line_index: int = Field(ge=0)
    quantity: float = Field(gt=0, allow_inf_nan=False)


class ConsumptionReturnRequest(BaseModel):
    return_date: str
    items: list[ReturnLine] = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=3, max_length=500)


async def consume(request, user):
    site = await valid_site(user, request.site_id)
    validate_period(None, request.consumption_date)
    await validate_stages(user, request.site_id, request.items)
    from vehicle_fuel import fuel_links
    links = await fuel_links(request, user) if getattr(request, "usage_type", "material") == "vehicle_fuel" or getattr(request, "vehicle_id", None) or getattr(request, "meter_reading", None) is not None else {}
    source_items = [{**item, "source_wp_stage_id": item.get("source_wp_stage_id", item.get("wp_stage_id"))} for item in request.items]
    costed = await carrying_lines(user, request.site_id, source_items, "source_wp_stage_id")
    await move_lines(user, request.site_id, costed, -1)
    lines = [{**line, "stock_wp_stage_id": line.get("wp_stage_id"), "wp_stage_id": request.items[i].get("wp_stage_id") or line.get("wp_stage_id")} for i, line in enumerate(costed)]
    movement = await record_movement(user, request.site_id, "consumption", request.consumption_date,
        lines, project_id=site.get("project_id"), issued_to=request.issued_to,
        work_description=request.work_description, remarks=request.remarks, **links)
    await create_audit_log(user["company_id"], "consumption", movement["id"], "create",
                           user["id"], user["name"], after_data=movement)
    await post_material_use(user["company_id"], request.site_id, lines, 1)
    return {"message": "Consumption posted at actual issue cost", "consumption": movement}


async def return_consumption(consumption_id, request, user):
    source = await db.stock_transactions.find_one(counting({"id": consumption_id, "company_id": user["company_id"],
                                                  "txn_type": "consumption"}), {"_id": 0})
    if not source:
        raise HTTPException(404, "Consumption not found")
    await valid_site(user, source["site_id"])
    validate_period(None, request.return_date)
    if request.return_date < source["txn_date"]:
        raise HTTPException(400, "Return cannot precede its material issue")
    prior = await db.stock_transactions.aggregate([
        {"$match": counting({"company_id": user["company_id"], "source_consumption_id": consumption_id, "txn_type": "return_in"})},
        {"$unwind": "$items"}, {"$group": {"_id": "$items.source_line_index",
            "quantity": {"$sum": "$items.quantity"}, "value": {"$sum": "$items.amount"}}},
        {"$project": {"_id": 0, "index": "$_id", "quantity": 1, "value": 1}},
    ]).to_list(100)
    returned = {r["index"]: r for r in prior}
    if len({x.line_index for x in request.items}) != len(request.items):
        raise HTTPException(400, "Combine repeated return lines")
    lines = []
    for wanted in request.items:
        if wanted.line_index >= len(source["items"]):
            raise HTTPException(400, "Unknown issue line")
        original = source["items"][wanted.line_index]
        if source.get("usage_type") == "vehicle_fuel":
            if await db.stock_transactions.find_one(counting({"company_id": user["company_id"], "site_id": source["site_id"],
                "txn_date": {"$gt": request.return_date}, "items": {"$elemMatch": {"item_id": original["item_id"],
                "wp_stage_id": original.get("stock_wp_stage_id", original.get("wp_stage_id"))}}}), {"_id": 0, "id": 1}):
                raise HTTPException(409, "Fuel return precedes later stock movements; use a current dated return")
        old = returned.get(wanted.line_index, {"quantity": 0, "value": 0})
        remaining = round(original["quantity"] - old["quantity"], 4)
        if wanted.quantity > remaining or round(wanted.quantity, 4) != wanted.quantity:
            raise HTTPException(409, "Return exceeds the unreturned issue quantity")
        if "amount" not in original:
            raise HTTPException(409, "Legacy issue has no verified carrying value; operator valuation review required")
        value = money(original["amount"] - old["value"]) if wanted.quantity == remaining else money(original["amount"] * wanted.quantity / original["quantity"])
        lines.append({**original, "source_line_index": wanted.line_index, "quantity": wanted.quantity,
                      "rate": value / wanted.quantity, "amount": value})
    await move_lines(user, source["site_id"], [{**line, "wp_stage_id": line.get("stock_wp_stage_id", line.get("wp_stage_id"))} for line in lines], 1)
    movement = await record_movement(user, source["site_id"], "return_in", request.return_date, lines,
        source_consumption_id=consumption_id, project_id=source.get("project_id"), remarks=request.reason,
        **{key: source[key] for key in ("usage_type", "vehicle_id", "vehicle_no", "fuel_reference", "cost_basis") if key in source})
    await create_audit_log(user["company_id"], "consumption", consumption_id, "return",
                           user["id"], user["name"], after_data={"return_id": movement["id"], "reason": request.reason, "items": lines})
    await post_material_use(user["company_id"], source["site_id"], lines, -1)
    return {"message": "Unused material returned at original issue cost", "return": movement}