"""A website report answer drawn the way the website's own screen draws it, for the phone:
1. a config view (SectionReportView): the website's own config, run from website_views.js (made from the website code), tiles + tables + footers;
2. a source-position report (report_contract 'source-positions-v165'): every section as a table, the website's column and value rules;
3. anything else (Full Reports' general screen, Supplier settlement): dicts as tiles, lists as tables, the website's money / count words."""
import json
import re
from pathlib import Path

import quickjs

from . import kit
from .kit import b

M = "money2"
CODE = Path(__file__).with_name("website_views.js").read_text()
_VIEW = quickjs.Function("sitepeView", CODE)   # thread-safe: QuickJS on its own thread
_SALARY = quickjs.Function("sitepeSalaryView", CODE)

BRIDGE = [("total_earnings", "Earnings (= gross)"), ("employee_deductions", "− Employee deductions"), ("entitlement_before_recovery", "= Entitlement"),
          ("advance_recovered", "− Advance recovered"), ("net_payable", "= Net payable to staff"), ("gross", "Gross"), ("employer_pf", "+ Employer PF"),
          ("employer_esi", "+ Employer ESI"), ("ctc", "= Cost to company")]
SHOWN = {"flagged": "2nd opinion", "senior review": "2nd opinion"}
RAW_ID = re.compile(r"^(id|.+_id)$")
MONEYISH = re.compile(r"(^|_)(value|amount|cost|rate|price|balance|spread|total)$|position$")
COUNTISH = re.compile(r"count|days|index|periods|order|transfers$|positions|items|transactions|txns|lines$|suppliers|pairs|^rank$|^(low|zero|negative)_stock$"
                      r"|^normal$|needs_reorder|below_minimum|expir|^inbound$|^outbound$")
QTY_BRIDGE = {"opening", "opening_introduced", "increases", "decreases", "closing", "calculated_closing", "difference"}
HIDDEN = {"source_created_at", "line_index", "wp_stage_id", "use_stage_id", "equation", "source_ids", "missing_history", "sources", "original_source_type"}
LEAD = ["item", "label", "site", "party", "supplier", "txn_no", "date", "type", "txn_type"]
COUNT_KEY = re.compile(r"(count|_sites$|_projects$|_parties$|_suppliers$|_items$|_staff$|_loans$|_entries$|_transactions$|_days$|_months$|pct|percent|margin)")
MONEY_KEY = re.compile(r"(amount|value|cost|paid|billed|outstanding|income|expense|profit|balance|flow|debit|credit|tax|retention|budget|actual|variance|revenue"
                       r"|receipt|total_|gross|salary|interest|spent|received|bills|work_order)")
TABLE_COUNT = re.compile(r"(count|qty|quantity|_no$|number|days|months|pct|percent|margin|gst_rate|tax_rate|sites$|projects$|items$|entries$|rank|year)")
TABLE_MONEY = re.compile(r"(amount|value|cost|paid|billed|outstanding|income|expense|profit|balance|debit|credit|rate|budget|actual|revenue|receipt|bills|payments"
                         r"|kharch|roznamcha|commission|charges|loss|salary|interest|material|labour|subcontract|other|total|spent|received|due|advance|work_order"
                         r"|retention|tax|gross|net)")


def label(key):
    return SHOWN.get(str(key).lower()) or str(key).replace("_", " ")


def words(key):
    """The website's `capitalize` heading / chip: every word with a capital first letter."""
    return " ".join(w[:1].upper() + w[1:] for w in label(key).split(" "))


