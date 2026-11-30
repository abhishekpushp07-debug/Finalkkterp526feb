"""Employee tracking (/employee-tracking): Roz ki report, Sab employees, Monday report, Mera samay, Mahine ka score.
Counts and times are the website endpoint's own; where the website's screen adds rows or folds days (weeks, months), the same sum is done here in the same order."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from . import kit
from .kit import F, b, cols, open_link

E = "/api/employee-tracking"
IST = ZoneInfo("Asia/Kolkata")
TEAM = "admin.employee_tracking.view"
TARGET, BREAK = 7 * 3600, 5 * 60
STATUS = {"ok": "7 ghante poore", "short": "7 ghante se kam", "absent": "Kaam nahi kiya", "sunday": "Sunday (chhutti)", "live": "Aaj chal raha hai"}
NAMES = {"dashboard": "Dashboard", "challans": "Challans", "bills": "Bills", "payments": "Payments", "expenses": "Daily Kharch", "receipts": "Govt Receipts",
         "checking": "Checking", "ledgers": "Ledgers", "loans": "Loans", "advances": "Staff Advances", "site-transfers": "Site Transfers", "roznamcha": "Roznamcha", "p2": "P2",
         "fd": "Fixed Deposits", "bg": "Bank Guarantees", "salary": "Salary", "other-income": "Other Income", "other-expenses": "Other Expenses",
         "company-report": "Company Report", "budget": "Budget", "inventory": "Inventory", "settings": "Settings", "admin": "Admin", "reports": "Reports",
         "insights": "Insights", "work-programme": "Work Programme", "employee-tracking": "Employee Tracking", "outstanding": "Outstanding",
         "market-rates": "Market Rates", "audit-trail": "Audit Trail"}
CHECK_MODULES = {"challan": "Challan", "challans": "Challan", "bill": "Bill", "bills": "Bill", "payment": "Payment", "payments": "Payment", "expense": "Daily Kharch",
                 "expenses": "Daily Kharch", "roznamcha": "Roznamcha", "p2": "P2", "receipt": "Govt Receipt", "receipts": "Govt Receipt"}
ENTRY = {"bills": "Bill", "challans": "Challan", "payments": "Payment", "expenses": "Daily Kharch", "other_expenses": "Other Expense", "roznamcha_expenses": "Roznamcha kharch",
         "roznamcha_entries": "Roznamcha entry", "roznamcha_wallets": "Roznamcha wallet", "govt_receipts": "Govt Receipt", "p2_deals": "P2 deal", "p2_receipts": "P2 receipt",
         "salary_payments": "Salary payment", "salary_slips": "Salary slip", "salary_staff": "Salary staff", "staff_advances": "Staff advance", "loans_v2": "Loan",
         "loan_disbursements_v2": "Loan drawdown", "loan_payments_v2": "Loan repayment", "fd_master": "FD", "fd_cash_movements": "FD movement", "bg_master": "BG",
         "bg_charges": "BG charge", "other_income": "Other Income", "site_transfers_v2": "Site Transfer", "stock_transactions": "Stock entry", "stock_counts": "Stock count",
         "opening_balances": "Opening balance", "parties": "Party", "items": "Item", "item_categories": "Item category", "units": "Unit", "sites": "Site", "projects": "Project",
         "bank_accounts": "Bank", "users": "Employee", "user_has_roles": "Employee role", "user_has_direct_permissions": "Employee permission", "roles": "Role",
         "role_has_permissions": "Role permission", "designations": "Designation", "monthly_budgets": "Budget", "budget_categories": "Budget head",
         "special_expenses": "Special Expense", "wp_stage": "Work Programme stage", "checking_settings": "Checking setting", "bg_expenses": "BG expense",
         "bg_lien_events": "BG lien", "fd_income": "FD income", "p2_expenses": "P2 expense", "loans": "Loan (old)", "staff_advance_settlements": "Advance settlement",
         "bill_types": "Bill type", "party_types": "Party type", "payment_types": "Payment type", "bill_retention_events": "Bill retention",
         "bill_withholding_remittances": "Withholding remittance", "govt_receipt_events": "Govt Receipt event", "loan_rate_events": "Loan rate change",
         "wp_site_config": "Work Programme setup", "wp_stage_achieved_monthly": "Work Programme progress", "wp_stage_material_exec": "Work Programme material",
         "wp_stage_material_plan": "Work Programme material plan", "wp_stage_plan_monthly": "Work Programme plan"}
ACTIONS = {"created": "Banaya", "updated": "Badla", "deleted": "Hataya", "added": "Photo lagayi", "removed": "Photo hatayi"}
MODES = [{"id": "day", "name": "Din"}, {"id": "week", "name": "Hafta"}, {"id": "month", "name": "Mahina"}]
SORTS = [{"id": "default", "name": "Laal pehle"}, {"id": "time", "name": "Kam samay pehle"}, {"id": "break", "name": "Zyada break pehle"}, {"id": "idle", "name": "Zyada inactive pehle"},
         {"id": "errors", "name": "Zyada galtiyan pehle"}, {"id": "entries", "name": "Kam entries pehle"}, {"id": "name", "name": "Naam se"}]
ORDER = {"time": lambda e: e["total"], "idle": lambda e: -(e.get("idle_seconds") or 0), "break": lambda e: -(e.get("break_seconds") or 0),
         "errors": lambda e: -(e.get("errors_found") or 0), "entries": lambda e: e.get("entries_made") or 0, "name": lambda e: (e.get("name") or "").lower()}
GROUPS = [{"id": "day", "name": "Din-wise"}, {"id": "week", "name": "Hafta-wise"}, {"id": "month", "name": "Mahina-wise"}]
PRESETS = [{"id": "today", "name": "Aaj"}, {"id": "yesterday", "name": "Kal"}, {"id": "week", "name": "Is hafte"}, {"id": "last7", "name": "Pichhle 7 din"},
           {"id": "month", "name": "Is mahine"}, {"id": "lastMonth", "name": "Pichhla mahina"}, {"id": "quarter", "name": "Is quarter (3 mahine)"},
           {"id": "half", "name": "Is chhamahi (6 mahine)"}, {"id": "year", "name": "Is saal (April se)"}]


def duration(seconds):
    minutes = int((seconds or 0) // 60)
    return f"{minutes}m" if minutes < 60 else f"{minutes // 60}h {minutes % 60:02d}m"


def clock(value):
    """A moment on India's clock, as the website's screen writes it: 09:05 am."""
    if value in (None, ""):
        return "—"
    moment = datetime.fromtimestamp(value, IST) if isinstance(value, (int, float)) else datetime.fromisoformat(value).astimezone(IST)
    return moment.strftime("%I:%M %p").lower()


def day_label(day):
    return b.fmt(day, "date")


def screen_name(path):
    head, *rest = [p for p in (path or "/").split("/") if p] or [""]
    if not head:
        return "Home"
    return " · ".join([NAMES.get(head) or head.replace("-", " "), *["entry" if part == ":id" else part.replace("-", " ") for part in rest]])


def check_module(key):
    return CHECK_MODULES.get(key) or (key or "Other").replace("_", " ").replace("-", " ")


def entry_label(module):
    return ENTRY.get(module) or (module or "Entry").replace("_", " ")


def last_working_day():
    day = kit.today() - timedelta(days=1)
    return (day - timedelta(days=1) if day.weekday() == 6 else day).isoformat()


def preset_days(key):
    """The period buttons of the website (financial-year quarters and halves)."""
    t = kit.today()
    year_start = kit.fy_start(t)
    quarter = date(t.year, t.month - ((t.month + 8) % 3), 1)
    half = year_start if 4 <= t.month <= 9 else date(t.year if t.month >= 10 else t.year - 1, 10, 1)
    first = {"today": t, "yesterday": t - timedelta(days=1), "week": t - timedelta(days=t.weekday()), "last7": t - timedelta(days=6), "month": t.replace(day=1),
             "lastMonth": (t.replace(day=1) - timedelta(days=1)).replace(day=1), "quarter": quarter, "half": half, "year": year_start}[key]
    last = {"yesterday": t - timedelta(days=1), "lastMonth": t.replace(day=1) - timedelta(days=1)}.get(key, t)
    return first.isoformat(), last.isoformat()


def span(ask):
    """The dates of a ranged view: typed dates, else the period button, else the website's first view (the last 7 days)."""
    if ask["date_from"] or ask["date_to"]:
        start, end = ask["date_from"] or ask["date_to"], ask["date_to"] or kit.today().isoformat()
    else:
        start, end = preset_days(ask["preset"] or "last7")
    if start > end:
        raise HTTPException(400, "From taarikh, To taarikh se pehle honi chahiye.")
    ask.period = kit.period_words(start, end)
    return start, end


