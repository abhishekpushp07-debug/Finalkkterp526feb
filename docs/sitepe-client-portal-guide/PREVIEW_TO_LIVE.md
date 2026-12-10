# billpe.com: build and test in Preview first, then change 2 things for Live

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
   - It calls `POST {SITEPE_BASE_URL}/api/client-portal/v1/open-link`.
   - It sends header `X-SitePe-Key: {SITEPE_CLIENT_KEY}` and body `{"staff_name": "...", "role": "...", "reports": [...]}`. `role` and `reports` are optional.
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
