# 16 — 5.3.0 me kya badla (5.2.0 se)

Owner 16 Dec 2026 ("72 ghante"): entry me sirf **aaj aur pichhle 3 din** ki tareekh (India time, raat 12 baje din badalta hai). Owner aur Super Admin: koi bhi din.
Server yeh niyam website, phone aur har raste par khud lagata hai. Phone par ab wahi aasaan tareekh box, Wallet ledger me naam + narration, aur Checking me "baad me likhi".
Koi number, koi report ka jawab, koi purani entry nahi badli. Aage ki tareekh ke niyam pehle jaise.

## 1. Create form: entry-din box par `days`

`GET /api/owner-app/v1/create/{type}` me form ke **entry-din** wale box (jaise `challan_date`, `payment_date`, `entry_date`) par ab `days` aata hai
(sirf usi box par; due date, wapsi ki tareekh jaise box par nahi). Namoona: `samples/create.challan.days.json`.

```json
"days": {
  "today": "2026-12-16", "earliest": "2026-12-13", "days": 3, "unlimited": false,
  "chips": [{"label": "Aaj", "day": "2026-12-16"}, {"label": "Kal", "day": "2026-12-15"}, {"label": "Parson", "day": "2026-12-14"}, {"label": "3 din pehle", "day": "2026-12-13"}],
  "hint": "Yeh entry {n} din purani tareekh par jayegi",
  "outside": "Sirf aaj aur pichhle 3 din (13–16 Dec) ki entry ho sakti hai. Isse purani entry Owner kar sakte hain."
}
```

- Calendar me `earliest` se pehle ke din band (grey). `earliest` = `null` (Owner / Super Admin) = koi bhi purana din chuna ja sakta hai.
- Box ke neeche chhote gol buttons `chips` (isi kram me); tap = woh `day` box me. Jo din box me hai uska button ubhra hua.
- Purana din chuna ho (aaj se pehle) to box ke neeche halki line: `hint` me `{n}` = kitne din purana.
- Khidki se pehle ka din kisi tarah aa jaye to `outside` ki line shaant rang me (laal chetavni nahi).
- Aage ka din: form ka apna niyam (jaisa pehle). Aaj ka din `today` server ka hai: phone ki ghadi par mat chalo; app khula rahe aur din badle to form dobara lo.

## 2. Jaanch = Save (purani tareekh)

- Khidki se pehle ka din ho to **Jaanch** bhi ab `{"ok": false, "errors": ["Sirf aaj aur pichhle 3 din (…) ki entry ho sakti hai. …"]}` deti hai, Owner ke "sirf checks" switch me bhi.
  Pehle checks-only Jaanch theek bata deti thi aur Save mana karta tha. Namoona: `samples/create.challan.jaanch-old-day.json`.
- Save par server wahi line deta hai (koi entry nahi banti). Owner / Super Admin ke liye koi seema nahi.

## 3. Wallet ledger: naam upar, narration neeche

- Report `wallet-ledger` ki `entries` table me naya column `name` ("Kisko / kisse") jis par `"above": "narration"` hai. Namoona: `samples/wallet-ledger.json`.
- App: `above` wale column ke khaane me **naam mota**, uske theek neeche us line ka `narration` chhote halke akshar me. `narration` ka alag column mat dikhao.
- Sirf ek likha ho (naam ya narration) to wahi upar. Dono ek jaise (chhote-bade akshar chhod kar) to ek hi baar.
- `narration` me ab Daily Kharch / PC / payment ke **likhne wale ke apne remarks** aate hain (pehle bana-banaya "Daily Kharch EXP…" aata tha).
- Koi bhi column jisme `above` ho, isi tarah dikhao (aage aur reports me bhi aa sakta hai).

## 4. Checking: "baad me likhi"

- `GET /checking` ke har card me `late`: `null`, ya `{"days": 2, "text": "2 din baad likhi", "written_at": "…"}` jab entry apne din ke baad wale din likhi gayi.
  Namoona: `samples/checking.late.json`.
- App: card par Unchecked ke bagal me chhota tag `late.text` aur `written_at` India time me ("16 Dec, 10:42 am"). Entry kholne par wahi tag (card se).
- Check / Flag / Reject pehle jaise. Salary slip, opening balance, FD / BG ki shuruaat, rate badlaav aur Drive file par tag nahi aata.

## 5. Book 5.3

- Tasveer wali book ab `guide-5/DHARM-GUIDE-5.3.pdf` (text: `guide-5/GUIDE-5.3.md`), naye page **"Tareekh · Wallet · Checking"** ke saath.
- 5.2 ki book zip me nahi aati; website project me history ke liye rakhi hai.

## App me kya karna hai

1. Guide version `5.3.0` (`GET /version` ka `guide_version`).
2. Create ke har form me `days` wala box: calendar `earliest`, chips, hint, outside (§1). Jaanch / Save ki `errors[0]` wahi dikhao (§2).
3. Wallet ledger: `above` wala khaana = naam upar, narration neeche (§3).
4. Checking card par `late` ka tag (§4).
5. Baaki kuch nahi badla: Home, 75 reports, Masters, Universal Report, files, PIN, look.