def group_of(ask):
    """Hafta-wise / Mahina-wise; the three long period buttons switch to month-wise, as on the website."""
    return ask["group"] or ("month" if ask["preset"] in ("quarter", "half", "year") and not (ask["date_from"] or ask["date_to"]) else "day")


def timeline(spans):
    """[[start, end], ...] in epoch seconds -> the stretches of work and the gaps between them (a gap over 5 minutes is a break)."""
    spans = spans or []
    sessions = [{"from": clock(a), "to": clock(z), "long": duration(z - a)} for a, z in spans]
    gaps = [{"no": i + 1, "kind": "Break" if a - spans[i][1] > BREAK else "Inactive", "from": clock(spans[i][1]), "to": clock(a), "long": duration(a - spans[i][1])}
            for i, (a, _) in enumerate(spans[1:])]
    return sessions, gaps


def idle_text(e):
    return f"{e.get('idle_count') or 0} baar · {duration(e.get('idle_seconds'))}"


def break_text(e):
    return f"{e.get('break_count') or 0} baar · {duration(e.get('break_seconds'))}"


def break_blocks(day):
    """Every inactive gap of a day (break or short idle), and the stretches of unbroken work."""
    if not day.get("timeline"):
        return [b.note(f"Is din ka break-wise byora darj nahi hai (yeh tracking is din ke baad shuru hui). Pehli se aakhri baar ke beech lagbhag {duration(day.get('idle_seconds'))} kaam nahi hua."
                       if day.get("seconds") else "Is din koi kaam ka samay darj nahi.")]
    sessions, gaps = timeline(day.get("spans"))
    return [b.table("Inactive aur break", cols(("no", "#", "count"), ("kind", "Kya"), ("from", "Kab se"), ("to", "Kab tak"), ("long", "Kitni der")), gaps) if gaps
            else b.note("Koi break ya inactive samay nahi: 3 minute se lamba koi gap nahi mila."),
            b.table("Lagataar kaam ke hisse", cols(("from", "Kab se"), ("to", "Kab tak"), ("long", "Kitni der")), sessions) if sessions else None]


def sections_table(e, screens=False):
    rows = e.get("sections") or []
    if not rows:
        return [b.note("Koi kaam ka samay darj nahi")]
    out = [b.table("Kis section me kitna samay", cols(("section", "Section"), ("minutes", "Minute", "count")), [{"section": s["section"], "minutes": s["minutes"]} for s in rows])]
    if screens and e.get("screens"):
        out.append(b.table("Kis screen par kitna samay", cols(("section", "Section"), ("screen", "Screen"), ("long", "Samay")),
                           [{"section": x.get("section"), "screen": screen_name(x["screen"]), "long": duration(x["seconds"])} for x in e["screens"]]))
    return out


def entries_blocks(e, day):
    types, sites = e.get("entries_by_type") or [], e.get("sites_worked") or []
    return [b.facts([("Banayi", e.get("entries_made") or 0), ("Badli", e.get("entries_changed") or 0), ("Masters", e.get("masters_changed") or 0), ("Photos", e.get("photos") or 0),
                     ("Check ki", e.get("checks") or 0), *([("Checking me pending", e.get("checking_pending") or 0)] if day else [])], "Entries (sirf ginti)"),
            b.table("Kis type ki kitni entries", cols(("label", "Type"), ("count", "Entries", "count")), [{"label": t["label"], "count": t["count"]} for t in types]) if types else None,
            b.table("Kis site par kaam kiya (entries)", cols(("name", "Site"), ("count", "Entries", "count")), [{"name": s["name"], "count": s["count"]} for s in sites]) if sites else None,
            b.facts([("Pakdi gayi", e.get("errors_found") or 0), ("Theek ki", e.get("errors_fixed") or 0), *([("Abhi baaki", e.get("errors_open") or 0)] if day else [])], "Checking me galtiyan"),
            b.note("Pakdi gayi = checker ne is employee ki entry reject ya flag ki. Theek ki = reject/flag hui entry sudhaar kar dobara bheji. Abhi baaki = reject/flag hui entry jo ab tak theek nahi hui.")]


# ── Roz ki report ──

async def daily_rows(ask):
    mode, day = ask["mode"], ask["day"] or last_working_day()
    if day > kit.today().isoformat():
        raise HTTPException(400, "Aane wale din ki report nahi hoti")
    if mode == "day":
        data = await ask.reader.get(f"{E}/daily", {"day": day})
        rows, live = [{**e, "total": e["seconds"]} for e in data["employees"]], bool(data.get("live"))
        note, ask.period = "Aaj ka din: abhi chal raha hai" if live else f"Raat ko bani report · {day_label(day)}", kit.period_words(day, day)
        return mode, day, day, rows, live, note
    start = (date.fromisoformat(day) - timedelta(days=6 if mode == "week" else 29)).isoformat()
    data = await ask.reader.get(f"{E}/summary", {"date_from": start, "date_to": day})
    rows = [{**e, "total": e["total_seconds"], "alert": e["alert_days"] > 0} for e in data["employees"]]
    ask.period = kit.period_words(start, day)
    return mode, start, day, rows, False, f"{day_label(start)} se {day_label(day)} tak ka jod"


