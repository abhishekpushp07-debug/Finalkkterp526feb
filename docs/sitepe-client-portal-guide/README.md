# sitepe-client-portal-guide

**For billpe.com: one button that opens SitePe's construction reports. You build only the button. SitePe shows everything else.**

**Step by step (test in Preview first, then change 2 things for Live): [PREVIEW_TO_LIVE.md](PREVIEW_TO_LIVE.md)**

## Pipeline (3 steps)

```
Person presses "Site Reports" on billpe.com
        │
        ▼
billpe server ──POST /api/client-portal/v1/open-link──▶ SitePe
  (secret key in header)                                 │
        ◀──────────────── { "url": "...", 5 minutes, opens once } ┘
        │
        ▼
billpe page opens that url in an iframe (or a new tab) ──▶ SitePe's read-only report page
```

1. **Key**: the SitePe owner gives a secret key (`spk_...`). Keep it **only on billpe's server** (`SITEPE_CLIENT_KEY`), never in the browser.
2. **Server call** (on every button press):
   ```
   POST https://<SitePe address>/api/client-portal/v1/open-link
   X-SitePe-Key: <SITEPE_CLIENT_KEY>
   Content-Type: application/json
   {"staff_name": "Ravi Kumar", "role": "Accountant"}          ← both optional
   ```
   Answer: `{"url": "https://<SitePe address>/api/client-portal/app?c=...", "expires_in": 300, "one_time": true}`
3. **Button**: open `url` in a full-size iframe. If the frame is refused, open it in a new tab.

```html
<button id="site-reports">Site Reports</button>
<iframe id="site-frame" title="Site Reports" style="display:none;width:100%;height:100vh;border:0"></iframe>
<script>
  document.getElementById("site-reports").onclick = async () => {
    const r = await fetch("/api/site-reports/open", { method: "POST", credentials: "include" });  // billpe's own server route
    if (!r.ok) return alert("Reports abhi nahi khul rahe. Thodi der baad koshish kijiye.");
    const { url } = await r.json();
    const f = document.getElementById("site-frame"); f.src = url; f.style.display = "block";    // or window.open(url, "_blank")
  };
</script>
```

That is all. No report screens, no filters, no tables, no SitePe data in billpe's database.

## What it looks like

After the button, SitePe shows its own page (logo, client name, sites, every report, filters, PDF / Excel, monthly files):

![Home](screens/1-home.png)

A report, with its own filters and downloads:

![Report](screens/2-report.png)

On a phone:

![Phone](screens/3-phone.png)

(Pictures are from SitePe's test copy; real names, logo and numbers will be the client's own.)

## Good to know

- Ask for a **new url on every press**; a url opens once, within 5 minutes.
- The frame works only on the website address the SitePe owner saves (billpe.com).
- `role` + `reports` (optional): to show a person only some reports. The SitePe owner gives the report list. Without them the person sees every report the owner turned On.
- Full details (every error, test steps, ready server code): SitePe → Settings → Client Portal → **Website guide (.zip)**.
