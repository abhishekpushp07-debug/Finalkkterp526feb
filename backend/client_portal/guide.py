"""Guide zip for the client's booking-website agent (Settings → Client Portal → Download guide): one button and one small server step."""
import io
import json
import zipfile

from . import ready
from .door import base_url

README = """# SitePe Client Portal — guide for the booking website's agent

SitePe shows this client's own construction sites (live, read only) on SitePe's own light page. Your website builds only:

1. **One small server step** that asks SitePe for a one-time open link (the secret key stays on your server).
2. **One "Site Reports" button** that opens that link in a frame (or a new tab if a frame is not possible).

Do not build report screens. Do not copy SitePe data into your database. Your website decides who sees the button.

Files: `01-STEPS.md` (exact steps), `02-ERRORS.md` (every answer and what to do), `03-TEST.md` (how to test), `04-REPORTS.md` + `reports.json`
(every report id, for your admin's role-wise access), `server_fastapi.py`, `server_node.js`.
Short version with pictures: folder `docs/sitepe-client-portal-guide/` in SitePe's GitHub copy.

SitePe address for this guide: **{base}** (the SitePe owner confirms the Live address; a key works only on the SitePe address it was made on).
"""

STEPS = """# 01 — Steps

## 1. Keep the key on the server
- The SitePe owner gives you a key that starts with `spk_`. Save it as a server secret named `SITEPE_CLIENT_KEY`.
- Save the SitePe address as `SITEPE_BASE_URL`: `{base}` (the address this guide was made on; the SitePe owner confirms the Live one).
- Never send the key to the browser, never log it, never put it in frontend code.

## 2. Server step (your backend): `POST /api/site-reports/open` (your own route, signed-in staff only)
Call SitePe from your server:

```
POST {{SITEPE_BASE_URL}}/api/client-portal/v1/open-link
Header: X-SitePe-Key: {{SITEPE_CLIENT_KEY}}
Header: Content-Type: application/json
Body:   {{"staff_name": "<name of your signed-in staff member>", "role": "<their role, e.g. Accountant>", "reports": ["current-status", "site-cost"]}}
```

Answer (200): `{{"url": "https://.../api/client-portal/app?c=...", "expires_in": 300, "one_time": true}}`
- The link opens **once**, within **5 minutes**. Ask for a new one on every button press. Do not store it.
- `staff_name` is optional; SitePe writes it in its access log exactly as you send it (max 80 characters).
- **Role-wise reports**: your admin decides which reports each role sees (list of ids in `04-REPORTS.md`, or live from
  `GET {{SITEPE_BASE_URL}}/api/client-portal/v1/reports-catalog` with the same `X-SitePe-Key` header, server only).
  Send that person's ids in `reports` and their role name in `role` (shown in SitePe's access log, max 60 characters).
  SitePe shows only those reports, and only the ones the SitePe owner has turned On for you. No `reports` = every report that is On
  (and the Universal Book); an empty list `[]` = nothing (the link is refused).
  The person's monthly pack shows in the portal only when every report in it is one of their own; the monthly Universal Book only when
  their list has `universal-book`.

## 3. The button (your frontend)
- Label: **Site Reports**.
- On press: call your own server route, get `url`, then open it in an `<iframe src=url>` that fills the page
  (`width:100%; height:100vh; border:0`). If your page cannot hold a frame, use `window.open(url, "_blank")`.
- The frame works only on the website address the SitePe owner wrote in Settings → Client Portal (https only).
  On any other address the browser refuses the frame: then open in a new tab.
- Inside the page: refresh keeps the session in that tab. The session ends after 60 minutes without use or after 12 hours.
"""

ERRORS = """# 02 — Answers from SitePe and what to do

| Status | detail (exact) | Meaning | What your website does |
|---|---|---|---|
| 200 | — | Link made | Open `url` (frame or new tab) |
| 401 | Key sahi nahi hai, ya band ho chuki hai | Wrong key, or the owner revoked / rotated it (old key works 24 h after a rotate) | Tell the staff: "Site Reports abhi band hai"; ask the SitePe owner for the new key |
| 403 | Portal abhi band hai. | The owner turned the portal Off (company or this client) or the client company is inactive | Show "Portal abhi band hai" |
| 403 | Abhi aapki koi site nahi. | No site is tagged to this client yet | Show the same line |
| 400 | reports: report ID ki list bhejiye (guide: 04-REPORTS.md) | `reports` is not a list of text ids | Send a list like `["current-status"]` |
| 400 | Yeh report ID SitePe me nahi: ... | An id that is not in `04-REPORTS.md` | Fix the id in your role setup |
| 403 | Is person ki koi report abhi On nahi. | None of the person's reports is On for this client | Tell your admin / the SitePe owner |
| 429 | Thoda ruk kar kholiye. | More than 30 links in a minute from this key | Wait 60 seconds (`Retry-After`) |
| 5xx | — | SitePe could not answer | Try again later |

Inside the SitePe page the client may see: "Session khatam. Apni website se dobara kholiye." (press the button again),
"Yeh report abhi uplabdh nahi." (the owner paused or removed it), "Thoda ruk kar kholiye." (60 reports a minute), "Yeh page abhi nahi khul sakta."
"""