async def daily(ask):
    mode, _, day, rows, live, note = await daily_rows(ask)
    await ask.say("mode")
    await ask.say("sort")
    if not rows:
        return b.section("employee-tracking", "Roz ki report", note, [b.note("Is din ke liye koi employee report nahi")])
    add = lambda key: sum(r.get(key) or 0 for r in rows)
    alerts, idle_now, on_break = sum(1 for r in rows if r.get("alert")), sum(1 for r in rows if (r.get("idle_now_seconds") or 0) > 0), sum(1 for r in rows if r.get("on_break_now"))
    tiles = b.tiles([
        b.tile("Employees", len(rows), "count", "rose" if alerts else "green", f"{alerts} laal (7 ghante se kam)"), b.tile("Kul kaam ka samay", duration(add("total")), "text", sub="Sab employees ka jod"),
        b.tile("Entries banayi", add("entries_made"), "count", "blue", f"{add('entries_changed')} entries badli"),
        b.tile("Galtiyan pakdi", add("errors_found"), "count", "rose" if add("errors_found") else "green", f"{add('errors_fixed')} theek ki"),
        b.tile("Inactive (3 min+)", f"{add('idle_count')} baar", "text", "rose" if add("idle_count") else "green",
               f"{duration(add('idle_seconds'))} · abhi {idle_now} inactive" if live else f"Kul {duration(add('idle_seconds'))}"),
        b.tile("Break (5 min+)", f"{add('break_count')} baar", "text", "rose" if add("break_count") else "green",
               f"{duration(add('break_seconds'))} · abhi {on_break} break par" if live else f"Kul {duration(add('break_seconds'))}")])
    word = (ask["q"] or "").strip().lower()
    found = [e for e in rows if word in f"{e.get('name')} {e.get('designation')} {e.get('phone')}".lower()]
    if ask["sort"] in ORDER:
        found = sorted(found, key=ORDER[ask["sort"]])
    lines = [{"name": e.get("name"), "role": e.get("designation") or e.get("phone"),
              "alert": ("7 ghante se kam" if mode == "day" else f"{e['alert_days']} din 7 ghante se kam") if e.get("alert") else "",
              "now": (f"{'Abhi break par' if e.get('on_break_now') else 'Abhi inactive'}: {duration(e['idle_now_seconds'])} se koi kaam nahi" if (e.get("idle_now_seconds") or 0) > 0 else "") if mode == "day" else "",
              "total": duration(e["total"]), "entries": e.get("entries_made") or 0, "errors": e.get("errors_found") or 0, "idle": idle_text(e), "break": break_text(e),
              "_open": open_link("employee-tracking.person", e.get("name") or "", mode=mode, day=day, user=e["user_id"])} for e in found]
    shown, page = ask.rows(lines)
    table = b.table(f"{len(found)} employees", cols(("name", "Employee"), ("role", "Designation / phone"), ("alert", "Laal"), ("total", "Kul samay"), ("entries", "Entries banayi", "count"),
                                                    ("errors", "Galtiyan pakdi", "count"), ("idle", "Inactive (3 min+)"), ("break", "Break (5 min+)"),
                                                    *([("now", "Abhi")] if live else [])), shown)
    table["page"] = page
    return b.section("employee-tracking", "Roz ki report", note, [tiles, table if found else b.note("Koi employee nahi mila.")])


async def person(ask):
    """One employee of the Roz ki report: the five segments of his card."""
    mode, _, _day, rows, _live, note = await daily_rows(ask)
    await ask.say("mode")
    e = next((r for r in rows if r["user_id"] == ask["user"]), None)
    if not e:
        return b.section("employee-tracking.person", "Employee", note, [b.note("Is din ke liye is employee ki report nahi")])
    ask.words.append({"key": "user", "label": "Employee", "value": e["user_id"], "text": e.get("name") or ""})
    head = b.headline(e.get("name") or "", duration(e["total"]), "text",
                      " · ".join(x for x in (e.get("designation") or e.get("phone"), ("7 ghante se kam" if mode == "day" else f"{e['alert_days']} din 7 ghante se kam") if e.get("alert") else "") if x))
    if mode == "day":
        blocks = [head,
                  b.note(f"{'Abhi break par' if e.get('on_break_now') else 'Abhi inactive'}: {duration(e['idle_now_seconds'])} se koi kaam nahi") if (e.get("idle_now_seconds") or 0) > 0 else None,
                  b.facts([("Pehli baar", clock(e.get("first_seen"))), ("Aakhri baar", clock(e.get("last_seen"))), ("Kul kaam", duration(e.get("seconds"))),
                           ("Pehli entry", clock(e.get("first_entry_at"))), ("Aakhri entry", clock(e.get("last_entry_at"))),
                           ("7 ghante me se", f"{min(100, kit.js_round((e.get('seconds') or 0) / TARGET * 100))}%"),
                           ("Sabse lamba lagataar kaam", duration(e.get("longest_session_seconds")))], "Samay"),
                  *sections_table(e, True), *entries_blocks(e, True),
                  b.facts([("Kitni baar inactive (3 min+)", e.get("idle_count") or 0), ("Kul inactive samay", duration(e.get("idle_seconds"))),
                           ("Break (5 min se zyada)", f"{e.get('break_count') or 0} baar"), ("Kul break samay", duration(e.get("break_seconds"))),
                           ("Sabse lamba break", duration(e.get("longest_break_seconds")))], "Inactive aur break"), *break_blocks(e)]
    else:
        days = [{"date": d["date"], "weekday": d.get("weekday"), "time": duration(d.get("seconds")), "entries": d.get("entries_made") or 0, "errors": d.get("errors_found") or 0,
                 "idle": idle_text(d), "break": break_text(d), "status": STATUS.get(d.get("status"), d.get("status"))} for d in e.get("days") or []]
        blocks = [head,
                  b.facts([("Kul samay", duration(e.get("total_seconds"))), ("Avg / kaam ka din", duration(e.get("avg_seconds"))), ("Din aaye", e.get("present_days")),
                           ("Laal din", e.get("alert_days")), ("Absent din", e.get("absent_days"))], "Samay"),
                  *sections_table(e), *entries_blocks(e, False),
                  b.table("Din-wise: samay, entries, galtiyan, inactive, break", cols(("date", "Din", "date"), ("weekday", "Vaar"), ("time", "Samay"), ("entries", "Entries", "count"),
                                                                                      ("errors", "Galtiyan", "count"), ("idle", "Inactive"), ("break", "Break"), ("status", "Haal")), days)]
    return b.section("employee-tracking.person", e.get("name") or "Employee", note, blocks)


# ── Sab employees ──

