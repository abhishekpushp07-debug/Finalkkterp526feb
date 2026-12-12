# Guide 4.2.1: 4.2 ke upar sirf kya juda

Pipeline `owner-app/v1` wahi hai. Koi pata, box ya jawab ka hissa hata ya badla nahi; sirf naye box aur naye namoone jude.
4.2 bana chuke hain to sirf yeh panna padhiye.

## 1. Saaton purane form ki Jaanch ka namoona (ab 13 ke 13)

`samples/create.<form>.jaanch.json` ab har form ke liye hai: `challan`, `bill`, `payment`, `govt-receipt`, `p2-deal`, `p2-receipt` naye
(`daily-kharch` aur naye 6 pehle se). Har file = `values` (jo app bhejta hai) + `answer` (website ka apna Jaanch jawab: `ok`, `mode`, `preview`).

- `create.bill.jaanch-switch-off.json`: Owner ka "Seedha New Bill" switch band ho to Bill ki Jaanch ka jawab (`ok: false`, website ki
  apni line). App wahi line dikhaye; Bill challan se ya Labour Register se banta hai.

## 2. Report check: `nothing_to_compare`

`GET /check/{id}` aur `GET /check` me naya box (`01-PIPELINE.md` §6). Namoona: `samples/check-register.nothing-to-compare.json`.

| Jawab | App kya dikhaye |
|---|---|
| `ok: true` | OK (hara) |
| `ok: false`, `nothing_to_compare: true` | "Milane ko kuch nahi" (grey) — galti nahi |
| `ok: false`, `nothing_to_compare: false` | Galat line(en): naam + dono number (laal) |

Row ki milaan ab number, tareekh, party, site, rakam ke saath type, Checking, bank (payments) aur salary slip ka mahina bhi; lambi list ka
aakhri panna bhi; neeche ke level shuru / beech / aakhir ki line se.

## 3. Trip: Dohra bhaada chetavni

Owner (aur jise Challan dekhne ka haq hai) ko `warning.message` me pichhle challan ka bhaada bhi aata hai: number, tareekh aur `Rs ...`.
Sirf Create wale ko pehle jaisa sirf number aur tareekh. App message jaisa hai waisa dikhaye.

## 4. Checking ki photo: 30 minute

Bina View haq wala checker kisi aur ki entry ki photo sirf `POST /checking/{module}/{id}/open` ke baad aur **30 minute** tak dekh sakta hai.
Uske baad photo ka pata `403`; app entry dobara `open` kare (nayi 30 second ghadi bhi). Owner ko hamesha.

## 5. Guide zip

Download se pehle website khud dekhti hai ki guide poori hai (har panna, 10 tasveer, 13 form ke dhaanche aur Jaanch namoone). Kuch kam ho to
zip nahi banti, saaf line aati hai (`503`): kya nahi mila aur "Try again later".

## 6. App me kuch nahi badalna (sirf jaankari)

Phone ka Save ab server beech me ruk jaaye tab bhi dobara bhejne par wahi ek entry deta hai (save key website ke save ke saath hi likhi
jaati hai). Pata, box aur jawab wahi.