TEST = """# 03 — Test

1. With the Preview key: `curl -X POST "{base}/api/client-portal/v1/open-link" -H "X-SitePe-Key: $SITEPE_CLIENT_KEY" -H "Content-Type: application/json" -d '{{"staff_name":"Test"}}'`
   → 200 with `url`.
2. Open `url` in a browser: the client's portal name, "Read only" and "Live: abhi ka data" are at the top; only the client's sites show.
3. Open the same `url` again → "Link purana ho gaya ya pehle khul chuka" (one-time). Good.
4. A wrong key → 401. Ask the SitePe owner to press Revoke → the next press shows "Portal abhi band hai" / 401.
5. Put the button on your page and press it as a signed-in staff member: the page opens in the frame.
"""

FASTAPI = '''import os

import httpx
from fastapi import APIRouter, Depends, HTTPException

router = APIRouter()


@router.post("/api/site-reports/open")
async def site_reports_open(user=Depends(current_staff_user)):   # your own sign-in check
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.post(f"{os.environ['SITEPE_BASE_URL']}/api/client-portal/v1/open-link",
                              headers={"X-SitePe-Key": os.environ["SITEPE_CLIENT_KEY"]}, json={"staff_name": user.name, "role": user.role, "reports": user.site_reports})   # your own role setup
    if r.status_code != 200:
        raise HTTPException(r.status_code, r.json().get("detail", "Site Reports abhi nahi khul sakti"))
    return {"url": r.json()["url"]}
'''

NODE = '''// Express: your own signed-in route
app.post("/api/site-reports/open", requireStaff, async (req, res) => {
  const r = await fetch(`${process.env.SITEPE_BASE_URL}/api/client-portal/v1/open-link`, {
    method: "POST",
    headers: { "X-SitePe-Key": process.env.SITEPE_CLIENT_KEY, "Content-Type": "application/json" },
    body: JSON.stringify({ staff_name: req.user.name, role: req.user.role, reports: req.user.siteReports }),   // your own role setup
  });
  const body = await r.json();
  if (!r.ok) return res.status(r.status).json({ detail: body.detail || "Site Reports abhi nahi khul sakti" });
  res.json({ url: body.url });
});
'''


def reports_md():
    """04-REPORTS.md: the complete report setup for the client's admin (owner rule 2026-12-03: their admin puts role access on these)."""
    rows = ready.catalog()
    lines = ["# 04 — Every SitePe report (for your admin's role-wise access)", "",
             f"{len(rows) - 1} reports and the monthly Universal Book. Send a person's ids in `reports` (see 01-STEPS.md); the pages inside a report open",
             "with it. No `reports` = everything the SitePe owner turned On; an empty list = nothing.", "",
             "| # | id | Report | Group | What it shows | Pages inside |", "|---|---|---|---|---|---|"]
    lines += [f"| {i} | `{r['id']}` | {r['name']} | {r['group']} | {r['about']} | {', '.join(r['inside']) or '—'} |" for i, r in enumerate(rows, 1)]
    lines += ["", "## Role examples (a starting point; your admin decides)", ""]
    names = {r["id"]: r["name"] for r in rows}
    for role, ids in ready.ROLE_EXAMPLES.items():
        lines.append(f"- **{role}**: " + ("every report (send no `reports`)" if ids == "all" else ", ".join(f"{names[i]} (`{i}`)" for i in ids)))
    return "\n".join(lines) + "\n"


def files(base):
    """name -> text of every guide file in the zip."""
    out = {name: text.format(base=base) for name, text in (("README.md", README), ("01-STEPS.md", STEPS), ("02-ERRORS.md", ERRORS), ("03-TEST.md", TEST))}
    out["04-REPORTS.md"] = reports_md()
    out["reports.json"] = json.dumps({"reports": ready.catalog(), "role_examples": ready.ROLE_EXAMPLES}, indent=1, ensure_ascii=False)
    out["server_fastapi.py"], out["server_node.js"] = FASTAPI, NODE
    return out


def make_zip(request):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in files(base_url(request)).items():
            z.writestr(f"sitepe-client-portal/{name}", text)
    return out.getvalue()