async def team(ask):
    start, end = span(ask)
    data = await ask.reader.get(f"{E}/summary", {"date_from": start, "date_to": end})
    t, group = data["totals"], group_of(ask)
    word = (ask["q"] or "").strip().lower()
    found = [e for e in data["employees"] if (not ask["only_alerts"] or e["alert_days"] > 0) and word in f"{e.get('name')} {e.get('designation')} {e.get('phone')}".lower()]
    if ask["only_alerts"]:
        ask.words.append({"key": "only_alerts", "label": "Sirf laal wale", "value": True, "text": "Haan"})
    lines = [{"name": e.get("name"), "role": f"{e.get('designation') or 'Employee'} · {e.get('phone')}", "total": duration(e["total_seconds"]), "avg": duration(e["avg_seconds"]),
              "today": "—" if e.get("today_seconds") is None else duration(e["today_seconds"]), "red": e["alert_days"], "red_how": f"{e['short_days']} kam · {e['absent_days']} absent",
              "checks": e.get("checks") or 0, "edits": e.get("edits") or 0, "photos": e.get("photos") or 0,
              "_open": open_link("employee-tracking.days", e.get("name") or "", user=e["user_id"], date_from=start, date_to=end, group=group)} for e in found]
    shown, page = ask.rows(lines)
    table = b.table(f"{len(found)} employees", cols(("name", "Employee"), ("role", "Designation · phone"), ("total", "Kul samay"), ("avg", "Avg / din"), ("today", "Aaj"),
                                                    ("red", "Laal din", "count"), ("red_how", "Kam · absent"), ("checks", "Checks", "count"), ("edits", "Edits", "count"),
                                                    ("photos", "Photos", "count")), shown)
    table["page"] = page
    return b.section("employee-tracking.team", "Sab employees", ask.period["text"], [
        b.tiles([b.tile("Employees", t["employees"], "count"),
                 b.tile("Laal din", t["alert_days"], "count", "rose" if t["alert_days"] else "green", f"{t['short_days']} din 7 ghante se kam · {t['absent_days']} din absent"),
                 b.tile("Alert wale employees", t["employees_with_alert"], "count", "rose" if t["employees_with_alert"] else "green"),
                 b.tile("Checking decisions", t["checks"], "count", "blue"),
                 b.tile("Edits · Photos", f"{t.get('edits') or 0} · {t.get('photos') or 0}", "text", "blue", "Kitni entries banayi/badli · kitni photo lagayi/hatayi")]),
        b.note(f"{t['employees_with_alert']} employee is period mein kisi din 7 ghante se kam rahe. Laal line kholkar din-wise dekhiye.") if t["employees_with_alert"] > 0 else None,
        b.note("Tracking abhi shuru nahi hui. Jaise hi koi employee app kholega, uska samay yahan dikhne lagega.") if not data.get("tracking_started_on") else None,
        table if found else b.note("Koi employee nahi mila.")])


def monday_of(day):
    d = date.fromisoformat(day)
    return (d - timedelta(days=d.weekday())).isoformat()


def folds(days, group):
    """Days folded into weeks (Monday to Sunday) or months, newest first: the website's own sum (groupDays)."""
    kept = {}
    for d in days:
        kept.setdefault(d["date"][:7] if group == "month" else monday_of(d["date"]), []).append(d)
    out = []
    for key, rows in kept.items():
        judged = [d for d in rows if d.get("status") in ("ok", "short", "absent")]
        add = lambda field, rows=rows: sum(d.get(field) or 0 for d in rows)
        start, end = rows[-1]["date"], rows[0]["date"]
        out.append({"key": key, "from": start, "to": end, "label": date.fromisoformat(f"{key}-01").strftime("%B %Y") if group == "month" else f"{day_label(start)} – {day_label(end)}",
                    "seconds": add("seconds"), "working": len(judged), "present": sum(1 for d in judged if d["status"] != "absent"),
                    "short": sum(1 for d in judged if d["status"] == "short"), "absent": sum(1 for d in judged if d["status"] == "absent"),
                    "avg": kit.js_round(sum(d.get("seconds") or 0 for d in judged) / len(judged)) if judged else 0,
                    **{f: add(f) for f in ("checks", "edits", "photos", "break_count", "break_seconds")}})
    return out


def day_line(d, user, own):
    return {"date": d["date"], "weekday": d.get("weekday"), "status": STATUS.get(d.get("status"), d.get("status")), "time": duration(d.get("seconds")),
            "seen": f"{clock(d.get('first_seen'))} – {clock(d.get('last_seen'))}", "checks": d.get("checks") or 0, "edits": d.get("edits") or 0, "photos": d.get("photos") or 0,
            "break": f"{d.get('break_count') or 0} ({duration(d.get('break_seconds'))})", "idle": d.get("idle_count") or 0,
            "_open": open_link("employee-tracking.day", day_label(d["date"]), user=user, day=d["date"], own="1" if own else None)}


DAY_COLS = cols(("date", "Din", "date"), ("weekday", "Vaar"), ("status", "Haal"), ("time", "Samay"), ("seen", "Pehli – aakhri baar"), ("checks", "Check", "count"),
                ("edits", "Edit", "count"), ("photos", "Photo", "count"), ("break", "Break"), ("idle", "Baar inactive", "count"))
NO_DAYS = "Is period mein koi din nahi (tracking shuru hone se pehle ya joining se pehle ke din nahi gine jaate)."


def days_table(ask, days, group, user, own, report, carry):
    if not days:
        return b.note(NO_DAYS)
    if group == "day":
        shown, page = ask.rows([day_line(d, user, own) for d in days])
        table = b.table(f"{len(days)} din", DAY_COLS, shown)
    else:
        lines = [{"label": f["label"], "seen": f"Haziri {f['present']} / {f['working']} kaam ke din · avg {duration(f['avg'])} / din",
                  "red": f"{f['short'] + f['absent']} laal din ({f['short']} kam · {f['absent']} absent)" if f["short"] + f["absent"] else "", "time": duration(f["seconds"]),
                  "checks": f["checks"], "edits": f["edits"], "photos": f["photos"], "break": f"{f['break_count']} ({duration(f['break_seconds'])})",
                  "_open": open_link(report, f["label"], **carry, date_from=f["from"], date_to=f["to"], group="day")} for f in folds(days, group)]
        shown, page = ask.rows(lines)
        table = b.table("Hafta-wise" if group == "week" else "Mahina-wise", cols(("label", "Hafta" if group == "week" else "Mahina"), ("seen", "Haziri"), ("red", "Laal din"), ("time", "Samay"),
                                                                                ("checks", "Check", "count"), ("edits", "Edit", "count"), ("photos", "Photo", "count"), ("break", "Break")), shown)
    table["page"] = page
    return table


def person_tiles(e):
    return b.tiles([b.tile("Kul samay", duration(e["total_seconds"]), "text"), b.tile("Avg / din", duration(e["avg_seconds"]), "text"),
                    b.tile("Aaj", "—" if e.get("today_seconds") is None else duration(e["today_seconds"]), "text"),
                    b.tile("Laal din", e["alert_days"], "count", "rose" if e["alert_days"] else "green", f"{e['short_days']} kam · {e['absent_days']} absent"),
                    b.tile("Checks", e.get("checks") or 0, "count"), b.tile("Edits", e.get("edits") or 0, "count"), b.tile("Photos", e.get("photos") or 0, "count")])


async def days(ask):
    """One employee of 'Sab employees': his days (or weeks / months) of the period."""
    start, end = span(ask)
    data = await ask.reader.get(f"{E}/summary", {"date_from": start, "date_to": end, "user_id": ask["user"]})
    e = (data.get("employees") or [None])[0]
    if not e:
        return b.section("employee-tracking.days", "Employee", ask.period["text"], [b.note("Koi employee nahi mila.")])
    ask.words.append({"key": "user", "label": "Employee", "value": e["user_id"], "text": e.get("name") or ""})
    group = group_of(ask)
    return b.section("employee-tracking.days", e.get("name") or "Employee", f"{e.get('designation') or 'Employee'} · {ask.period['text']}", [
        person_tiles(e), days_table(ask, e.get("days") or [], group, e["user_id"], False, "employee-tracking.days", {"user": e["user_id"]})])


