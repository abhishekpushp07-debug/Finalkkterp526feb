"""Pipeline v4 Pocket 6: Create. The app shows one form code for 13 entry types; the pipeline gives each form's shape (fields, lists, what is
required, the rules), checks it with the website form's own words, shows the website's own figures before saving ("Jaanch": the save runs
through the website's own path and is undone), and saves through the website's own path with the app's save key (sent again = the same one
entry). New entries go to Checking as Unchecked, like on the website; their history says "App se"."""
import hashlib
import json
import re
import secrets

from fastapi import HTTPException
from fastapi.routing import APIRoute

from business_commands.context import dry_runs
from entry_days import refused as old_day, with_days

from .inner import fail, reason
from .kit import today
from .phone import checks_only


class Refuse(Exception):
    """A website form rule that needs the person's own lists (the party's type, the party's items): its words go back like any other."""


class Warn(Exception):
    """A website warning the person must see before saving (Trip's double fare): like the duplicate-challan warning, Save needs the tick."""

    def __init__(self, code, message, matches=None):
        super().__init__(message)
        self.answer = {"ok": False, "errors": [], "preview": [], "warning": {"code": code, "message": message, "matches": matches or [],
                                                                            "confirm_box": "confirm_duplicate"}}


KEY = re.compile(r"^[A-Za-z0-9._:-]{8,100}$")
# Plan 12 Dec D: a draft on the phone (typed values + picked names only, in the phone's key store) keeps its save key; the server keeps
# every save key and its answer for good (never fewer than SAVE_KEY_DAYS), so a draft sent again days later = the same one entry.
DRAFTS = {"most": 20, "days": 7, "save_key_days": 30, "jaanch_again": True}
TYPES = {}


def field(key, label, kind="text", required=False, lst=None, option=None, about="", default=None, when=None, choices=None, columns=None, most=None):
    """One box of a form. kind: text | money | number | date | choice | list (a global list) | option (this form's own list) | lines | flag.
    when = {"field": key, "in": [values]} or {"field": key, "not_in": [values]} (or a list of these, all must hold): the box shows
    (and counts) only then; a hidden box is never sent. lines: `columns` = the boxes of one line."""
    out = {"key": key, "label": label, "kind": kind, "required": required, "about": about, "default": default}
    out.update({n: v for n, v in (("list", lst), ("option", option), ("when", when), ("choices", choices), ("columns", columns), ("most", most)) if v is not None})
    return out


def register(form):
    TYPES[form["key"]] = form
    return form


def can(user, right):
    return bool(user.get("is_owner") or user.get("is_super_admin") or right in user.get("permission_keys", []))


def may(user, form):
    """The website's own Create rights of this form (a Fee entry is itself a bill: Fee Register create + Bill create)."""
    rights = form["right"] if isinstance(form["right"], (list, tuple)) else [form["right"]]
    return all(can(user, right) for right in rights)


def find(user, key):
    form = TYPES.get(key)
    if not form:
        raise HTTPException(404, "No such entry type")
    if not may(user, form):
        raise HTTPException(403, "Is tarah ki entry banane ka haq aapke paas website par nahi hai.")
    return form


def public(form, user):
    return {"key": form["key"], "name": form["name"], "about": form["about"], "website": form["website"], "available": may(user, form),
            "photos": {"most": 10, "module": form["module"]}, "fields": with_days(user, form["path"], form["fields"])}


def option_names(form):
    names = set()
    for f in form["fields"]:
        names |= {f["option"]} if f.get("option") else set()
        names |= {c["option"] for c in f.get("columns") or [] if c.get("option")}
    return names | set(form.get("lists") or [])


def menu(user):
    """The Create button: only the types this person may make on the website (the app shows only `available`)."""
    return [{"key": f["key"], "name": f["name"], "about": f["about"]} for f in TYPES.values() if may(user, f)]


def shows(f, values):
    rules = f.get("when") or []
    for rule in rules if isinstance(rules, list) else [rules]:
        value = values.get(rule["field"])
        if ("in" in rule and value not in rule["in"]) or ("not_in" in rule and value in rule["not_in"]):
            return False
    return True


def blank(value):
    return value is None or (isinstance(value, str) and not value.strip()) or value == []


DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def wrong_kind(f, value):
    """The box holds the right kind of value (the website form's own inputs never send anything else)."""
    kind, label = f["kind"], f["label"]
    if blank(value):
        return None
    if kind in ("money", "number"):
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0 or (kind == "money" and round(value, 2) != value):
            return f"{label}: sahi number likhiye" + (" (rupees, 2 decimal tak)" if kind == "money" else "")
    elif kind == "date":
        if not isinstance(value, str) or not DATE.match(value):
            return f"{label}: tareekh YYYY-MM-DD me"
    elif kind == "choice":
        if value not in [c["id"] for c in f.get("choices") or []]:
            return f"{label}: diye gaye me se chuniye"
    elif kind in ("list", "option") and (f.get("most") or 1) > 1:
        if not isinstance(value, list) or len(value) > f["most"] or not all(isinstance(x, str) for x in value):
            return f"{label}: {f['most']} tak id ki list"
    elif kind in ("text", "list", "option"):
        if not isinstance(value, str) or len(value) > 500:
            return f"{label}: 500 akshar tak likhiye"
    elif kind == "flag" and not isinstance(value, bool):
        return f"{label}: haan / na"
    elif kind == "lines":
        if not isinstance(value, list) or len(value) > f["most"] or not all(isinstance(x, dict) for x in value):
            return f"{label}: {f['most']} tak lines, har line {{box: value}}"
        columns = {c["key"]: c for c in f["columns"]}
        for i, row in enumerate(value):
            unknown = sorted(set(row) - set(columns))
            wrong = [w for w in (wrong_kind(columns[k], x) for k, x in row.items() if k in columns) if w]
            if unknown or wrong:
                return f"Line {i + 1}: " + (wrong[0] if wrong else f"unknown box {', '.join(unknown)}")
            row.update({k: c["default"] for k, c in columns.items() if c["default"] is not None and k not in row})
            missing = [c["label"] for c in f["columns"] if c["required"] and blank(row.get(c["key"]))]
            if missing:
                return f"Line {i + 1}: {missing[0]} bhariye"
    return None


def required_missing(form, values):
    """The boxes marked * that are empty, in the form's own order and words."""
    return [f"{f['label']} bhariye" for f in form["fields"] if f["required"] and shows(f, values) and blank(values.get(f["key"]))]


async def prepare(reader, user, form, values):
    if not isinstance(values, dict):
        raise HTTPException(400, "values: the form's boxes as {key: value}")
    known = {f["key"] for f in form["fields"]}
    unknown = sorted(set(values) - known)
    if unknown:
        raise HTTPException(400, f"Unknown box for this form: {', '.join(unknown)}")
    boxes = {f["key"]: f for f in form["fields"]}
    values = {**{f["key"]: today().isoformat() if f["default"] == "today" else f["default"] for f in form["fields"] if f["default"] is not None}, **values}
    values = {k: v for k, v in values.items() if shows(boxes[k], values)}   # a hidden box is never sent
    errors = [e for e in (wrong_kind(boxes[k], v) for k, v in values.items()) if e] or required_missing(form, values) or form["check"](values)
    if errors:
        return None, errors, values
    try:
        body = await form["build"](reader, user, values)   # Owner 2026-12-16: an entry day before the window is refused here too (Jaanch = Save)
        return body, old_day(user, form["path"], body), values
    except Refuse as refused:
        return None, [str(refused)], values


def wrapped(app, path):
    """True only when the website's own save path runs inside the save journal: a Jaanch there is always undone."""
    return any(isinstance(r, APIRoute) and r.path == path and "POST" in r.methods and getattr(r, "business_journal_installed", False) for r in app.routes)


async def jaanch(reader, user, key, values, raw=False):
    """The website's own figures and refusals for this entry, without saving it."""
    form = find(user, key)
    try:
        body, errors, values = await prepare(reader, user, form, values)
    except Warn as warned:
        return warned.answer
    if errors:
        return {"ok": False, "errors": errors, "preview": []}
    if await checks_only(user["company_id"]):   # the Owner's switch: no trial save at all; the website's own checks run at Save
        return {"ok": True, "errors": [], "warnings": [], "preview": [], "mode": "checks_only",
                "note": "Sirf form ki jaanch hui. Website ke figure aur warning Save par aayenge."}
    if not wrapped(reader.app, form["path"]):
        raise HTTPException(503, "Jaanch is not available for this entry type")
    token = secrets.token_urlsafe(24)
    dry_runs.add(token)
    try:
        response = await reader.write("POST", form["path"], body, dry=token)
    finally:
        dry_runs.discard(token)
    if response.status_code != 200:
        return refusal(response)
    answer = response.json()
    if not answer.get("dry_run"):   # never happens (wrapped() above); if it ever did, the entry was saved: say so, never hide it
        raise HTTPException(500, "Jaanch saved the entry instead of only checking it. Open the website and look at the newest entry.")
    saved = answer["saved"]
    result = answer["result"] if isinstance(answer["result"], dict) else {}
    out = {"ok": True, "errors": [], "warnings": (form.get("warnings") or (lambda r: r.get("warnings")))(result) or [],
           "preview": form["preview"](saved, values), "mode": "trial"}
    if raw:   # for the milaan proof only: what the website's save would write
        out["saved"] = saved
    return out


