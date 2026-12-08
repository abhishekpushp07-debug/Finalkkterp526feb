"""Owner mails (Emergent managed email): Monday team report, weekly backup mail, backup-failed alert.
Every body is a fixed server-side template; the recipient is the company's saved alert email; no attachments, only a link to the app."""
import ipaddress
import logging
import os
import re
from datetime import datetime, timedelta, timezone
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlparse

import httpx
from pymongo.errors import DuplicateKeyError

import slow_reads
from deps import raw_db

logger = logging.getLogger(__name__)
EMAIL_BASE_URL = "https://integrations.emergentagent.com"
IST = timezone(timedelta(hours=5, minutes=30))
PAUSED = {"insufficient_credits": "Emergent credits kam hain, isliye mail ruki hai. Profile → Universal Key me balance jodiye.",
          "integration_disabled": "Email integration Emergent me band hai. Integrations me jaakar chalu kijiye.",
          "daily_limit_reached": "Aaj ki Universal Key limit poori ho gayi. Kal mail apne aap chalu ho jayegi."}

_SHORTENERS = ("bit.ly", "tinyurl.com", "t.co", "is.gd", "cutt.ly", "goo.gl", "rebrand.ly")
_CRED_ASK = ("reply with your password", "reply with the code", "send your password", "cvv",
             "send us your password", "enter your password below", "confirm your card number",
             "your full card number", "seed phrase", "recovery phrase", "verify your card",
             "social security number", "confirm your bank details")
_HOSTISH = re.compile(r"\b(?:https?://)?((?:[a-z0-9-]+\.)+[a-z]{2,})", re.I)


class MailError(Exception):
    pass


def _host_ok(host: str) -> bool:
    if not host or "xn--" in host:
        return False
    try:
        ipaddress.ip_address(host)
        return False
    except ValueError:
        pass
    return not any(host == s or host.endswith("." + s) for s in _SHORTENERS)


def _same_site(shown: str, real: str) -> bool:
    return shown == real or real.endswith("." + shown) or shown.endswith("." + real)


class _EmailScan(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.urls, self.anchors = set(), [], []
        self._href, self._text = None, []

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag.lower())
        self.urls += [v for k, v in attrs if k.lower() in ("href", "src") and v]
        if tag.lower() == "a":
            self._href = dict((k.lower(), v) for k, v in attrs).get("href")
            self._text = []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._href is not None:
            self.anchors.append((self._href, "".join(self._text)))
            self._href, self._text = None, []


def _assert_safe_email(subject: str, html: str) -> None:
    """Structural guardrail gate (no forms, clean https links, honest anchor text). Never weaken or skip it."""
    scan = _EmailScan()
    scan.feed(html)
    if scan.tags & {"form", "input", "textarea", "select"}:
        raise ValueError("No forms or input fields in email (G2)")
    body = f"{subject}\n{html}".lower()
    for p in _CRED_ASK:
        if p in body:
            raise ValueError(f"Email asks the recipient for credentials: {p!r} (G2)")
    for url in scan.urls:
        low = url.strip().lower()
        if low.startswith(("mailto:", "tel:", "cid:", "#")):
            continue
        if not low.startswith("https://"):
            raise ValueError(f"Email links/assets must be absolute https: {url!r} (G3)")
        host = urlparse(low).hostname or ""
        if not _host_ok(host) or urlparse(low).username is not None:
            raise ValueError(f"Shortened, numeric-host or credential-bearing URL: {url!r} (G3)")
    for href, text in scan.anchors:
        real = urlparse(href.strip().lower()).hostname or ""
        if not real:
            continue
        for m in _HOSTISH.finditer(text):
            if not _same_site(m.group(1).lower(), real):
                raise ValueError(f"Anchor text {m.group(1)!r} ≠ real link host {real!r} (G3)")


def brand():
    return os.environ["EMAIL_FROM_NAME"]


