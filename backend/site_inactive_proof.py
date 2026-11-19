"""Before = After proof for a site status change.

The owner's own reports are read through the app itself just before and just after the change,
and every entry of the site is fingerprinted. If one number differs, the caller puts the site back.
"""
import asyncio
import secrets

import httpx

from business_commands.context import inner_reads, request_context
from site_inactive_facts import site_ledger

# (name on the proof card, route, params) — the money screens an owner trusts.
REPORTS = [
    ("Current Status", "/api/dashboard/company-report/current_status_v1", {}),
    ("Company Insights", "/api/dashboard/company-insights/insights_v1", {}),
    ("Home KPIs", "/api/kpi/pack", {}),
    ("Dashboard", "/api/dashboard/stats", {}),
    ("Money Summary", "/api/simple-reports/company/money-summary", {}),
    ("Net Profit", "/api/simple-reports/company/net-profit", {}),
    ("Total Party Dues", "/api/simple-reports/company/total-party-dues", {}),
    ("Outstanding Payables", "/api/outstanding/payables", {}),
    ("Outstanding Receivables", "/api/outstanding/receivables", {}),
    ("Site Money Snapshot", "/api/simple-reports/sites/money-snapshot", {}),
    ("Site Profit", "/api/reports/site-profit", {}),
    ("Financial Summary", "/api/reports/financial/summary", {}),
    ("Bank Book", "/api/reports/bank-book", {}),
    ("Stock Valuation", "/api/inventory-reports/valuation", {}),
    ("Salary", "/api/salary-v2/reports/total-report", {}),
    ("Loans", "/api/loans-v2", {}),
]
# Timings and by-design labels: a site moving to the "Inactive sites" group changes these, never money.
SKIP_KEYS = {"computed_at", "generated_at", "time_ms", "perf", "elapsed_ms", "timestamp", "db_queries", "checked_at", "meta",
             "active_sites", "inactive_sites", "status_segments", "sl_no", "page", "limit"}
ID_KEYS = ("site_id", "id", "kpi_key", "party_id", "item_id", "bank_account_id", "loan_id", "staff_id", "key", "code", "name", "label")


def numbers(value, path="", out=None):
    """Every number in a report, pooled by where it sits. Rows are keyed by their id (or pooled when they have
    none), so a report that lists its rows in a different order is not seen as a change."""
    out = {} if out is None else out
    if isinstance(value, bool):
        return out
    if isinstance(value, (int, float)):
        out.setdefault(path, []).append(round(float(value), 2))
    elif isinstance(value, dict):
        for key in sorted(value):
            if key not in SKIP_KEYS:
                numbers(value[key], f"{path}.{key}", out)
    elif isinstance(value, list):
        for item in value:
            ident = next((str(item[k]) for k in ID_KEYS if item.get(k) not in (None, "")), "") if isinstance(item, dict) else ""
            if ident not in SKIP_KEYS:
                numbers(item, f"{path}[{ident}]", out)
    return out


def _moved(before, after):
    """None when both pools hold the same numbers; else what to show the owner."""
    b, a = sorted(before or []), sorted(after or [])
    if len(b) == len(a) and all(abs(x - y) < 0.005 for x, y in zip(b, a)):
        return None
    show = lambda pool: pool[0] if len(pool) == 1 else f"{len(pool)} numbers, total {round(sum(pool), 2)}"
    return show(b), show(a)


async def _read(client, gate, label, path, params):
    async with gate:
        try:
            for attempt in range(5):
                response = await client.get(path, params=params)
                if response.status_code != 423:
                    break
                await asyncio.sleep(0.4 * (attempt + 1))
            body = response.json() if response.status_code == 200 else None
            return label, {"status": response.status_code, "body": body}
        except Exception as error:
            return label, {"status": f"error: {type(error).__name__}", "body": None}


async def snapshot(app, auth, company_id, site_id):
    gate = asyncio.Semaphore(4)
    transport = httpx.ASGITransport(app=app)
    # The status change holds the company save lock; this token lets its own report reads through (and only those).
    token = secrets.token_urlsafe(24)
    inner_reads[token] = (request_context.get() or {}).get("command_id")
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://site-proof", timeout=180,
                                     headers={"Authorization": auth, "X-Inner-Read": token}) as client:
            # gather() runs each read as its own task, so the nested requests cannot disturb this request's context.
            reports, ledger = await asyncio.gather(
                asyncio.gather(*(_read(client, gate, *spec) for spec in REPORTS)),
                site_ledger(company_id, site_id, fingerprint=True))
    finally:
        inner_reads.pop(token, None)
    return {"reports": dict(reports), "ledger": ledger}


def unread(snap):
    """Reports that did not answer: a proof built on them would prove nothing."""
    return [label for label, row in snap["reports"].items() if row["status"] != 200]


def _headline(before, after, site_id):
    def current(snap):
        body = snap["reports"]["Current Status"]["body"] or {}
        return body.get("company_totals") or {}, next((r for r in body.get("site_table") or [] if r.get("site_id") == site_id), {})

    (company_b, site_b), (company_a, site_a) = current(before), current(after)
    rows = [(f"{who} · {what} (this financial year)", b.get(key), a.get(key))
            for who, b, a in (("Company", company_b, company_a), ("This site", site_b, site_a))
            for what, key in (("revenue recognised", "effective_revenue"), ("total expense", "total_expense"), ("current status", "status_value"))]
    rows.append(("This site · entries of every kind", sum(r["count"] for r in before["ledger"]), sum(r["count"] for r in after["ledger"])))
    return [{"label": label, "before": b, "after": a} for label, b, a in rows if b is not None or a is not None]


def build_proof(before, after, site_id):
    differences, reports, checked = [], [], 0
    for label, _, _ in REPORTS:
        b, a = before["reports"][label], after["reports"][label]
        row = {"label": label, "numbers": 0, "equal": True, "available": b["status"] == 200}
        if b["status"] != a["status"] or b["status"] != 200:
            row["equal"] = False
            differences.append({"where": label, "label": "report answered", "before": b["status"], "after": a["status"]})
        else:
            nb, na = numbers(b["body"]), numbers(a["body"])
            row["numbers"] = sum(len(pool) for pool in nb.values())
            for key in sorted(set(nb) | set(na)):
                moved = _moved(nb.get(key), na.get(key))
                if moved:
                    row["equal"] = False
                    differences.append({"where": label, "label": key.lstrip("."), "before": moved[0], "after": moved[1]})
        checked += row["numbers"]
        reports.append(row)
    ledger_b, ledger_a = ({r["key"]: r for r in snap["ledger"]} for snap in (before, after))
    entries = []
    for key in list(ledger_b) + [k for k in ledger_a if k not in ledger_b]:
        b, a = ledger_b.get(key), ledger_a.get(key)
        same = bool(b and a) and all(b[f] == a[f] for f in ("count", "amount", "fingerprint"))
        shown = b or a
        entries.append({"key": key, "label": shown["label"], "count": shown["count"], "amount": shown["amount"], "equal": same})
        checked += 3
        if not same:
            differences.append({"where": f"Entries · {shown['label']}", "label": "count · amount · fingerprint",
                                "before": f"{b['count']} · {b['amount']}" if b else "none", "after": f"{a['count']} · {a['amount']}" if a else "none"})
    return {"equal": not differences, "numbers_checked": checked, "reports": reports, "entries": entries,
            "headline": _headline(before, after, site_id), "differences": differences[:40], "difference_count": len(differences)}
