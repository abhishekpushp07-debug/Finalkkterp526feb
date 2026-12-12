# 08 — Guide 4.1: sirf kya badla (4.0 ke upar)

Pipeline `owner-app/v1` · guide **4.1.0** · 11 Dec 2026. Jo yahan nahi likha, woh 4.0 jaisa hi hai (pate, jawab ka dhaancha, sign-in, 8 ghante ka memory-only sign-in, Emergency Lock, Unlink, website ke seedhe likhne par `403`).
Naye namoone: `samples/` me jin files ke naam neeche likhe hain (sab test company se, 11 Dec 2026).

## 1. Create bina View haq ke (naam hi naam)

- Jis ke paas sirf **Create** haq hai (View nahi), woh bhi form khol kar bhar sakta hai, Jaanch chala sakta hai aur Save kar sakta hai — saaton form me.
- `GET /create/{type}/options/{name}` aise person ko sirf **naam** deta hai: party, site, wallet, item, unit, category, deal. Rakam ke box (`balance`, `payable_now`, deal ka baaki, item ka pichhla rate `last_rate`) **`null`** aate hain; `text` me bhi koi rakam nahi.
  View haq wale ko pehle jaisa hi (rakam ke saath). App `null` ko "—" ya khaali dikhaye, kabhi `0` nahi.
- Jaanch ka jawab us entry ke **apne** number dikhata hai (rakam, GST, TDS, net) aur website ke error. Wallet ka bacha hua paisa ("Wallet me bachega") sirf use jo website par wallet ka balance dekh sakta hai.
- Govt Receipt: `options/site_gst?site_id=...` site ki **pichhli SAVED** receipt (GST wali) ka tareeka + % deta hai — Create-only ko bhi (yeh % hai, rakam nahi).
- Individual Bill me naya bill type **`office_expense`** (Office Expense, party type `supplier`). Supplier ka maal wala `supplier_bill` ab bhi app se nahi (Challan se aata hai).
- Namoone: `create-only.bill.bill_types.json`, `create-only.p2-receipt.deals.json`, `create-only.govt-receipt.site_gst.json`.

## 2. Photos: Create haq se, kisi bhi entry par

- Jis type ki entry banane ka haq hai, us type ki **kisi bhi** entry par photo jod sakte hain (website jaisa) — sirf apni banayi entry par nahi.
- `GET /photos/{kind}/{entry_id}`: naye box — `count` (entry par kul photo), `most` (10), `all` (`true` = sab photo dikh rahi hain), `can_add`, `note`.
  View haq nahi to `all: false`: `count` kul ginti hai, par `photos` me **sirf us person ki apni** photo. Doosre ki photo ki file maangi to `404`.
- Ek entry par **theek 10** photo, do phone ek saath bhejein to bhi; 10 ke baad shuru ya poora karne par `409` aur saaf line. App 409 par "10 photo ho chuki hain" dikhaye.
- Namoone: `photos.create-only.json`, `photos.owner.json`.

## 3. Home par Checking = naya Checking kaam

- `GET /catalog` → `home` me line 35 ab ek **kaam** hai, report nahi: `{"n": 35, "flow": "checking", "open": "/checking", "counts": "/checking", "report": null, ...}`.
  App is line par apna Checking parda khole: list → entry → Check / Flag / Reject. Ginti type-wise `GET /checking` ke `types[].count` se.
- Purani padhne wali Checking report ab `more` ("Aur reports") me hai. Home me ab bhi 35 line.
- Namoona: `catalog.home-checking.json`.

## 4. Checking poora

- List ke filters website jaise: `GET /checking?type=&search=&sites=a,b&status=unchecked|flagged&date_from=&date_to=&page=&limit=` (limit 100 tak). Galat `page` / `limit` / `status` = `400`.
  Har entry me `date` = entry ki **apni tareekh** (bill date, payment date, kharch date, receipt date …), banne ka samay `at` me alag.
  `can_decide: false` = yeh person sirf dekh sakta hai: app Check / Flag / Reject ke button na dikhaye.