async def send_email(*, to: str, subject: str, html: str) -> str | None:
    _assert_safe_email(subject, html)
    payload = {"to": [to], "subject": subject, "html": html, "from_name": brand()}
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(f"{EMAIL_BASE_URL}/api/v1/email/send", headers={"X-Email-Key": os.environ["EMERGENT_EMAIL_KEY"]}, json=payload)
        resp.raise_for_status()
        return resp.json().get("id")
    except httpx.HTTPStatusError as e:
        try:
            code = e.response.json().get("code", "")
        except ValueError:
            code = ""
        if code in PAUSED:
            logger.warning("Email paused: %s (%s)", code, e.response.status_code)
            raise MailError(PAUSED[code]) from None
        logger.error("Email send failed: %s %s", e.response.status_code, e.response.text[:300])
        raise MailError("Mail bhejne me dikkat aayi. Thodi der baad dobara koshish hogi.") from None
    except (httpx.HTTPError, KeyError) as e:
        logger.error("Email send error: %s", type(e).__name__)
        raise MailError("Mail service tak pahunch nahi hui.") from None


async def deliver(company_id, kind, key, to, subject, html):
    """One mail, once: the log row is the claim, so a cron delivered twice never mails twice. A failed mail may be tried again."""
    log_id, stamp = f"{kind}:{company_id}:{key}", datetime.now(timezone.utc).isoformat()
    import emergency_lock
    if await emergency_lock.is_locked(company_id):   # Emergency Lock: no mail, summary or alert leaves a closed company
        return None
    try:
        await raw_db.owner_mail_log.insert_one({"_id": log_id, "company_id": company_id, "kind": kind, "key": key, "to": to, "subject": subject,
                                                "status": "sending", "at": stamp})
    except DuplicateKeyError:
        if not await raw_db.owner_mail_log.find_one_and_update({"_id": log_id, "status": "failed"}, {"$set": {"status": "sending", "at": stamp, "to": to}}):
            return None
    try:
        mail_id = await send_email(to=to, subject=subject, html=html)
        result = {"status": "sent", "mail_id": mail_id, "error": None}
    except (MailError, ValueError) as error:
        result = {"status": "failed", "error": str(error)}
    await raw_db.owner_mail_log.update_one({"_id": log_id}, {"$set": result})
    return result


# ---------- templates ----------
TD = 'style="padding:8px 10px;border-bottom:1px solid #e2e8f0;font-size:13px"'
TH = 'style="padding:8px 10px;text-align:left;font-size:11px;letter-spacing:.5px;text-transform:uppercase;color:#0f766e;background:#f0fdfa"'


def shell(company, title, lead, body, link=None, link_text=""):
    button = (f'<p style="margin:24px 0 0"><a href="{escape(link, quote=True)}" style="display:inline-block;background:#0f766e;color:#ffffff;'
              f'text-decoration:none;font-weight:700;padding:12px 22px;border-radius:999px">{escape(link_text)}</a></p>') if link else ""
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f1f5f9;padding:24px 0"><tr><td align="center">'
            f'<table role="presentation" width="640" cellpadding="0" cellspacing="0" style="max-width:640px;width:100%;background:#ffffff;border-radius:16px;'
            f'font-family:Arial,Helvetica,sans-serif;color:#0f172a">'
            f'<tr><td style="background:#0f172a;border-radius:16px 16px 0 0;padding:20px 28px"><p style="margin:0;font-size:12px;letter-spacing:1px;color:#5eead4;'
            f'font-weight:700">{escape(brand())} · {escape(company)}</p><p style="margin:6px 0 0;font-size:22px;font-weight:800;color:#ffffff">{escape(title)}</p></td></tr>'
            f'<tr><td style="padding:24px 28px"><p style="margin:0 0 16px;font-size:15px;line-height:1.5">{lead}</p>{body}{button}</td></tr>'
            f'<tr><td style="padding:16px 28px 24px;font-size:12px;color:#64748b;border-top:1px solid #e2e8f0">Yeh mail {escape(brand())} ne apne aap bheji hai. '
            f'Hum email par kabhi password ya OTP nahi maangte.</td></tr></table></td></tr></table>')


