"""Client Monthly Summary (owner rule 2026-12-11): one month of the client's own sites on one page, ready to share on WhatsApp.
Made only from the client's own Current Status for that month (same pipeline, same site-limited reader, same client shape, same guard):
it reads, adds and works out nothing of its own. Shown only when Current Status is ticked for the client; nothing is stored."""
import io
import re
from datetime import date, datetime

from fastapi import HTTPException
from PIL import Image, ImageDraw, ImageFont

from deps import raw_db
from universal_book.blocks import fmt
from universal_book.pdf import FONTS

from . import views
from .pack import IST, month_words
from .store import clients

REPORT = "current-status"
TABLE = "All cards side by side"
TILES = ("Recognised Income", "Total Expense", "Current Status")
COLUMNS = (("total_expense", "Kharcha"), ("gross_received", "Aaya (gross)"), ("status_value", "Status"))
MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
MONTHS_BACK, MOST_SITES = 24, 40
WIDTH, PAD, ROW = 1080, 48, 58
INK, MUTED, LINE, SOFT, BRAND, ROSE, NAVY = "#0f172a", "#64748b", "#e2e8f0", "#f8fafc", "#0f766e", "#be123c", "#0f172a"


def months(today: date) -> list[dict]:
    """The months a client may pick: this month (till today) and the 23 before it, newest first."""
    out, y, m = [], today.year, today.month
    for _ in range(MONTHS_BACK):
        out.append({"id": f"{y}-{m:02d}", "words": month_words(f"{y}-{m:02d}")})
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    return out


def period(month: str | None, today: date) -> tuple[str, str, str]:
    """Month → (month, first day, last day; this month ends today). Empty = last month."""
    choices = [m["id"] for m in months(today)]
    month = month or choices[1]
    if not MONTH.match(month) or month not in choices:
        raise HTTPException(400, f"Mahina YYYY-MM me, pichhle {MONTHS_BACK} mahine me se")
    first = date.fromisoformat(f"{month}-01")
    nxt = date(first.year + first.month // 12, first.month % 12 + 1, 1)
    return month, first.isoformat(), min(today, date.fromordinal(nxt.toordinal() - 1)).isoformat()


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "client"


def rupee(value: float | None) -> str:
    text = fmt(value or 0, "rupee")
    return "−₹" + text[1:] if text.startswith("−") else "₹" + text


async def summary(request: object, user: dict, month: str | None) -> dict:
    """The month's page: the Current Status tiles, one line per site, the total line, and a short text for WhatsApp."""
    if REPORT not in views.who(user)["ticks"]:
        raise HTTPException(404, "Mahine ka saar abhi uplabdh nahi.")
    today = datetime.now(IST).date()
    month, start, end = period(month, today)
    page = await views.read(request, user, REPORT, {"date_from": start, "date_to": end})
    blocks = [b for b in page.get("blocks") or [] if b]
    tiles = next((b["items"] for b in blocks if b.get("type") == "tiles"), [])
    table = next((b for b in blocks if b.get("type") == "table" and b.get("title") == TABLE), {"rows": []})
    lines = [{"name": r.get("card") or "", **{k: r.get(k) for k, _ in COLUMNS}} for r in table["rows"]]
    total, sites = (lines[0], lines[1:]) if lines and lines[0]["name"].startswith("Grand Total") else (None, lines)
    client = await clients.find_one({"company_id": user["company_id"], "id": views.who(user)["client_id"]}, {"_id": 0, "name": 1, "portal_name": 1})
    company = await raw_db.companies.find_one({"id": user["company_id"]}, {"_id": 0, "name": 1})
    out = {"month": month, "month_words": month_words(month), "from": start, "to": end, "months": months(today),
           "portal_name": (client or {}).get("portal_name") or (client or {}).get("name") or "", "prepared_by": (company or {}).get("name") or "",
           "tiles": [{"label": t["label"], "value": t.get("value")} for t in tiles if t.get("label") in TILES],
           "columns": [{"key": k, "label": label} for k, label in COLUMNS], "sites": sites, "total": total,
           "made_at": datetime.now(IST).strftime("%d %b %Y, %I:%M %p")}
    return {**out, "text": share_text(out)}


def share_text(s: dict) -> str:
    """The WhatsApp message: the same figures as the page, plain text."""
    head = [f"*{s['portal_name']}* · Mahine ka saar · {s['month_words']}", " · ".join(f"{t['label']}: {rupee(t['value'])}" for t in s["tiles"])]
    rows = [f"• {r['name']}: " + " · ".join(f"{label} {rupee(r.get(k))}" for k, label in COLUMNS) for r in s["sites"][:MOST_SITES]]
    more = [f"… aur {len(s['sites']) - MOST_SITES} sites portal me"] if len(s["sites"]) > MOST_SITES else []
    return "\n".join([*head, "", *rows, *more, "", f"Prepared by {s['prepared_by']} · SitePe · sirf aapki sites · read only"])


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / ("FreeSansBold.ttf" if bold else "FreeSans.ttf")), size)


