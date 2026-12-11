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
(every report id, for your admin's role-wise access), `05-PREVIEW-TO-LIVE.md` (test in Preview, then change only 2 things for Live),
`06-JANUARY-HANDOVER.md` (the SitePe owner's step list for going Live in January),
`server_fastapi.py`, `server_node.js`.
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
    lines += ["", "**Mahine ka saar (one page a month):** comes with `current-status`. A person whose list has Current Status sees it at the top of the",
              "portal: one month of the client's own sites (Kharcha, Aaya, Status per site and the total), as a phone-size image and a short text,",
              "with a **WhatsApp par bhejo** button. Same numbers as Current Status for that month; nothing to build on billpe.com.",
              "", "## Role examples (a starting point; your admin decides)", ""]
    names = {r["id"]: r["name"] for r in rows}
    for role, ids in ready.ROLE_EXAMPLES.items():
        lines.append(f"- **{role}**: " + ("every report (send no `reports`)" if ids == "all" else ", ".join(f"{names[i]} (`{i}`)" for i in ids)))
    return "\n".join(lines) + "\n"


PREVIEW_TO_LIVE = """# 05 — Preview first, then Live (change only 2 things)

This guide was made on: **{base}**

**Who does what**
- **SitePe owner (you):** make the key, download the guide zip, give both to the billpe.com builder.
- **billpe.com builder:** one server route and one "Site Reports" button. Nothing else.

---

## Part A: now, in SitePe Preview (test data)

A test client is already set up in Preview:
- Company: **ST7301** (test company)
- Client: **TEST billpe Preview Client**
- Site: **TEST P13 Photo Site**
- Website: **https://billpe.com**
- All 14 reports are On

### SitePe owner
1. Open SitePe **Preview** and sign in as the ST7301 owner.
2. Go to **Settings → Client Portal**, then the **TEST billpe Preview Client** card.
3. Press **Secret key → Create key**. The key is shown **only once**. Put it straight into billpe.com's **server** secret `SITEPE_CLIENT_KEY`. Never send it on WhatsApp, email or chat.
4. Press **Website guide (.zip)** and give the zip to the builder. The SitePe address for this copy is already written inside it.

### billpe.com builder
5. Add 2 server secrets:
   - `SITEPE_BASE_URL`: the address written in the guide zip (Preview).
   - `SITEPE_CLIENT_KEY`: the key from step 3.
6. Add a server route `POST /api/site-reports/open`. Only billpe's own signed-in staff may call it.
   - It calls `POST {{SITEPE_BASE_URL}}/api/client-portal/v1/open-link`.
   - It sends header `X-SitePe-Key: {{SITEPE_CLIENT_KEY}}` and body `{{"staff_name": "...", "role": "...", "reports": [...]}}`. `role` and `reports` are optional.
   - It returns only the `url` to the browser.
   - Ready-made code is in the zip: `server_node.js` or `server_fastapi.py`.
7. Add a **Site Reports** button. On press it calls the route and opens `url` in a full-size iframe, or in a new tab.

### Test (about 10 minutes)
- [ ] The button opens the SitePe page. The top says **billpe Preview** and only **TEST P13 Photo Site** shows.
- [ ] Every press gives a new link. An old link opened again does not open.
- [ ] `role: "Accountant"` with `reports: ["current-status", "cash-day-book"]` shows only those 2 reports.
- [ ] A wrong key gives 401. billpe shows "Site Reports abhi band hai".
- [ ] Excel and PDF downloads work.
- [ ] It opens on a phone too.
- [ ] The key appears nowhere in billpe's page source or browser code.

**Frame note:** the frame works only on the saved website (https://billpe.com and www.billpe.com). On a test address (for example a staging link), open it in a **new tab**. Or the SitePe owner can type that https test address in the Preview card's Website box for the test days, then put https://billpe.com back.

---

## Part B: Live (once you create the company)

### SitePe owner, on the Live website
1. Sign up **Krishna Kant Thakur** and create its sites.
2. Go to **Data Masters → Client Companies** and add **KKT Constructions Pvt Ltd**.
3. Open every KKT site, press **Edit**, set **Client company = KKT Constructions Pvt Ltd**, and save.
4. Go to **Settings → Client Portal**:
   - Turn the switch On.
   - Turn the KKT card On.
   - Tick the reports.
   - Set Website to `https://billpe.com`.
   - Press **Save**, then **Run check**. It should say "sab theek".
5. Press **Create key** and put the key into billpe's server secret `SITEPE_CLIENT_KEY`, replacing the Preview key.

### billpe.com builder: change only 2 things
6. `SITEPE_BASE_URL`: the Live address, written in the guide zip downloaded from **Live**.
7. `SITEPE_CLIENT_KEY`: the Live key from step 5.

Leave the code exactly as it is. Press the button once to check: the top should say **KKT Constructions** and only KKT sites should show.

A Preview key does not work on Live, and a Live key does not work on Preview.

## If a key leaks
In Settings → Client Portal, on the KKT card:
- **Rotate:** gives a new key; the old one keeps working for 24 hours.
- **Revoke:** shuts access immediately.

Then put the new key into billpe's server secret.
"""


HANDOVER = """# 06 — January handover (SitePe owner's step list)

This guide was made on: **{base}**. Download this zip again from **Live** after publishing: that copy carries the Live address.

## 1. Before publishing: re-check the Preview test client (5 minutes)
1. SitePe **Preview** → sign in as the ST7301 owner → **Settings → Client Portal** → **TEST billpe Preview Client**.
2. Press **Run check**. Every report row must be green and say **Numbers barabar (N milaan)**, "Bahar ki site nahi", "Andar ke naam chhupe".
   - "Numbers: alag milaan nahi" = that report has no separate number check (it is not counted as matched).
   - No report ticked = "Check nahi hua", never "sab theek".
3. Press **View as client**: only **TEST P13 Photo Site** shows; open 2 reports and one Excel.

## 2. Publish (only the SitePe owner)
4. Publish SitePe. Live data stays as it is; nothing from Preview goes to Live.

## 3. On Live (in this order)
5. Create the KKT company and its sites, add **KKT Constructions Pvt Ltd** in Data Masters → Client Companies, set it on every KKT site.
6. Settings → Client Portal: switch On → KKT card On → tick the reports → Website `https://billpe.com` → **Save** → **Run check**.
7. **Create key** (shown once) → straight into billpe's server secret `SITEPE_CLIENT_KEY`.
8. **Website guide (.zip)** from Live → give it to the billpe.com builder.

## 4. billpe.com builder (2 changes only)
9. `SITEPE_BASE_URL` = the address in the Live zip; `SITEPE_CLIENT_KEY` = the Live key. Code stays the same.
10. Press **Site Reports** once: the top says **KKT Constructions**, only KKT sites show.

## 5. From 1 January
11. Real entries start on Live. The night Check runs by itself from 2 January; look at Settings → Client Portal once a day in the first week.
12. A leaked key: **Revoke** (stops at once) or **Rotate** (old key works 24 hours), then put the new key into billpe's secret.
"""


def files(base):
    """name -> text of every guide file in the zip."""
    out = {name: text.format(base=base) for name, text in (("README.md", README), ("01-STEPS.md", STEPS), ("02-ERRORS.md", ERRORS), ("03-TEST.md", TEST),
                                                           ("05-PREVIEW-TO-LIVE.md", PREVIEW_TO_LIVE), ("06-JANUARY-HANDOVER.md", HANDOVER))}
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