def table(heads, rows):
    head = "".join(f"<th {TH}>{escape(h)}</th>" for h in heads)
    body = "".join("<tr>" + "".join(f"<td {TD}>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:1px solid #e2e8f0;border-radius:12px"><tr>{head}</tr>{body}</table>'


def hours(seconds):
    minutes = int((seconds or 0) // 60)
    return f"{minutes // 60}h {minutes % 60:02d}m"


def size(n):
    n = float(n or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def nice(day):
    return datetime.fromisoformat(day).strftime("%d %b %Y")


def page(settings, path):
    base = settings.get("app_url")
    return f"{base}{path}" if base else None


def red(text):
    return f'<b style="color:#b91c1c">{text}</b>'


async def company_name(company_id):
    return (await raw_db.companies.find_one({"id": company_id}, {"_id": 0, "name": 1}) or {}).get("name") or "Company"


async def team_mail(settings, start, end, today):
    from routers.employee_score import team_scores
    cid = settings["company_id"]
    rows = await team_scores(cid, start, end, today)
    if not rows:
        return None
    rows.sort(key=lambda r: (r["score"] is None, r["score"] or 0, r["name"].lower()))   # jinhe dhyan chahiye woh sabse upar
    facts = [r["facts"] for r in rows]
    alert_days, found = sum(f["short_days"] + f["absent_days"] for f in facts), sum(f["errors_found"] for f in facts)
    changed = sum(f["checked_changes"] for f in facts)
    lead = (f"Pichhle hafte ({nice(start.isoformat())} se {nice(end.isoformat())}) <b>{len(rows)} employees</b> ki report. "
            f"Laal din: {red(alert_days) if alert_days else '0'} · Checking me pakdi galtiyan: {red(found) if found else '0'} · "
            f"Checked entry badli: {red(changed) if changed else '0'}.")
    body = table(["Employee", "Haziri", "Kul samay", "Avg / din", "Laal din", "Entries", "Galti (mili / sudhari)", "Score"], [[
        f"<b>{escape(r['name'])}</b><br><span style=\"color:#64748b;font-size:11px\">{escape(r['designation'] or 'Employee')}</span>",
        f"{f['present_days']} / {f['working_days']}", hours(f["total_seconds"]), hours(f["avg_seconds"]),
        red(f["short_days"] + f["absent_days"]) if f["short_days"] + f["absent_days"] else "0", str(f["entries_made"] + f["entries_changed"]),
        f"{f['errors_found']} / {f['errors_fixed']}",
        "—" if r["score"] is None else (red(r["score"]) if r["score"] < 50 else f"<b>{r['score']}</b>")] for r, f in zip(rows, facts)])
    body += await slow_reads.week_line(raw_db, cid, start)
    html = shell(await company_name(cid), "Monday team report", lead, body, page(settings, "/employee-tracking"), "Employee Tracking kholiye")
    return await deliver(cid, "team_report", start.isoformat(), settings["email"], f"Team report: {nice(start.isoformat())} se {nice(end.isoformat())}", html)


NIGHT = {"ready": "Sahi bana", "partial": red("Adhura bana"), "failed": red("Fail hua"), None: red("Nahi bana")}


async def night_status(company_id, day):
    """(status, record) of one night's automatic backup: ready beats partial beats failed; None = no backup that night."""
    records = await raw_db.backup_records.find({"company_id": company_id, "kind": "daily", "day": day}).sort("created_at", -1).to_list(20)
    for status in ("ready", "partial", "failed"):
        hit = next((r for r in records if r.get("status") == status), None)
        if hit:
            return status, hit
    return None, None


async def backup_mail(settings, start, end):
    cid = settings["company_id"]
    rows, good = [], 0
    for offset in range((end - start).days + 1):
        day = (start + timedelta(days=offset)).isoformat()
        status, record = await night_status(cid, day)
        good += status == "ready"
        rows.append([nice(day), NIGHT[status], size(record["size_bytes"]) if record else "—", f"{record['total_records']:,}" if record else "—"])
    nights = len(rows)
    lead = (f"Pichhle {nights} raaton me se <b>{good}</b> raat ka backup sahi bana." if good == nights
            else f"Pichhle {nights} raaton me se sirf {red(good)} raat ka backup sahi bana. Neeche laal wali raatein dekhiye.")
    body = table(["Raat", "Backup", "Size", "Records"], rows) + ('<p style="margin:16px 0 0;font-size:13px;color:#475569">Backup file mail me nahi aati. '
                                                                   'App me Backup &amp; Restore kholkar "Download full data file" dabaiye; har backup 30 din tak rakha jata hai.</p>')
    html = shell(await company_name(cid), "Hafte ka backup", lead, body, page(settings, "/settings/backups"), "Backup aur Restore kholiye")
    return await deliver(cid, "backup_week", start.isoformat(), settings["email"], f"Backup report: {nice(start.isoformat())} se {nice(end.isoformat())}", html)


async def owners(flag):
    return await raw_db.owner_alert_settings.find({"email": {"$nin": [None, ""]}, flag: {"$ne": False}}, {"_id": 0}).to_list(None)


async def run_monday(run_id=None):
    """Monday morning: last week's (Monday to Sunday) team report and backup report to every owner who saved an alert email."""
    today = datetime.now(IST).date()
    end = today - timedelta(days=1)
    start = end - timedelta(days=6)
    for settings in await owners("monday_report"):
        await team_mail(settings, start, end, today)
    for settings in await owners("backup_mail"):
        await backup_mail(settings, start, end)


async def backup_check(day, late=False):
    """Backup failed alert: a night's backup failed or is partial; with late=True also when it was never made."""
    for settings in await owners("backup_mail"):
        cid = settings["company_id"]
        status, record = await night_status(cid, day)
        if status == "ready" or (status is None and not late):
            continue
        company = await raw_db.companies.find_one({"id": cid}, {"_id": 0, "name": 1, "created_at": 1}) or {}
        if status is None and str(company.get("created_at") or "")[:10] >= day:
            continue   # the company did not exist yet that night
        what = {"partial": "adhura bana (sirf ek jagah save hua)", "failed": "fail ho gaya", None: "bana hi nahi"}[status]
        reasons = "".join(f"<li>{escape(str(e))}</li>" for e in (record or {}).get("errors", [])[:5])
        body = ('<p style="margin:0;font-size:14px;line-height:1.5">Aapka data safe hai, lekin us raat ki copy poori nahi hai. App me <b>Backup &amp; Restore</b> '
                'kholkar <b>Back Up Now</b> dabaiye, taaki aaj ki copy ban jaye.</p>' + (f'<ul style="font-size:13px;color:#475569">{reasons}</ul>' if reasons else ""))
        html = shell(company.get("name") or "Company", "Backup me dikkat", f"{nice(day)} ki raat ka automatic backup {red(what)}.", body,
                     page(settings, "/settings/backups"), "Backup aur Restore kholiye")
        await deliver(cid, "backup_failed", day, settings["email"], f"Backup alert: {nice(day)} ka backup {what.split(' (')[0]}", html)


async def book_mail(settings, job):
    """Monthly Universal Report: only a link. Every figure stays inside the app, behind the Owner's sign-in."""
    cid, period = settings["company_id"], job["meta"]["period"]["text"]
    pages = sum(s["pages"] for s in job["sections"])
    lead = f"<b>{escape(period)}</b> ki <b>Universal Report</b> taiyar hai: {len(job['sections'])} chapters" + (f" aur {pages} alag pages." if pages else ".")
    body = ('<p style="margin:0;font-size:14px;line-height:1.5">Is mail me koi figure nahi hai. Poori report app me <b>Universal Report</b> me khulti hai, aur wahin se '
            'PDF ya Excel download hoti hai. Yeh sirf Owner aur Super Admin ke liye hai, aur teen mahine tak rakhi jati hai.</p>')
    html = shell(await company_name(cid), "Monthly Universal Report", lead, body, page(settings, f"/universal-report?book={job['id']}"), "Universal Report kholiye")
    return await deliver(cid, "monthly_book", job["month"], settings["email"], f"Universal Report: {period}", html)


async def test_mail(settings, actor_name):
    cid = settings["company_id"]
    body = ('<p style="margin:0;font-size:14px;line-height:1.5">Is pate par yeh mail aayengi:</p><ul style="font-size:14px;line-height:1.6">'
            '<li>Har Monday subah: team report (har employee ka samay, entries, galtiyan, score)</li>'
            '<li>Har Monday subah: hafte ka backup report</li><li>Jis raat backup fail ho: turant alert</li>'
            '<li>Har mahine ki 1 tareekh: Universal Report ka link</li></ul>')
    html = shell(await company_name(cid), "Test mail", f"{escape(actor_name or 'Owner')} ne yeh test mail bheji hai. Mail sahi pahunch rahi hai.", body,
                 page(settings, "/owner-alerts"), "Owner Alerts kholiye")
    return await deliver(cid, "test", datetime.now(timezone.utc).isoformat(), settings["email"], f"{brand()}: test mail", html)