async def me(ask):
    """Mera samay: the signed-in person's own days. The Owner's time is not tracked."""
    start, end = span(ask)
    data = await ask.reader.get(f"{E}/me", {"date_from": start, "date_to": end})
    e = data.get("employee")
    if not data.get("tracked") or not e:
        return b.section("employee-tracking.me", "Mera samay", ask.period["text"], [b.note("Owner ka samay track nahi hota.")])
    group = group_of(ask)
    return b.section("employee-tracking.me", "Mera samay", ask.period["text"], [
        b.tiles([b.tile("Aaj ab tak", "—" if e.get("today_seconds") is None else duration(e["today_seconds"]), "text", "blue", "Har minute update hota hai"),
                 b.tile("Kul samay", duration(e["total_seconds"]), "text"),
                 b.tile("Avg / kaam ka din", duration(e["avg_seconds"]), "text", "rose" if e["avg_seconds"] and e["avg_seconds"] < data["target_seconds"] else "green"),
                 b.tile("Laal din", e["alert_days"], "count", "rose" if e["alert_days"] else "green", f"{e['short_days']} kam · {e['absent_days']} absent")]),
        days_table(ask, e.get("days") or [], group, e["user_id"], True, "employee-tracking.me", {})])


async def one_day(ask):
    """One day of one employee: screens, checking, breaks, and what he changed."""
    day, own = ask["day"], ask["own"] or not ask.can(TEAM)
    if not day or not (own or ask["user"]):
        raise HTTPException(400, "Employee aur din dono chahiye")
    if own:
        if ask["user"] and ask["user"] != ask.user.get("id"):
            raise HTTPException(403, "Sirf apna samay dekh sakte hain")
        person_ = (await ask.reader.get(f"{E}/me", {"date_from": day, "date_to": day})).get("employee")
    else:
        person_ = ((await ask.reader.get(f"{E}/summary", {"date_from": day, "date_to": day, "user_id": ask["user"]})).get("employees") or [None])[0]
    full = ((person_ or {}).get("days") or [None])[0]
    ask.period = kit.period_words(day, day)
    if not full:
        return b.section("employee-tracking.day", day_label(day), "", [b.note(NO_DAYS)])
    user = person_["user_id"]
    ask.words.append({"key": "user", "label": "Employee", "value": user, "text": person_.get("name") or ""})
    line = await ask.reader.get(f"{E}/timeline", {"user_id": user, "day": day})
    screens = [{"screen": screen_name(s["screen"]), "long": duration(s["seconds"])} for s in (full.get("screens") or [])[:12]]
    by_module = [{"module": check_module(k), "count": v} for k, v in (full.get("checks_by_module") or {}).items()]
    link = {"user": user, "day": day}
    work = b.tiles([{**b.tile("Kya check kiya", full.get("checks") or 0, "count", "purple"),
                     "open": open_link("employee-tracking.checks", "Har checking", **link) if not own and (full.get("checks") or 0) > 0 else None},
                    {**b.tile("Kya edit kiya", full.get("edits") or 0, "count", "gold"),
                     "open": open_link("employee-tracking.activity", "Har edit aur photo", **link) if (full.get("edits") or 0) + (full.get("photos") or 0) > 0 else None},
                    {**b.tile("Photos", full.get("photos") or 0, "count", "blue"),
                     "open": open_link("employee-tracking.activity", "Har edit aur photo", **link) if (full.get("edits") or 0) + (full.get("photos") or 0) > 0 else None}], "Is din ka kaam")
    return b.section("employee-tracking.day", f"{person_.get('name') or ''} · {day_label(day)}", f"{full.get('weekday') or ''} · {STATUS.get(full.get('status'), full.get('status'))}", [
        b.headline("Kaam ka samay", duration(full.get("seconds")), "text", f"{clock(full.get('first_seen'))} – {clock(full.get('last_seen'))} · 7 ghante me se"),
        b.table("Kis screen par kitna samay", cols(("screen", "Screen"), ("long", "Samay")), screens) if screens else b.note("Is din koi screen time nahi."),
        work,
        b.table("Checking, module-wise", cols(("module", "Module"), ("count", "Checks", "count")), by_module) if by_module else b.note("Koi checking nahi."),
        b.facts([("Inactive", idle_text(full)), ("Break 5 min+", break_text(full))], "Inactive aur break"), *break_blocks({**full, **line}),
        None if (full.get("edits") or 0) + (full.get("photos") or 0) else b.note("Is din koi entry ya photo nahi badli.")])


async def checks(ask):
    data = await ask.reader.get(f"{E}/checks", {"user_id": ask["user"], "day": ask["day"]})
    ask.period = kit.period_words(data["date"], data["date"])
    lines = [{"at": clock(r.get("at")), "module": check_module(r.get("module")),
              "action": f"{r.get('action') or 'checked'}{' · roka gaya (30 second / tick baaki)' if r.get('result') == 'blocked' else ''}", "comment": r.get("comment") or "",
              "long": duration(r["seconds_spent"]) if r.get("seconds_spent") else ""} for r in data["checks"]]
    shown, page = ask.page(lines)
    table = b.table(f"{len(lines)} checking decisions", cols(("at", "Samay"), ("module", "Module"), ("action", "Kya kiya"), ("comment", "Comment"), ("long", "Kitni der dekha")), shown)
    table["page"] = page
    return b.section("employee-tracking.checks", "Kisne kya check kiya", day_label(data["date"]), [table if lines else b.note("Is din koi checking nahi.")])


def title(row):
    """'Bill BILL0001 · Party · ₹1,200': the entry as the website's activity line writes it."""
    amount = row.get("amount")
    return " · ".join(x for x in (f"{entry_label(row.get('module'))}{' ' + str(row['number']) if row.get('number') else ''}", row.get("name"),
                                  b.money_text(amount, "exact") if isinstance(amount, (int, float)) and not isinstance(amount, bool) else None) if x)