- Entry kholna = **`POST /checking/{module}/{id}/open`** `{"session_id": "<is parde ka id>"}`: isi se website ki 30 second ki review ghadi shuru hoti hai aur usi jawab me poori entry aati hai
  (`remaining_seconds`, `min_review_seconds`, `opened_at` + `facts`, `lines`, `photos`, `edits`, `website`). `GET /checking/{module}/{id}` sirf dobara padhna hai (ghadi nahi chalti) — entry kholne ke liye ise mat use kijiye.
- `facts` = website ke checker window jaisi poori entry (receipt ki har katauti, payment ka TDS / bank / kind, bill ke challan …), `date` = entry ki tareekh.
- Salary slip aur Staff advance bhi isi tarah khulte hain (`facts`: staff, month / tareekh, gross, net, paid, balance ya advance, remaining).
- Faisla pehle jaisa: `POST /checking/{module}/{id}` `{"status": "checked|flagged|rejected", "reason": "...", "confirmed": true}` + header `Idempotency-Key`.
- Namoone: `checking-list.filtered.json`, `checking-entry.json`.

## 5. Registers poore (13 naye register + `stock-ledger`)

- **Filters website jaise:** Other Income me `income_sources` ab global list `income-sources` se (website ke asli naam, jaise "FD interest"); Salary Register me staff search /
  designation ab payouts par bhi lagte hain.
- **Row se entry:** table ki row me `_open` ab do tarah ka ho sakta hai:
  - `{"report": ..., "params": ...}` — pehle jaisa, doosri report kholo;
  - **naya** `{"entry": {"module": "bills", "id": "..."}, "path": "/entries/bills/<id>", "title": "BILL00502/2026-27"}` — `GET {path}` se woh entry kholo (Checking entry jaisa jawab: `facts`, `lines`, `photos`, `date`). Haq website jaisa; na ho to `403` ki saaf line.
- **Excel / PDF:** `GET /catalog` me har report par naya `files` (`["excel", "pdf"]` ya `[]`). Ho to `GET /reports/{id}/files/excel` ya `.../files/pdf` — **wahi query** jo screen par lagi hai;
  file me har row (saare panne, 10,000 tak), tiles aur total. Haq website ka "Reports export"; na ho to `403`. 10,000 se zyada row = `409` ("tareekh ya site chhoti kijiye").
- **Report check ab row-by-row aur screen ke filters ke saath:** `GET /check/{id}?<screen ki query>` — har dikhai gayi row ka har box website ki usi jagah ki row se milaya jaata hai
  (`... every row shown = the website's row, box by box`). Jawab me `filters_checked: true` = filters ke saath chala.
- Namoone: `register.bills.json`, `entry.bills.json`, `check-register.bills.filtered.json`; poora milaan `04-MILAAN.md` (v4 hissa, 11 Dec).

## 6. Jaanch: suraksha ka saboot (pata nahi badla)

- Jaanch pehle jaisa website ka apna save chala kar use poora wapas leta hai. 11 Dec ko saboot: poori database (har collection ka har document) Jaanch se pehle aur baad me ek jaisi;
  saath chal rahi website reads ko trial entry kabhi nahi dikhi; Jaanch ke beech server band karne par website ki apni recovery ne sab wapas kiya.
- App ke liye kuch nahi badla. `423` / `503` par: form aur save key rakhe rahiye, 2 second baad dobara (pehle jaisa).

## 7. Jo nahi badla

- Filled form aur save key ab bhi sirf memory me (phone par likhe nahi jaate) — offline / saved drafts Phase 2 me. *(4.2 se badla: Draft, `09-CHANGES-4.2.md` §3.)*
- Koi naya sign-in, koi naya haq, koi edit / delete / cancel, koi Settings nahi.
