"""Stock is kept in a unit family's base unit (kg for kg/quintal/tonne); a unit without a base keeps its own stock line."""
from deps import db
from feature_flags import flag_enabled

FLAG = "FF_STOCK_UNIT_FAMILY_V1"


async def unit_table(company_id):
    """{unit symbol or name, lower-case: (stock unit symbol, factor)} for one company; empty when the flag is off."""
    if not flag_enabled(FLAG):
        return {}
    units = await db.units.find({"company_id": company_id}, {"_id": 0, "id": 1, "symbol": 1, "name": 1,
        "base_unit_id": 1, "conversion_factor": 1, "status": 1}).to_list(2000)
    by_id = {u["id"]: u for u in units}
    table = {}
    for unit in sorted(units, key=lambda u: u.get("status") != "active"):  # an active unit wins a label clash
        base = by_id.get(unit.get("base_unit_id"))
        factor = float(unit.get("conversion_factor") or 1) if base else 1.0
        target = (base["symbol"], factor) if base and factor > 0 else (unit["symbol"], 1.0)
        for label in (unit.get("symbol"), unit.get("name")):
            if label:
                table.setdefault(label.strip().lower(), target)
    return table


def stock_unit(table, unit):
    """(stock unit, factor) for an entered unit; an unknown unit is its own stock unit."""
    return table.get((unit or "").strip().lower(), (unit, 1.0))


def stock_line(table, line):
    """A document line expressed in its stock unit. The value is unchanged; entered figures are kept alongside."""
    symbol, factor = stock_unit(table, line.get("unit"))
    if factor == 1.0:
        return line if symbol == line.get("unit") else {**line, "unit": symbol}
    quantity, rate = float(line.get("quantity", 0)), float(line.get("rate", 0) or 0)
    return {**line, "unit": symbol, "quantity": round(quantity * factor, 4), "rate": round(rate / factor, 8),
            "entered_unit": line.get("unit"), "entered_quantity": quantity, "entered_rate": rate}
