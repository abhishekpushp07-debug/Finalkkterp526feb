"""Guide zip for the client's booking-website agent (Settings → Client Portal → Download guide): one button and one small server step."""
import io
import zipfile

from .door import base_url

README = """# SitePe Client Portal — guide for the booking website's agent

SitePe shows this client's own construction sites (live, read only) on SitePe's own light page. Your website builds only:

1. **One small server step** that asks SitePe for a one-time open link (the secret key stays on your server).
2. **One "Site Reports" button** that opens that link in a frame (or a new tab if a frame is not possible).

Do not build report screens. Do not copy SitePe data into your database. Your website decides who sees the button.

Files: `01-STEPS.md` (exact steps), `02-ERRORS.md` (every answer and what to do), `03-TEST.md` (how to test), `server_fastapi.py`, `server_node.js`.

SitePe address for this guide: **{base}** (the SitePe owner gives you the Live address after their deploy; the Live key is made in Live SitePe).
"""

STEPS = """# 01 — Steps

## 1. Keep the key on the server
- The SitePe owner gives you a key that starts with `spk_`. Save it as a server secret named `SITEPE_CLIENT_KEY`.
- Save the SitePe address as `SITEPE_BASE_URL` (Preview: `{base}`; Live: the address the owner gives).
- Never send the key to the browser, never log it, never put it in frontend code.

## 2. Server step (your backend): `POST /api/site-reports/open` (your own route, signed-in staff only)
Call SitePe from your server:

```
POST {{SITEPE_BASE_URL}}/api/client-portal/v1/open-link
Header: X-SitePe-Key: {{SITEPE_CLIENT_KEY}}
Header: Content-Type: application/json
Body:   {{"staff_name": "<name of your signed-in staff member>"}}
```

Answer (200): `{{"url": "https://.../api/client-portal/app?c=...", "expires_in": 300, "one_time": true}}`
- The link opens **once**, within **5 minutes**. Ask for a new one on every button press. Do not store it.
- `staff_name` is optional; SitePe writes it in its access log exactly as you send it (max 80 characters).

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
                              headers={"X-SitePe-Key": os.environ["SITEPE_CLIENT_KEY"]}, json={"staff_name": user.name})
    if r.status_code != 200:
        raise HTTPException(r.status_code, r.json().get("detail", "Site Reports abhi nahi khul sakti"))
    return {"url": r.json()["url"]}
'''

NODE = '''// Express: your own signed-in route
app.post("/api/site-reports/open", requireStaff, async (req, res) => {
  const r = await fetch(`${process.env.SITEPE_BASE_URL}/api/client-portal/v1/open-link`, {
    method: "POST",
    headers: { "X-SitePe-Key": process.env.SITEPE_CLIENT_KEY, "Content-Type": "application/json" },
    body: JSON.stringify({ staff_name: req.user.name }),
  });
  const body = await r.json();
  if (!r.ok) return res.status(r.status).json({ detail: body.detail || "Site Reports abhi nahi khul sakti" });
  res.json({ url: body.url });
});
'''


def make_zip(request):
    base, out = base_url(request), io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in (("README.md", README), ("01-STEPS.md", STEPS), ("02-ERRORS.md", ERRORS), ("03-TEST.md", TEST)):
            z.writestr(f"sitepe-client-portal/{name}", text.format(base=base))
        z.writestr("sitepe-client-portal/server_fastapi.py", FASTAPI)
        z.writestr("sitepe-client-portal/server_node.js", NODE)
    return out.getvalue()