def fit(draw: ImageDraw.ImageDraw, text: str, face: ImageFont.FreeTypeFont, room: int) -> str:
    while text and draw.textlength(text, font=face) > room:
        text = text[:-2] + "…"
    return text


def image(s: dict) -> bytes:
    """The page as one phone-size PNG (1080 px wide): heading, the three tiles, one line per site, the total line."""
    sites = s["sites"][:MOST_SITES]
    height = 300 + 170 + ROW * (len(sites) + 2 + (len(s["sites"]) > MOST_SITES)) + 110
    img = Image.new("RGB", (WIDTH, height), "white")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, WIDTH, 250), fill=NAVY)
    d.text((PAD, 46), fit(d, s["portal_name"], font(46, True), WIDTH - 2 * PAD), font=font(46, True), fill="white")
    d.text((PAD, 116), f"Mahine ka saar · {s['month_words']}", font=font(32, True), fill="#a7f3d0")
    days = " se ".join(date.fromisoformat(x).strftime("%d %b %Y") for x in (s["from"], s["to"]))
    d.text((PAD, 170), fit(d, f"Prepared by {s['prepared_by']} · {days}", font(24), WIDTH - 2 * PAD), font=font(24), fill="#cbd5e1")
    box = (WIDTH - 2 * PAD - 2 * 20) // 3
    for i, t in enumerate(s["tiles"][:3]):
        x = PAD + i * (box + 20)
        d.rounded_rectangle((x, 290, x + box, 430), radius=18, fill=SOFT, outline=LINE, width=2)
        d.text((x + 20, 308), t["label"], font=font(22, True), fill=MUTED)
        tone = ROSE if (t["value"] or 0) < 0 and t["label"] == "Current Status" else INK
        d.text((x + 20, 352), fit(d, rupee(t["value"]), font(34, True), box - 40), font=font(34, True), fill=tone)
    table(d, s, sites, 470)
    d.text((PAD, height - 70), f"Sirf aapki sites · read only · {s['made_at']} · SitePe", font=font(22), fill=MUTED)
    out = io.BytesIO()
    img.save(out, "PNG", optimize=True)
    return out.getvalue()


def table(d: ImageDraw.ImageDraw, s: dict, sites: list, top: int) -> None:
    cols = [WIDTH - PAD - 3 * 230 + i * 230 for i in range(3)]   # right edges of the 3 figure columns: 230 px each
    name_room = cols[0] - PAD - 20
    d.rectangle((PAD, top, WIDTH - PAD, top + ROW), fill=SOFT)
    d.text((PAD + 14, top + 16), "Site", font=font(22, True), fill=MUTED)
    for (_, label), x in zip(COLUMNS, cols, strict=True):
        d.text((x + 230 - 14, top + 16), label, font=font(22, True), fill=MUTED, anchor="ra")
    lines = [(r, False) for r in sites] + ([(s["total"], True)] if s["total"] else [])
    if len(s["sites"]) > MOST_SITES:
        lines.insert(len(sites), ({"name": f"… aur {len(s['sites']) - MOST_SITES} sites portal me"}, False))
    for n, (r, bold) in enumerate(lines, start=1):
        y = top + n * ROW
        d.line((PAD, y, WIDTH - PAD, y), fill=LINE, width=2)
        if bold:
            d.rectangle((PAD, y, WIDTH - PAD, y + ROW), fill="#ecfdf5")
        name = "Kul · " + str(len(s["sites"])) + " sites" if bold else r["name"]
        d.text((PAD + 14, y + 16), fit(d, name, font(24, bold), name_room), font=font(24, bold), fill=INK)
        for (key, _), x in zip(COLUMNS, cols, strict=True):
            if key in r:
                tone = INK if key != "status_value" or not r[key] else (ROSE if r[key] < 0 else BRAND)
                d.text((x + 230 - 14, y + 16), rupee(r[key]), font=font(24, bold), fill=tone, anchor="ra")
