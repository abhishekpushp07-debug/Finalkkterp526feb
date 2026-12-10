# Live Client Setup — January 2027 (owner plan, updated 2026-12-03)

**Abhi sirf team testing kar rahi hai. Live par koi company nahi bani.** January me:
- Main company (SitePe me sign up): **Krishna Kant Thakur**
- Pehla client (Data Masters → Client Companies): **KKT Constructions Pvt Ltd** (Owner ki real estate company)
- Sites: jo Krishna Kant Thakur Live par banayenge (neeche "Veena Vatika" sirf misaal hai)
- Client ki website: **https://billpe.com** (kabhi bhi badal sakte hain)

Kram (order): **Deploy → Live par Krishna Kant Thakur sign up (Owner) → sites banaiye → client banaiye + site par tag → portal.**
Preview me kuch bhi banaya Live me nahi jata; Live ki key Live me hi banti hai. Code me kisi client ya site ka naam likha nahi hai.

Owner Live deploy karta hai. Uske baad, **Live website** par Owner login se (Preview ki key Live me nahi chalti):

1. **Data Masters → Client Companies → Add Client Company**
   - Name: `KKT Constructions Pvt Ltd` · Portal display name: `KKT Constructions` · Status: Active → **Create**
2. **Settings → Sites → (KKT ki har site, jaise Veena Vatika) → Edit → Client company** = KKT Constructions Pvt Ltd → **Update**
   (site card par client ka naam dikhega)
3. **Settings → Client Portal → Company switch On**
4. KKT card par:
   - Switch **On**
   - Reports tick: Current Status, Site Cost, Cash Day Book, Subcontract Report, Subcontract cards, Total Party Dues, Dues & Advance Book, Individual ledger
   - Downloads On · Website: `https://billpe.com` (www.billpe.com apne aap chalega) → **Save**
5. **View as client** → Veena Vatika ke numbers dekh lijiye.
6. **Run check** → "Check: sab theek" aana chahiye.
7. **Secret key → Create key** → key ek hi baar dikhegi → copy karke billpe.com ke **server** ke secret me rakhiye (naam: `SITEPE_CLIENT_KEY`). Browser / page code me kabhi nahi. → "Done, maine rakh li".
8. **Website guide (.zip)** download karke billpe.com banane wale agent ko dijiye. Usme Live address pehle se likha hota hai
   (zip Live website se download kijiye).
9. billpe.com se kholkar dekhiye: upar "KKT Constructions", sirf Veena Vatika.
10. (Phase 3) KKT card: Reports me Real Stock Status, Work Programme aur 4 Company Insights (Concurrent Site / Party (Site-wise) / Supplier / Party (Except Suppliers)) bhi tick → **Save**.
11. **Logo** → KKT ka logo chuniye → **Save logo** (rang SitePe wale hi rahenge).
12. **Monthly pack** → On · email `Mailtokktoffice@gmail.com` · site Veena Vatika (ya khaali = saari KKT sites) → **Save**.
    Har mahine 1 tareekh raat 2:30 baje pichhle mahine ka PDF banta hai, mail me sirf download link (30 din), aur portal me "Monthly packs".
    Abhi dekhna ho to **Pichhle mahine ka pack abhi banaye** (mail bhi jayegi).
13. **Universal Book** → On (mail Monthly pack wale email par jati hai; pack Off ho tab bhi). Har mahine 1–5 tareekh raat ko pichhle mahine ki book,
    sirf KKT ki sites: Current Status + site pages, stock + item pages, Work Programme, purchases, dues, register, party pages, Definitions, Data checks.
14. **Website guide (.zip)** me `04-REPORTS.md` + `reports.json`: poori 14 report list + `universal-book` (id, naam, kya dikhata hai) aur role examples
    (Director, Super Admin, Accountant, Project Manager). billpe.com ka admin har role ki reports khud tay karega; website har person ke saath
    `role` aur `reports` bhejegi. Kuch na bheje = saari ticked reports.

Baad me:
- Website badli → Settings → Client Portal → website likhkar **Save** (nayi key nahi chahiye).
- Key leak / badalni → **Rotate** (purani 24 ghante aur chalegi) · turant band → **Revoke**.
- Nayi site KKT ki bani → us site par Client company lagaiye; portal me apne aap aa jayegi.
- Individuals (supplier / contractor / staff) apne aap aate hain jab unki entry KKT ki site par ho; sirf us site ki entries dikhti hain.
  Party par Client company sirf yeh tay karta hai ki **hamare staff** ka naam client ko dikhe ya "Other staff".

## Preview test client for the billpe.com builder (2026-12-10)
- ST7301 → **TEST billpe Preview Client** on **TEST P13 Photo Site**, website https://billpe.com, all 14 reports On, key revoked after the check
  (owner presses Create key in Preview for the builder). Step-by-step: `docs/sitepe-client-portal-guide/PREVIEW_TO_LIVE.md`.
- Re-check after Phase 1 speed/cache changes: `backend/tests/loadtest/check_client_portal_st7301.py` (writes only ST7301, nothing deleted): all passed.
