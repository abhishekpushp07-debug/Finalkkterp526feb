# Step 15 — Caches (2026-11-21)

| Cache | Kahan | Kya rakhta | Kitni der | Kaun saaf karta | Haal |
|---|---|---|---|---|---|
| report_cache | server (har copy), Redis L2 jab REDIS_URL ho | report jawab | 60–120 s | key mein company ka DB revision; koi bhi save revision badhata → purani key kabhi nahi milti | ✔ sahi (pehle se) |
| bank_cache | server | bank book | 60 s | global write fence + revision | ✔ |
| hot_cache | server (flag band) | KPI/masters | 30 s | ab key mein revision (pehle nahi tha) | theek kiya |
| party type list (`deps.get_party_type_codes`) | server | payable party types | 5 min, **revision nahi** → naya party type 5 min tak (doosri copy par bhi) gayab | ab revision ke saath | theek kiya |
| Browser master list (sites, party types, banks, units…) | har tab | list | **60 s**, doosre user ka save nahi dikhta | ab 5 s (sirf page load ki bheed), aur koi bhi reply naya `X-Company-Revision` laaye to turant saaf | theek kiya |
| Browser HTTP cache: designations 60 s, company report 10 s | browser | – | – | ab `no-store`; jis GET ka apna niyam nahi, woh bhi `private, no-store` | theek kiya |
| ThumbCache (photo previews) | server | chhoti photo | memory budget | file id per; photo badalti nahi | ✔ |
| Attachments `storage_status` | server | storage health | 5 min | – | ✔ |

Ummeed puri: save ke baad save karne wale ko aur baaki sab ko agla khulna taaza number deta hai.