async def activity(ask):
    data = await ask.reader.get(f"{E}/activity", {"user_id": ask["user"], "day": ask["day"]})
    ask.period = kit.period_words(data["date"], data["date"])
    edits = [{"at": clock(r.get("at")), "what": ACTIONS.get(r.get("action"), r.get("action") or "Badla"), "entry": title(r), "count": len(r.get("changes") or []),
              "also": ", ".join(entry_label(m) for m in r.get("also") or []),
              "changes": " | ".join(f"{c['field'].replace('_', ' ')}: {c['old']} → {c['new']}" for c in r.get("changes") or [])} for r in data["edits"]]
    photos = [{"at": clock(r.get("at")), "what": ACTIONS.get(r.get("action"), r.get("action") or ""), "kind": "PDF" if r.get("kind") == "pdf" else "Photo", "file": r.get("file_name") or "",
               "entry": title(r)} for r in data["photos"]]
    return b.section("employee-tracking.activity", "Kya edit kiya · Photos", day_label(data["date"]), [
        b.table(f"Kya edit kiya ({len(edits)})", cols(("at", "Samay"), ("what", "Kya"), ("entry", "Entry"), ("count", "Badlav", "count"), ("also", "Saath mein"), ("changes", "Kya badla (purana → naya)")),
                edits) if edits else b.note("Is din koi entry banayi ya badli nahi."),
        b.table(f"Photos / PDF ({len(photos)})", cols(("at", "Samay"), ("what", "Kya"), ("kind", "File"), ("file", "Naam"), ("entry", "Kis entry par")), photos)
        if photos else b.note("Is din koi photo lagayi ya hatayi nahi.")])


# ── Monday report, Mahine ka score ──

def when_text(iso):
    moment = datetime.fromisoformat(iso).astimezone(IST)
    return f"{moment.strftime('%d %b %Y')}, {moment.strftime('%I:%M %p').lower()}"


def mail_line(data):
    mail = data.get("mail") or {}
    if data.get("running"):
        return f"Yeh hafta abhi chal raha hai. Iski mail agle Monday jayegi. {data.get('schedule')}."
    if mail.get("status") == "sent":
        return f"Mail {mail.get('to')} par bheji gayi · {when_text(mail['at']) if mail.get('at') else ''}"
    if mail.get("status") == "failed":
        return f"Mail nahi gayi: {mail.get('error') or 'dikkat aayi'}"
    return "Is hafte ki mail nahi gayi thi (us waqt email set nahi thi ya report band thi)."


async def weekly(ask):
    data = await ask.reader.get(f"{E}/weekly-report", {"week": ask["week"]})
    weeks = ask.offer("week", [{"id": w["start"], "name": f"{day_label(w['start'])} – {day_label(w['end'])}{' (chal raha hafta)' if w.get('running') else ''}"} for w in data["weeks"]])
    ask.words.append({"key": "week", "label": "Hafta (Monday se Sunday)", "value": data["week_start"], "text": weeks.get(data["week_start"], data["week_start"])})
    ask.period = kit.period_words(data["week_start"], data["week_end"])
    t = data["totals"]
    lines = []
    for r in data["employees"]:
        f = r["facts"]
        lines.append({"name": r.get("name"), "role": r.get("designation") or "Employee", "present": f"{f['present_days']} / {f['working_days']}", "total": duration(f["total_seconds"]),
                      "avg": duration(f["avg_seconds"]), "red": f["short_days"] + f["absent_days"], "entries": f["entries_made"] + f["entries_changed"],
                      "errors": f"{f['errors_found']} / {f['errors_fixed']}", "changed": f["checked_changes"], "score": r.get("score")})
    return b.section("employee-tracking.weekly", "Monday report", weeks.get(data["week_start"], ""), [
        b.note(mail_line(data)),
        b.tiles([b.tile("Employees", t["employees"], "count"), b.tile("Laal din", t["alert_days"], "count", "rose" if t["alert_days"] else "green", "7 ghante se kam ya absent"),
                 b.tile("Checking me pakdi galtiyan", t["errors_found"], "count", "rose" if t["errors_found"] else "green", f"{t['errors_fixed']} sudhari gayi"),
                 b.tile("Checked entry badli", t["checked_changes"], "count", "rose" if t["checked_changes"] else "green")]),
        b.table("Team", cols(("name", "Employee"), ("role", "Designation"), ("present", "Haziri"), ("total", "Kul samay"), ("avg", "Avg / din"), ("red", "Laal din", "count"),
                             ("entries", "Entries", "count"), ("errors", "Galti (mili / sudhari)"), ("changed", "Checked badli", "count"), ("score", "Score", "count")), lines)
        if lines else b.note("Is hafte koi employee nahi tha.")])


def this_month():
    return kit.today().isoformat()[:7]


async def score(ask):
    month = ask["month"] or this_month()
    data = await ask.reader.get(f"{E}/score", {"month": month})
    ask.words.append({"key": "month", "label": "Mahina", "value": month, "text": date.fromisoformat(f"{month}-01").strftime("%B %Y")})
    ask.period = kit.period_words(data["date_from"], data["date_to"])
    rules, people, pages = data["rule"], data["employees"], []
    weak = sum(1 for e in people if e.get("score") is not None and e["score"] < 50)
    lines = []
    for rank, e in enumerate(people, 1):
        f = e["facts"]
        lines.append({"rank": None if e.get("score") is None else rank, "name": f"{e.get('name')}{' (Aap)' if e['user_id'] == data.get('me') else ''}", "role": e.get("designation") or "Employee",
                      "present": f"{f['present_days']}/{f['working_days']} din", "avg": duration(f["avg_seconds"]), "grade": e.get("grade") or "", "score": e.get("score"), "entity": e["user_id"]})
        parts = [{"label": r["label"], "value": "—" if e["parts"].get(r["key"]) is None else str(e["parts"][r["key"]]) if r["max"] < 0 else f"{e['parts'][r['key']]} / {r['max']}", "how": r["how"]}
                 for r in rules]
        pages.append(b.entity(e["user_id"], e.get("name") or "", f"{e.get('score') if e.get('score') is not None else '—'}/100{' · ' + e['grade'] if e.get('grade') else ''}", [
            b.note(e["note"]) if e.get("note") else None,
            b.table("Score ke hisse", cols(("label", "Hissa"), ("value", "Number"), ("how", "Kaise")), parts),
            b.note(f"Entries {f['entries_made'] + f['entries_changed']} · Checks {f['checks']} · Galti mili {f['errors_found']}, sudhari {f['errors_fixed']} · "
                   f"Laal din {f['short_days'] + f['absent_days']} · Checked entry badli {f['checked_changes']} baar")]))
    return b.section("employee-tracking.score", "Mahine ka score", "Sabko sabka score dikhta hai. Score sirf tracker aur Checking ke record se banta hai.", [
        b.tiles([b.tile("Team ka average", data.get("average"), "count", "blue", "100 me se"), b.tile("Employees", len(people), "count"),
                 b.tile("Kamzor (50 se kam)", weak, "count", "rose" if weak else "green")]),
        b.table("Score kaise banta hai (100 number)", cols(("label", "Hissa"), ("max", "Number", "count"), ("how", "Kaise")), [{"label": r["label"], "max": r["max"], "how": r["how"]} for r in rules]),
        b.table(f"{len(people)} employees", cols(("rank", "#", "count"), ("name", "Employee"), ("role", "Designation"), ("present", "Haziri"), ("avg", "Avg"), ("grade", "Grade"),
                                                 ("score", "Score / 100", "count")), lines) if lines else b.note("Is company me abhi koi employee nahi hai.")],
        pages, "Employee")


RULE = ("Sirf kaam ka samay ginta hai: 3 minute tak koi click, typing ya scroll nahi to ghadi ruk jaati hai aur woh gap 'inactive' me darj hota hai; 5 minute se zyada inactive = break. "
        "Din mein 7 ghante se kam = laal alert (Sunday chhutti).")