WARNINGS = ("duplicate_company_challan_no", "bill_challan_warnings")


def refusal(response):
    if response.status_code in (401, 423) or response.status_code >= 500:
        fail(response)
    if response.status_code == 403:
        raise HTTPException(403, reason(response))
    try:
        detail = response.json().get("detail")
    except ValueError:
        detail = None
    if response.status_code == 409 and isinstance(detail, dict) and detail.get("code") in WARNINGS:
        # the website's "same number already there" warning: the person may look and then tick confirm_duplicate
        return {"ok": False, "errors": [], "preview": [], "warning": {"code": detail["code"], "message": detail.get("message"),
                "matches": detail.get("matches") or [], "confirm_box": "confirm_duplicate"}}
    return {"ok": False, "errors": [reason(response)], "preview": []}


async def save(reader, user, key, values, save_key):
    """Saves once through the website's own path. The same save key again returns the same entry (never a second one)."""
    form = find(user, key)
    if not save_key or not KEY.match(save_key):
        raise HTTPException(400, "Idempotency-Key header: one new key per filled form (8-100 letters / digits), sent again unchanged on a retry")
    command, sent = command_of(user, form, f"app:{key}:{save_key}"), digest(values)
    done = await replay(user, command, sent)
    if done == DIFFERENT:
        return {"ok": False, "errors": [DIFFERENT]}   # the same answer the website's own check gives
    if done:
        return answer(form, key, done)
    try:
        body, errors, values = await prepare(reader, user, form, values)
    except Warn as warned:
        return {k: v for k, v in warned.answer.items() if k != "preview"}
    if errors:
        return {"ok": False, "errors": errors}
    response = await reader.write("POST", form["path"], body, key=f"app:{key}:{save_key}", app_values=sent)
    if response.status_code != 200:
        out = refusal(response)
        out.pop("preview", None)
        return out
    # the fingerprint is already kept with the command (same step); this only fills a save whose command was made without it
    await raw_db().business_commands.update_one({"_id": command, "company_id": user["company_id"], "state": "succeeded", "app_values": {"$exists": False}},
                                                {"$set": {"app_values": sent}})
    return answer(form, key, response.json())


def answer(form, key, result):
    entry_id, number = form["entry"](result)
    return {"ok": True, "entry": {"type": key, "id": entry_id, "number": number, "module": form["module"], "checking": "unchecked"},
            "message": f"Entry ban gayi, Checking me gayi: {number}"}


DIFFERENT = "This save key was already used for different values"


def raw_db():
    from deps import raw_db as db
    return db


def command_of(user, form, app_key):
    """The website's own command id for this save (business_commands.service: company, person, method, path, key)."""
    return hashlib.sha256(f"{user['company_id']}:{user['id']}:POST:{form['path']}:{app_key}".encode()).hexdigest()


def digest(values):
    return hashlib.sha256(json.dumps(values, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()


async def replay(user, command, sent):
    """R-BUG-354: a save key the website already answered for these same app values gives that same entry before the body is built again,
    so a supplier, item or site renamed since never turns the retry into "different values". Other values with that key: 409, as before.
    A save still running: 423 (send the same key again)."""
    prior = await raw_db().business_commands.find_one({"_id": command, "company_id": user["company_id"]},
                                                      {"_id": 0, "state": 1, "result": 1, "app_values": 1})
    if not prior or prior.get("state") == "rolled_back" or (prior.get("state") == "succeeded" and not prior.get("app_values")):
        return None   # a new key, an undone save, or a save made before this rule (the website's own check decides)
    if prior.get("state") != "succeeded":
        raise HTTPException(423, "This save is still pending or requires recovery; do not create a duplicate", headers={"Retry-After": "2"})
    return DIFFERENT if prior["app_values"] != sent else prior["result"]


def doc(saved, collection, new=True):
    """The document this save writes into a collection (new = made by this save)."""
    return next((s["after"] for s in saved if s["collection"] == collection and (s["before"] is None) == new and s["after"]), None)


def line(label, value, kind="money2"):
    return {"label": label, "value": value, "kind": kind}
