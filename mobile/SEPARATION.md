# SEPARATION.md: Phase 21 (company separation ST7301 ↔ WA2606 ↔ TE3200)

Live on the preview website, 2026-12-16 (guide 5.2.0). GETs only; any write the app would send is blocked by
`core.Session`'s guard, and 0 writes were attempted. Website logins: 3 Owner tokens, made once and reused, plus 14 app
sign-ins spaced 7 s apart. Every website answer was recorded into `.snapshot/<company>/owner`, so it can run offline.

**Result: 0 leaks (Q-810 Must 0).** No app fix was needed and there are no website findings.

## API side (`scripts/verify/separation.py` → `/tmp/verify/sep_api.json`)

Each company's own surfaces were read fresh first: catalog, home, version, masters, lists, checking, Universal options,
and Home reports. Those answers give the ids and names "seen" for that company. Then each other company's token asked
every address carrying one of those ids that belongs to that company alone: Checking entries, entries, reports and
checks with its ids as parameters, and masters rows.

A **leak** is a 200 answer whose body holds an id or a list/master name of the asked company that is not in the address
itself and not also the asker's own.

| Asker → asked | Addresses | Refused (400/403/404/422) | 405 | 200 without the other company's data | Leaks |
|---|---|---|---|---|---|
| WA2606 → ST7301 | 220 | 136 | 20 | 64 | **0** |
| TE3200 → ST7301 | 220 | 136 | 20 | 64 | **0** |
| ST7301 → WA2606 | 4 | 1 | 0 | 3 | **0** |
| TE3200 → WA2606 | 4 | 1 | 0 | 3 | **0** |
| ST7301 → TE3200 | 1 | 0 | 0 | 1 | **0** |
| WA2606 → TE3200 | 1 | 0 | 0 | 1 | **0** |

- **The 200s:** `/check/<report>` asks with another company's party, site or bank id as a filter. The website answers
  with the asker's own (empty) result and no foreign rows.
- **The 405s:** Checking entry addresses that do not take a GET.
- **Ids per company:** ST7301 has 6,961; WA2606 and TE3200 are small test companies with few rows of their own, so
  fewer addresses were there to ask.
- **Files (pocket 13):** ST7301's subcontract statement PDF (`Subcontractor_Statement_Ramesh_…pdf`) answers 200 for
  ST7301 and 404 for WA2606 and TE3200, with the line "In filters me is subcontractor ka koi subcontract nahi mila".
- **Per-company surfaces (pockets 10, 12, 14):** each company sees its own Universal options; the company name is
  Step One Test Co, Wallet Kharch Test Co and TEST APP Co 1955. All three have 94 catalog reports, Naye present and
  17 masters (`/tmp/verify/sep_more.json`).

## App side (`scripts/verify/separation_app.py` → `/tmp/verify/sep_app.json`)

One browser plays one phone. It starts as ST7301 by quick PIN, then switches ST → WA → TE → ST → WA → TE by Sign out
followed by a Welcome-sheet sign-in. Then it reloads and uses the quick PIN again.

After each sign-in, the whole DOM text is searched, including the hidden screens left in the back stack. It is read on
Home, Checking, All Reports, Masters, Bill, Payment and Profile, and again after Back ×4. The search looks for the
other companies' unique names: ST7301 743, WA2606 92, TE3200 2. Web storage is also dumped. Two runs were made; the
second added a positive control (the company's own unique names must be found).

| Step | Company now | Own names seen | Other companies' names seen | `sign_in` code in storage | Storage keys |
|---|---|---|---|---|---|
| 1 quick PIN | ST7301 | 8 | none | ST7301 | `sign_in` |
| 2 switch | WA2606 | 8 | none | WA2606 | `sign_in` |
| 3 switch | TE3200 | 2 | none | TE3200 | `sign_in` |
| 4 switch | ST7301 | 8 | none | ST7301 | `sign_in` |
| 5 switch | WA2606 | 8 | none | WA2606 | `sign_in` |
| 6 switch | TE3200 | 2 | none | TE3200 | `sign_in` |
| 8 reload + quick PIN | TE3200 (the last one) | 2 | none | TE3200 | `sign_in` |

0 page errors.

## Pockets

| # | Pocket | Result |
|---|---|---|
| 1–3 | Each Owner signed in; ids seen recorded | done (live) |
| 4–6 | Cross-reads, every direction | 0 leaks (live) |
| 7 | Sign out ST7301 → sign in WA2606: no ST7301 name, list, story, chip or cache anywhere | done (live) |
| 8 | Quick PIN after a switch uses the new company only | done (live, step 8) |
| 9 | Link-code phone of ST7301 cannot open WA2606 data | Making a link code is a website write, so it was not done. A link-code phone gets a phone token of its company, so the token-scope cross-reads of pockets 4–6 cover the reads. → **live pending** (needs a link code made by the tester) |
| 10 | Home / catalog / naye per company as sent | done (live) |
| 11 | Checking lists never mix | done: entries of another company are refused, and the Checking screen is in the DOM search |
| 12 | Books / Universal options per company | done (live) |
| 13 | Files per company | done (live) |
| 14 | Masters lists per company | done: master rows of another company are refused; the Masters screen is in the DOM search |
| 15 | Story viewer / All Reports after a switch | All Reports and Home's story row are in the DOM search. The story pages were not opened one by one. |
| 16 | Back stack after a switch | Back ×4 after each switch shows no earlier company |
| 17 | Rapid switch ×5 | 0 bleed |
| 18 | Web storage after each switch | only `sign_in` {code, phone} of the company now |
| 19 | This table | done |
| 20–22 | Fix pockets | none needed |
| 23 | Re-run | the second app run (positive control) |
| 24 | Website findings | none |
| 25 | Wrap-up | phones `[]` and sign-out: see PARITY.md, Wrap-up |