G = {"group": "employee-tracking", "website": "/employee-tracking", "rights": [TEAM]}
OPEN = {"group": "employee-tracking", "website": "/employee-tracking", "rights": [], "anyone": True}
USER = F("user", "Employee", "one", "users", hidden=True)
MODE = F("mode", "Din / Hafta / Mahina", "choice", choices=MODES, default="day", about="Hafta = us din tak ke 7 din; Mahina = us din tak ke 30 din (website jaisa).")
DAY = F("day", "Din", "date", about="Khaali = pichhla kaam ka din (kal; kal Sunday ho to Saturday). Aaj ka din 'live' hota hai.")
RANGE = [F("preset", "Period", "choice", choices=PRESETS, about="Website ke period button. Tareekh likhne par yeh nahi lagta. Khaali = Pichhle 7 din."), F("date_from", "From", "date"),
         F("date_to", "To", "date"),
         F("group", "Din-wise / Hafta-wise / Mahina-wise", "choice", choices=GROUPS, about="Khaali = Din-wise (quarter / chhamahi / saal ke button par Mahina-wise).")]
SEARCH = F("q", "Employee dhoondhiye", "text", about="Naam, designation ya phone se.")
PAGE = [f for f in kit.PAGING if f["key"] != "q"]
REPORTS = [
    {**G, "id": "employee-tracking", "name": "Employee Tracking · Roz ki report", "read": daily, "source": [f"{E}/daily", f"{E}/summary"],
     "filters": [MODE, DAY, SEARCH, F("sort", "Kram", "choice", choices=SORTS, default="default"), *PAGE], "levels": ["Team", "Employee"],
     "meaning": "Har employee ka din: kitna samay kaam kiya, kitni entries banayi, checking me kitni galtiyan pakdi gayi, kitni baar inactive raha aur kitne break liye. " + RULE,
     "intent": "Roz subah dekhna ki kal team ne kitna aur kaisa kaam kiya; kaun 7 ghante se kam raha.",
     "understand": "Upar ke tiles sab employees ka jod hain (search se nahi badalte). Laal = 7 ghante se kam. Beete din ki report raat ko ban kar rakhi jaati hai; aaj ka din live hai. "
                   "Sirf ginti dikhti hai, entry ki detail nahi.",
     "errors": "Us din koi report na ho to 'Is din ke liye koi employee report nahi'. Aane wale din par 'Aane wale din ki report nahi hoti'. Report check: tiles = website ke rows ka jod; employees ki ginti = website."},
    {**G, "id": "employee-tracking.person", "name": "Employee Tracking · one employee (Roz ki report)", "read": person, "source": [f"{E}/daily", f"{E}/summary"], "child_of": "employee-tracking",
     "filters": [USER, MODE, DAY], "levels": ["Employee"],
     "meaning": "Ek employee ka card: Samay (pehli / aakhri baar, kul kaam, pehli / aakhri entry), kis section aur screen par kitna samay, entries ki ginti (type-wise, site-wise), "
                "checking me galtiyan, aur har inactive gap / break ka samay.",
     "intent": "Ek employee ka poora din ek jagah.", "understand": "Break = 5 minute se zyada inactive. '7 ghante me se' = kul kaam ÷ 7 ghante (100% se zyada nahi).",
     "errors": "Employee us din ki report me na ho to saaf line."},
    {**G, "id": "employee-tracking.team", "name": "Employee Tracking · Sab employees", "read": team, "source": [f"{E}/summary"],
     "filters": [*RANGE, SEARCH, F("only_alerts", "Sirf laal wale", "flag"), *PAGE], "levels": ["Team", "Employee", "Day"],
     "meaning": "Chune hue period me har employee: kul samay, average / din, aaj, laal din (kam + absent), checks, edits, photos.", "intent": "Poore hafte / mahine me team ka haal; kaun baar-baar kam raha.",
     "understand": "Laal din = 7 ghante se kam din + absent din (Sunday aur chalta hua din nahi ginte). Tiles server ka jod hain (search se nahi badalte).",
     "errors": "From > To par saaf error. Tracking shuru na hui ho to uski line."},
    {**G, "id": "employee-tracking.days", "name": "Employee Tracking · one employee's days", "read": days, "source": [f"{E}/summary"], "child_of": "employee-tracking.team",
     "filters": [USER, *RANGE, *PAGE], "levels": ["Employee", "Week / Month", "Day"],
     "meaning": "Ek employee ke din (ya hafte / mahine): haal, samay, pehli–aakhri baar, checks, edits, photos, break.", "intent": "Kis din kam kaam hua.",
     "understand": "Hafta / mahina ka jod = us ke dinon ka jod; average sirf kaam ke dinon ka.", "errors": "Koi din na ho to saaf line."},
    {**OPEN, "id": "employee-tracking.day", "name": "Employee Tracking · one day", "read": one_day, "source": [f"{E}/summary", f"{E}/me", f"{E}/timeline"], "child_of": "employee-tracking.days",
     "filters": [USER, kit.need(F("day", "Din", "date", hidden=True)), F("own", "Apna din", "flag", hidden=True)], "levels": ["Day", "Checks / edits"],
     "meaning": "Ek din: kis screen par kitna samay, kya check kiya (module-wise), har inactive gap aur break, kya edit kiya aur kaunsi photo lagayi.", "intent": "Ek din ki poori kahani.",
     "understand": "Team dekhne ka haq na ho to sirf apna din khulta hai (website jaisa).", "errors": "Doosre ka din bina haq ke: 'Sirf apna samay dekh sakte hain'."},
    {**G, "id": "employee-tracking.checks", "name": "Employee Tracking · checking decisions of a day", "read": checks, "source": [f"{E}/checks"], "child_of": "employee-tracking.day",
     "filters": [kit.need(USER), kit.need(F("day", "Din", "date", hidden=True)), *kit.PAGING], "levels": ["Checking decision"],
     "meaning": "Ek employee ne ek din me jo-jo check kiya: samay, module, kya kiya, comment, kitni der dekha.", "intent": "Checker ne dhyan se dekha ya nahi.",
     "understand": "'roka gaya' = 30 second se pehle ya tick ke bina check karne ki koshish.", "errors": "Kuch na ho to 'Is din koi checking nahi.'"},
    {**OPEN, "id": "employee-tracking.activity", "name": "Employee Tracking · edits and photos of a day", "read": activity, "source": [f"{E}/activity"], "child_of": "employee-tracking.day",
     "filters": [kit.need(USER), kit.need(F("day", "Din", "date", hidden=True))], "levels": ["Edit / photo"],
     "meaning": "Ek employee ne ek din me kya banaya / badla / hataya (purana → naya) aur kaunsi photo ya PDF lagayi / hatayi.", "intent": "Kisne kya badla.",
     "understand": "Ek save = ek line; 'Saath mein' = us save se jo doosre record bhi badle.", "errors": "Doosre ka kaam bina haq ke: 'Sirf apna kaam dekh sakte hain'."},
    {**G, "id": "employee-tracking.weekly", "name": "Employee Tracking · Monday report", "read": weekly, "source": [f"{E}/weekly-report"],
     "filters": [F("week", "Hafta (Monday se Sunday)", "one", about="Us hafte ka Monday (YYYY-MM-DD). Khaali = pichhla poora hafta. Chunne ke liye `applied.choices.week` (pichhle 12 hafte).",
                   web="chalta hafta + pichhle 12 hafte")], "levels": ["Team"],
     "meaning": "Wahi report jo har Monday mail me jaati hai: har employee ki haziri, kul samay, average, laal din, entries, galti (mili / sudhari), checked entry badli, score.",
     "intent": "Hafte bhar ka team ka kaam ek table me.", "understand": "Jinhe dhyan chahiye (kam score) woh sabse upar. Upar ki line batati hai ki us hafte ki mail gayi ya nahi.",
     "errors": "Galat hafta: 'Hafta Monday se shuru hota hai aur aane wala nahi ho sakta'."},
    {**OPEN, "id": "employee-tracking.me", "name": "Employee Tracking · Mera samay", "read": me, "source": [f"{E}/me"], "filters": [*RANGE, *PAGE], "levels": ["Me", "Week / Month", "Day"],
     "meaning": "Sign-in kiye hue vyakti ka apna samay, din-wise. Kisi aur ka nahi.", "intent": "Employee khud dekhe ki usne kitna kaam kiya.",
     "understand": "Owner ka samay track nahi hota; owner ko yahan wahi line dikhti hai.", "errors": "Owner ke liye: 'Owner ka samay track nahi hota.'"},
    {**OPEN, "id": "employee-tracking.score", "name": "Employee Tracking · Mahine ka score", "read": score, "source": [f"{E}/score"],
     "filters": [F("month", "Mahina", "text", about="YYYY-MM. Khaali = chalta mahina.")], "levels": ["Team", "Employee (score ke hisse)"],
     "meaning": "Har employee ka ek number, 100 me se: Samay 40 + Haziri 20 + Sahi kaam 30 + Galti sudhaar 10 − checked entry badalne ki katauti.", "intent": "Mahine bhar ka kaam ek number me.",
     "understand": "Sabko sabka score dikhta hai (owner ka niyam). Har employee ke hisse us ke panne (`entities`) me hain; table ki line ka `entity` us panne ki key hai.",
     "errors": "Aane wale mahine par 'Aane wale mahine ka score nahi hota'."},
]