def num(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def grouped(value, most=3):
    """Number.toLocaleString('en-IN', {maximumFractionDigits}) of the website."""
    text = f"{abs(value):.{most}f}".rstrip("0").rstrip(".") if most else str(round(abs(value)))
    whole, _, part = text.partition(".")
    head, tail = whole[:-3], whole[-3:]
    head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
    return ("-" if value < 0 and float(text or 0) else "") + (f"{head},{tail}" if head else tail) + (f".{part}" if part else "")


def period_of(ask, data):
    period = data.get("period") or {}
    if period.get("from") or period.get("to"):
        ask.period = {"kind": "range", "from": period.get("from"), "to": period.get("to"), "text": f"{period.get('from') or '—'} → {period.get('to') or '—'}"}
    return [b.note(f"{period.get('from') or '—'} → {period.get('to') or '—'}") if period else None, b.note(data["basis"]) if isinstance(data.get("basis"), str) else None]


# ── 1. config view ──

def view_of(data, salary_code=None):
    text = json.dumps(data, default=str)
    return json.loads(_SALARY(salary_code, text) if salary_code else _VIEW(text))


def cell(col, value):
    if col["money"]:
        return M, (value if num(value) else None)
    if col["count"]:
        return "count", (value if num(value) else None)
    if col["pct"]:
        return "text", "—" if value is None else f"{float(value):.2f}%"
    if col["qty"]:
        return "text", "—" if value is None else grouped(float(value))
    if col["components"]:
        return "text", " · ".join(f"{k} {kit.rupees(v)[1:]}" for k, v in value.items()) if isinstance(value, dict) and value else "—"
    if col["status"]:
        return "text", words(value) if value else "—"
    return "text", "—" if value in (None, "") else str(value)


def footer(col, rows, summary):
    if col["total"] is None or (col["qty"] and len({r.get("unit") for r in rows if r.get("unit")}) > 1):
        return None, False
    if col["total"] == "sum":
        if any(r.get(col["key"]) is None for r in rows):
            return None, True
        if col["qty"]:
            return grouped(sum(kit.js_round(float(r[col["key"]]) * 1000) for r in rows) / 1000), True
        total = kit.paise_sum(rows, col["key"])
        return (int(total) if col["count"] and total is not None and float(total).is_integer() else total), True
    return (summary or {}).get(col["total"]), summary is not None


def config_table(ask, name, view, rows, summary):
    cols, made = view["columns"][name], view["cells"].get(name) or []
    kinds = {}
    lines = []
    for i, row in enumerate(rows):
        line = {}
        for col in cols:
            kind, value = cell(col, made[i].get(col["key"]) if col["made"] and i < len(made) else row.get(col["key"]))
            kinds.setdefault(col["key"], kind)
            line[col["key"]] = value
        lines.append(line)
    total = {}
    for col in cols:
        value, shown = footer(col, rows, summary)
        if shown and (col["money"] or col["count"] or col["pct"] or col["qty"]):
            total[col["key"]] = value
    if total:
        total[cols[0]["key"]] = "Total"
    shown_rows, page = ask.table_page(name, lines)
    title = f"{view['titles'].get(name) or words(name)} ({len(rows)})"
    block = b.table(title, [b.col(c["key"], c["label"], kinds.get(c["key"]) or cell(c, None)[0]) for c in cols], shown_rows, total or None,
                    "" if rows else "No entries in this scope.")
    block["name"], block["page"] = name, page
    return block


def config_blocks(ask, data, view):
    sections = data.get("sections") or {}
    summary = sections.get("summary") or {}
    out = period_of(ask, data)
    if view.get("bridge") and not ask.chosen.get("table"):   # Salary: the website's earnings -> net payable and gross -> CTC bridge
        out.append(b.tiles([b.tile(n, summary.get(k), M) for k, n in BRIDGE if k in summary], "Bridge"))
    if not ask.chosen.get("table"):
        items = []
        for i, (key, name, *rest) in enumerate(view["tiles"]):
            if key not in summary:
                continue
            kind, alert, value = (rest + [None, None])[0], (rest + [None, None])[1], summary[key]
            hot = {"bad": "rose", "warn": "gold"}.get(alert) if not (view["hero"] and i == 0) and num(value) and value > 0 else None   # the website's red / amber alert tile
            if kind == "count":
                items.append(b.tile(name, value if num(value) else 0, "count", hot))
            elif kind == "pct":
                items.append(b.tile(name, "—" if value is None else f"{float(value):.2f}%", "text", hot))
            elif kind == "text":
                items.append(b.tile(name, value if value or value == 0 else "—", "text", hot))
            else:
                items.append(b.tile(name, value if num(value) else None, M, hot))
        if items:
            out.append(b.tiles(items))
    for index, name in enumerate(view["tables"]):
        if ask.wants(name):
            out.append(config_table(ask, name, view, sections.get(name) or [], summary if index == 0 else None))
    for name in view["sources"]:
        if (sections.get(name) or []) and ask.wants(name):
            out.append(source_table(ask, name, sections[name], "Source entries behind these figures · "))
    return out


# ── 2. source-position report ──

def shown(key, value, unit=None):
    """reportFormat.display of the website: (kind, value) for the phone."""
    if value is None:
        return "text", "Not available"
    if isinstance(value, bool):
        return "text", "Yes" if value else "No"
    if isinstance(value, list) and all(v is None or not isinstance(v, (dict, list)) for v in value):
        return "text", ", ".join("" if v is None else str(v) for v in value) or "—"
    if not num(value):
        if isinstance(value, (dict, list)):
            return "text", json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        text = str(value)
        return "text", (text.replace("_", " ")[:1].upper() + text.replace("_", " ")[1:]) if re.search(r"(^|_)(status|kind|family|type|group)$", key) else text
    if re.search(r"quantity|qty|^reorder_level$|^min_stock$|^deficit$", key) or (unit and unit != "INR" and key in QTY_BRIDGE):
        return "text", grouped(value, 6) + (f" {unit}" if unit and unit != "INR" else "")
    if (COUNTISH.search(key) and not MONEYISH.search(key)) or key in ("total_staff", "total_slips", "total_wallets", "months", "limit"):
        return "count", value
    if re.search(r"pct|percent|interest_rate", key):
        return "text", f"{grouped(value)}%"
    if re.search(r"(^|_)(rate|price)$", key):
        return "text", "₹" + grouped(value, 6) if value >= 0 else "-₹" + grouped(-value, 6)
    return M, value


def flat(value):
    return value is None or not isinstance(value, (dict, list)) or (isinstance(value, list) and all(v is None or not isinstance(v, (dict, list)) for v in value))


def auto_columns(rows):
    keys = list(dict.fromkeys(k for r in rows[:200] for k in (r or {})))
    rank = lambda k: LEAD.index(k) if k in LEAD else len(LEAD)
    return sorted([k for k in keys if not k.startswith("_") and not RAW_ID.match(k) and k not in HIDDEN and all(flat((r or {}).get(k)) for r in rows)], key=rank)


def source_total(key, rows, kind):
    values = [r.get(key) for r in rows]
    if not rows or not all(num(v) for v in values) or re.search(r"rate|price|pct|percent", key) or any(num(r.get("direction")) for r in rows):
        return None
    if kind == M:
        return round(sum(values) * 100) / 100
    units = {r.get("unit") for r in rows}
    if kind == "text" and len(units) == 1 and next(iter(units)) not in (None, "", "INR") and re.search(r"quantity|qty|^reorder_level$|^min_stock$|^deficit$", key):
        return grouped(round(sum(values) * 10000) / 10000, 6) + f" {next(iter(units))}"
    return None


def source_table(ask, name, rows, prefix=""):
    objects = [r for r in rows if isinstance(r, dict)]
    keys = auto_columns(objects)
    kinds, lines = {}, []
    for row in objects:
        line = {}
        for key in keys:
            if row.get(key) is None:
                line[key] = None
                continue
            kind, value = shown(key, row[key], row.get("unit"))
            if kinds.setdefault(key, kind) != kind:
                kinds[key] = "text"
            line[key] = value
        lines.append(line)
    for key in keys:   # a column that is not all one kind is written as the website writes each cell
        if kinds.get(key) == "text":
            for line, row in zip(lines, objects):
                line[key] = shown(key, row.get(key), row.get("unit"))[1]
    total = {k: t for k in keys if (t := source_total(k, objects, kinds.get(k, "text"))) is not None}
    if total:
        total[keys[0]] = total.get(keys[0]) if keys[0] in total else "Total"
    shown_rows, page = ask.table_page(name, lines)
    block = b.table(f"{prefix}{words(name)} ({len(rows)})", [b.col(k, label(k), kinds.get(k, "text")) for k in keys], shown_rows, total or None,
                    "" if rows else "No sources in this scope.")
    block["name"], block["page"] = name, page
    return block


def fields(values, title=""):
    items = []
    for key, value in values.items():
        if key.startswith("_") or RAW_ID.match(key) or (key == "missing_history" and value == []):
            continue
        kind, shown_value = shown(key, value)
        items.append(b.tile(label(key), shown_value, kind))
    return b.tiles(items, title) if items else None


def source_blocks(ask, data):
    out = period_of(ask, data)
    for name, values in (data.get("sections") or {}).items():
        if name == "missing_history" and not values:
            continue
        if isinstance(values, list):
            if ask.wants(name):
                out.append(source_table(ask, name, values))
        elif not ask.chosen.get("table"):
            out.append(fields(values if isinstance(values, dict) else {"value": values}, words(name)))
    return out


# ── 3. general screen (Full Reports) and Supplier settlement ──

def general_cell(key, value, table=True):
    if not num(value):
        return "text", "" if value is None else str(value)
    money = (not TABLE_COUNT.search(key) and TABLE_MONEY.search(key)) if table else (not COUNT_KEY.search(key) and MONEY_KEY.search(key))
    if money:
        return M, value
    if table and re.search(r"pct|percent|margin", key):
        return "text", f"{grouped(value)}%"
    return "count", value


def general_table(ask, name, rows, money_all=False):
    keys = [k for k in (rows[0] if rows else {}) if not k.startswith("_") and k != "id" and not k.endswith("_id")]
    kinds, lines = {}, []
    for row in rows:
        line = {}
        for key in keys:
            kind, value = (M, row.get(key)) if money_all and num(row.get(key)) and not key.endswith("_count") else general_cell(key, row.get(key))
            if kinds.setdefault(key, kind) != kind and row.get(key) is not None:
                kinds[key] = "text"
            line[key] = value
        lines.append(line)
    shown_rows, page = ask.table_page(name, lines)
    block = b.table(f"{label(name).upper()} ({len(rows)})", [b.col(k, label(k), kinds.get(k, "text")) for k in keys], shown_rows)
    block["name"], block["page"] = name, page
    return block


def general_blocks(ask, data, money_all=False):
    out = period_of(ask, data) if data.get("period") else [b.note(data["basis"]) if isinstance(data.get("basis"), str) else None]
    for name, value in (data.get("sections") or {k: v for k, v in data.items() if k not in ("report_name", "period", "basis")}).items():
        if value in (None, [], {}, ""):
            continue
        if isinstance(value, list):
            if value and isinstance(value[0], str):
                out.append(b.bullets([str(v) for v in value]) if not ask.chosen.get("table") else None)
            elif ask.wants(name):
                out.append(general_table(ask, name, [v for v in value if isinstance(v, dict)], money_all))
        elif isinstance(value, dict) and not ask.chosen.get("table"):
            if all(isinstance(v, dict) for v in value.values()):
                out.append(general_table(ask, name, [{"type": k.replace("_", " "), **v} for k, v in value.items()], money_all))
            else:
                items = [b.tile(label(k), *reversed((M, v) if money_all and num(v) and not k.endswith("_count") else general_cell(k, v, table=False))) for k, v in value.items()]   # P-23: a count stays a count
                out.append(b.tiles(items, label(name).upper()))
        elif not ask.chosen.get("table"):
            out.append(b.note(f"{label(name)}: {value}"))
    return sorted(out, key=lambda x: {"note": 0, "tiles": 1}.get((x or {}).get("type"), 2))   # P-57: notes, then tiles, then tables


def blocks(ask, data, salary_code=None):
    """The three website screens, chosen the way the website chooses them (Salary Reports: by the report's code)."""
    if isinstance(data, dict) and data.get("sections") and (view := view_of(data, salary_code)):
        return config_blocks(ask, data, view)
    if isinstance(data, dict) and data.get("report_contract") == "source-positions-v165":
        return source_blocks(ask, data)
    return general_blocks(ask, data, money_all=data.get("basis") == "supplier-settlement-v164")
