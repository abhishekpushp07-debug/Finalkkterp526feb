# 19-CHANGES-5.6 — Kai Site Filter · Reverse entry khulna · Report Pin

Guide **5.6.0** (`GET /version` → `guide_version`), book `guide-5/DHARM-GUIDE-5.6.pdf`. Owner 18 Dec 2026: Full Reports me ek se zyada site,
Category Kharch ki reverse line apni hi entry khole, aur har vyakti apni pasand ki reports Home ke upar pin kare.
**Pehli 105 reports, Home ki 35 lines, `more` (23), `naye` — kuch nahi badla.** Saare aankde website se, company-wise.

## 1. Kai Site Filter (Full Reports, 59)

- Har Full Report (`full.*`) ka `site` filter ab **`kind: "multi"`** hai, label **"Sites"**, `list: "sites"`, about "Koi site na chuno = sab sites."
- Bhejna: `?site=<id1>,<id2>` (comma se). Ek site = wahi purana `?site=<id>` — jawab bilkul pehle jaisa. Koi site nahi = sab sites (jitni is vyakti ke haq me).
- Jawab ka `applied.filters` me `site.value` ab **list** hai, `text` me naam ("Lock Test Site, OFFICE"; 3 se zyada ho to "+N more"). App chips me yahi text dikhaye.
- Haq: jo site is vyakti ke haq me nahi, woh maangne par `403` (website ka hi guard). App site list sirf `GET /lists/sites` se banaye.
- Website ka Full Reports page bhi ab kai site chunta hai; Excel / PDF / Check everything wahi sites lete hain. Do site ka jod = dono site alag-alag ka jod
  (rakam, ginti); "kitne alag log / module / checker" jaise ginti jodte nahi (ek hi aadmi do site par ho sakta hai) — yeh sahi hai.
- From / Period ka niyam 5.5.1 jaisa (`18-CHANGES-5.5.md` §6): jin 7 reports me website use nahi padhti wahan nahi aate. Website par bhi ab wahi boxes dikhte hain. Review ke baad: **Inactive Parties** aur **Data Quality** "As on" reports hain (sirf To) — `date_from` ab nahi aata (website use padhti nahi thi).

## 2. Reverse entry khulna (Category Kharch)

- Category Kharch ki **reverse line** ab **apni hi** entry kholti hai (pehle asli entry khulti thi): Daily Kharch = `GET /entries/expenses/{reverse_id}`,
  Wallet Spend = `wallet-ledger` me wahi reverse line.
- `GET /entries/{module}/{id}` ke jawab me naya field **`original`**: reverse entry ho to `{"entry": {"module": ..., "id": <asli_id>}, "path": "/entries/<module>/<asli_id>", "title": "Asli entry"}` (wahi roop jo report row ka `_open`),
  warna `null`. App reverse entry ke page par "Asli entry" button dikhaye jo `original.path` khole. Website par bhi reverse entry ke page par "asli entry dekhiye" pehle se hai.

## 3. Report Pin (Home ke upar)

- `GET /catalog` me naya field **`pinned`**: `{"most": 8, "reports": [<report row>, ...]}` — row wahi jo `groups` me hota hai (id, title, filters, levels ...), pin ke kram me.
- `GET /pins` → wahi `pinned`. `PUT /pins` body `{"pins": ["<report id>", ...]}` → nayi suchi (poori list bhejo, kram = Home ka kram). Khaali list = sab pin hata do.
- Niyam: har vyakti ki **apni** pins (Owner ki alag, staff ki alag), **zyada se zyada 8**; sirf woh report jo phone par hai aur is vyakti ke haq me — warna `400` + wajah.
- Haq hat jaye to pin **chhup jaata hai, mitta nahi**; haq wapas aaye to wapas dikhta hai. App ki `PUT` me chhupi pin nahi aati, website use rakhe rakhti hai.
- App: Home par sabse upar "Pinned" khaana (khaali ho to nahi dikhana); report page par pin / unpin button. Baaki Home (35 lines) aur Important story wahi.

## 4. Website (sirf website, app ko kuch nahi karna)

- Checking: purani tareekh wali entry badalte waqt calendar beech ke mana din nahi dikhata ("Apni tareekh" chip se wapas); UTC se peeche wale shehar me din sahi;
  Clear module bhi saaf karta hai; khaali tab par `0` dikhta hai.
- Category Kharch ki number-dhoondh ke liye naya index; account / company band ki suraksha (beech me ruka band-kaam poora hota hai, history pehle likhi jaati hai);
  file / Check everything ke beech haq hata to bana hua jawab nahi dikhta.

## 5. App Agent checklist

1. `full.*` site box multi (chips), `?site=a,b`; ek site wale purane link chalte rahen.
2. Reverse entry page par "Asli entry" (`original.path`).
3. Home upar Pinned + pin / unpin (`GET/PUT /pins`), 8 ki seema ka message website ka `400` text.
4. `GET /version` → `5.6.0`.

## 6. W-48 (App Agent ke baad)

- `wallet-ledger` ab chune hue din `applied.period` me bhejta hai (pehle `null` tha). Ek din: `{"kind": "range", "from": "2026-11-29", "to": "2026-11-29", "text": "29 Nov 2026 (Sunday)"}`.
  Sirf To = `as_of` ("From the beginning to ..."); koi tareekh nahi = `null` (poora ledger, website jaisa).
- Har report me jahan From = To, `applied.period.text` ab "29 Nov 2026 (Sunday)" (pehle "29 Nov 2026 to 29 Nov 2026"). `from` / `to` wahi.