async def check_daily(run, reader):
    day, c = last_working_day(), kit.checked
    section = await run("employee-tracking", {})
    site = (await reader.get(f"{E}/daily", {"day": day}))["employees"]
    if not site:
        return [c("Employees: pipeline = website", 0 if section["blocks"][0]["type"] == "note" else None, 0)]
    shown = {x["label"]: x["value"] for x in section["blocks"][0]["items"]}
    table = next(x for x in section["blocks"] if x["type"] == "table")
    return [c("Employees: pipeline = website", shown["Employees"], len(site)), c("Employees in the table = website", table["page"]["total"], len(site)),
            c("Entries banayi: pipeline = every employee of the website added", shown["Entries banayi"], sum(e.get("entries_made") or 0 for e in site)),
            c("Galtiyan pakdi: pipeline = every employee of the website added", shown["Galtiyan pakdi"], sum(e.get("errors_found") or 0 for e in site)),
            {"name": "Kul kaam ka samay: pipeline = every employee of the website added", "ok": shown["Kul kaam ka samay"] == duration(sum(e["seconds"] for e in site)),
             "left": shown["Kul kaam ka samay"], "right": duration(sum(e["seconds"] for e in site)), "note": ""}]


async def check_team(run, reader):
    start, end = preset_days("last7")
    section, c = await run("employee-tracking.team", {}), kit.checked
    site = await reader.get(f"{E}/summary", {"date_from": start, "date_to": end})
    shown = {x["label"]: x["value"] for x in section["blocks"][0]["items"]}
    table = next((x for x in section["blocks"] if x["type"] == "table"), None)
    t = site["totals"]
    return [c("Employees: pipeline = website", shown["Employees"], t["employees"]), c("Laal din: pipeline = website", shown["Laal din"], t["alert_days"]),
            c("Laal din: every employee added = total", sum(e["alert_days"] for e in site["employees"]), t["alert_days"]),
            c("Checking decisions: pipeline = website", shown["Checking decisions"], t["checks"]), c("Employees in the table = website", table["page"]["total"] if table else 0, len(site["employees"]))]


async def check_weekly(run, reader):
    section, c = await run("employee-tracking.weekly", {}), kit.checked
    site = await reader.get(f"{E}/weekly-report")
    shown = {x["label"]: x["value"] for x in section["blocks"][1]["items"]}
    t = site["totals"]
    return [c("Employees: pipeline = website", shown["Employees"], t["employees"]), c("Laal din: pipeline = website", shown["Laal din"], t["alert_days"]),
            c("Laal din: every employee added = total", sum(e["facts"]["short_days"] + e["facts"]["absent_days"] for e in site["employees"]), t["alert_days"]),
            c("Checked entry badli: pipeline = website", shown["Checked entry badli"], t["checked_changes"])]


async def check_score(run, reader):
    section, c = await run("employee-tracking.score", {}), kit.checked
    site = await reader.get(f"{E}/score", {"month": this_month()})
    shown = {x["label"]: x["value"] for x in section["blocks"][0]["items"]}
    scored = [e["score"] for e in site["employees"] if e.get("score") is not None]
    out = [c("Employees: pipeline = website", shown["Employees"], len(site["employees"])), c("Employee pages = employees", len(section["entities"]), len(site["employees"]))]
    if site.get("average") is not None:
        out += [c("Team ka average: pipeline = website", shown["Team ka average"], site["average"]),
                c("Team ka average = scores added ÷ employees with a score", kit.js_round(sum(scored) / len(scored)), site["average"])]
    return out


async def check_me(run, reader):
    section, c = await run("employee-tracking.me", {}), kit.checked
    start, end = preset_days("last7")   # the page's own first view
    site = await reader.get(f"{E}/me", {"date_from": start, "date_to": end})
    e = site.get("employee")
    table = next((x for x in section["blocks"] if x["type"] == "table"), None)
    if not site.get("tracked") or not e:   # the Owner: the website shows the same one line
        return [c("Not tracked on the website = one line on the pipeline, no figure", len(section["blocks"]), 1)]
    shown = {t["label"]: t["value"] for t in section["blocks"][0]["items"]}
    return [c("Laal din: pipeline = website", shown["Laal din"], e["alert_days"]), c("Laal din = kam + absent", e["short_days"] + e["absent_days"], e["alert_days"]),
            c("Days: pipeline = website", table["page"]["total"] if table else 0, len(e.get("days") or [])),
            c("Kul samay: every day added = total (seconds)", sum(d.get("seconds") or 0 for d in e.get("days") or []), e["total_seconds"])]


CHECKS = {"employee-tracking": check_daily, "employee-tracking.team": check_team, "employee-tracking.weekly": check_weekly, "employee-tracking.me": check_me, "employee-tracking.score": check_score}
