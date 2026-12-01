"""FD / BG in the checker's window (owner rule 2026-12-01): the real details in plain words up front; internal fields
(checked status, times, who-ids) stay in a "More details" box with friendly dates and names."""
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from deps import db

IST = ZoneInfo("Asia/Kolkata")
FD_MAIN = (("fd_number", "FD number"), ("site_name", "Site"), ("bank_name", "Bank"), ("principal_amount", "Principal"),
           ("funding_basis", "Funding basis"), ("interest_rate", "Interest rate %"), ("start_date", "Start date"),
           ("maturity_date", "Maturity date"), ("maturity_amount", "Maturity amount"), ("principal_remaining", "Principal remaining"),
           ("amount_received", "Amount received"), ("interest_earned", "Interest earned"), ("status", "Status"),
           ("break_date", "Break date"), ("break_note", "Break note"), ("close_date", "Close date"), ("notes", "Notes"),
           ("created_by_name", "Made by"))
BG_MAIN = (("bg_number", "BG number"), ("site_name", "Site"), ("bank_name", "Bank"), ("beneficiary_name", "Beneficiary"),
           ("purpose_name", "Purpose"), ("purpose_note", "Purpose note"), ("bg_amount", "BG amount"), ("lien_amount", "FD lien amount"),
           ("linked_fd", "Linked FD"), ("issue_date", "Issue date"), ("expiry_date", "Expiry date"), ("total_charges", "Total charges"),
           ("status", "Status"), ("notes", "Notes"), ("created_by_name", "Made by"))
BASIS = {"record_only": "Record only", "funded": "Funded", "opening_balance": "Opening balance"}
# Names the window already shows (Bank / Beneficiary / Made by): not repeated in More details.
SAME_AS_SHOWN = {"party_name", "operator_name"}
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")
ENUM = re.compile(r"^[a-z]+(_[a-z]+)*$")
ENUM_KEY = re.compile(r"(status|intent|type|basis|mode|kind)$")


def day(value):
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").strftime("%d %b %Y")
    except ValueError:
        return value


def stamp(value):
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).astimezone(IST).strftime("%d %b %Y, %I:%M %p")
    except ValueError:
        return value


async def linked_fd_number(cid, fd_id):
    fd = await db.fd_master.find_one({"company_id": cid, "id": fd_id}, {"_id": 0, "fd_number": 1})
    if not fd:
        gone = await db.fd_bg_deleted.find_one({"company_id": cid, "source": "fd_master", "source_id": fd_id}, {"_id": 0, "ref": 1})
        fd = {"fd_number": f"{gone['ref']} (deleted)"} if gone else None
    return (fd or {}).get("fd_number") or "—"


def _main_value(key, value):
    if key == "funding_basis":
        return BASIS.get(value, value)
    if key == "status" and isinstance(value, str) and value.isupper():
        return value.capitalize()
    return day(value) if key.endswith("_date") else value


def _more_value(key, value, people):
    if isinstance(value, str) and UUID.match(value):
        return people.get(value) or value
    if isinstance(value, str) and STAMP.match(value):
        return stamp(value)
    if key.endswith("_date"):
        return day(value)
    if isinstance(value, str) and ENUM.match(value) and ENUM_KEY.search(key):
        return value.replace("_", " ").capitalize()
    return value


async def fd_bg_view(kind, doc, plain_fields, words):
    """(main rows, more rows) for an FD or BG; plain_fields is the generic key list the window used before."""
    main_keys = FD_MAIN if kind == "fd_master" else BG_MAIN
    values = dict(doc)
    if kind == "bg_master" and doc.get("linked_fd_id"):
        values["linked_fd"] = await linked_fd_number(doc["company_id"], doc["linked_fd_id"])
    main = [{"label": label, "value": _main_value(key, values[key])} for key, label in main_keys if values.get(key) not in ("", None)]
    shown = {key for key, _ in main_keys} | SAME_AS_SHOWN
    rest = [k for k in plain_fields if k not in shown]
    ids = [doc[k] for k in rest if isinstance(doc[k], str) and UUID.match(doc[k])]
    people = {u["id"]: u["name"] for u in await db.users.find({"company_id": doc["company_id"], "id": {"$in": ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(len(ids))} if ids else {}
    more = [{"label": words(k), "value": _more_value(k, doc[k], people)} for k in rest]
    return main, more
