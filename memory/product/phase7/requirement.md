# Phase 7 — Masters (Guide Phase 1) + "+" quick-add

Version: phase-7 · Product: `/app/memory/product/overview.md` · Earlier phases stay valid. Phase 1 "+" sheet (REQ-48) and Profile → Masters (REQ-53) now open the real masters.

## Goal
All 17 masters work on the phone exactly like the website's own masters — list, search, paging, add, change, band / chalu, delete only where the website allows, party bank accounts, Site ↔ Party links — with the website's own rights, refusal lines, save key on every change, and the beautiful liquid-glass look of `guide-5/looks/master-*.jpg`.

## Must read first
`12-CHANGES-5.0.md` (Masters table + rules), `13-CHANGES-5.0.1.md`, `guide-5/pages/084…100-master-*.md` (each: fields, filter parity, rules, checklist), `guide-5/looks/master-*.jpg`, `guide-5/data/masters.json`, `05-APP-RULES.md` (save key, 451, Unlink), code (read only) `/app/backend/owner_app/masters.py` (+ any `masters_*.py`), `routers/owner_app.py` lines ~262–300.

## Pockets
1. Masters data: `GET /masters` (`order`, `masters[]` with `key`, name, `can`, `fields`, `website_place`) in memory
2. Masters home (Profile → Masters): 17 masters in `order` (Unit → Item Category → Service → Item → Party → …) as liquid-glass cards with row count when given; hidden when `can.see` false
3. Master list screen: `GET /masters/{key}` with `q` (search), `cursor` / `offset` paging, `limit`; FlashList; row = name + code + status badge (active / band)
4. Master's own list filters (from its filter parity table: e.g. `category_id`, `sort_by`, `sort_dir`) in the Phase 4 panel
5. Row detail sheet: all fields (labels as given), status, actions shown only per `can`
6. Form engine from `fields` (kind → input): text, number, money, flag, choice, date; `*_id` / list fields → Phase 2 Picker from the named global list (e.g. Unit, Category, HSN); required marks; `when` rules if given
7. Add: `POST /masters/{key} {values}` + new `Idempotency-Key` per form open; success → website `message` toast, list refresh
8. Change: `PUT /masters/{key}/{id} {values: full form, stamp}` + new key
9. Band / chalu: `POST /masters/{key}/{id}/status {stamp}` + new key, confirm box with the action name
10. Delete (only where `can.delete`): confirm box → `DELETE /masters/{key}/{id}?stamp=` + new key
11. Retry rule: no answer / timeout → same key, same body; 423 → wait 2 s, same key, ×3
12. Refusals exactly as given: 400 (field lines under fields), 403 "Permission denied: …", 404 "Yeh master ab list me nahi hai — list dobara kholiye" (+ reload list), 405 line, 409 "Kisi ne badal diya — dobara kholiye" (+ reopen row with fresh stamp)
13. Offline: save buttons disabled with "Internet nahi hai" (no offline save)
14. Party bank accounts: party detail → bank accounts list `GET /masters/party/{id}/bank-accounts` → add `POST` with key
15. Site ↔ Party links master (100): list / add / change for the person's own sites only; other site = the 403 line
16. Client Companies: Owner only (others never see it)
17. "+" sheet (Phase 1) → tap a master → its Add form directly; after save back to the sheet
18. Unit / Item / Party order hint: when a form needs a missing parent (e.g. no Unit yet), show the pipeline's line; never invent
19. 451 / Unlink during a form → Darshan, form and key forgotten (no drafts in this phase)
20. Look: lists and forms in very light liquid glass; field focus = soft teal glow; save button = glossy pill; destructive = soft rose glass; Light / Dark
21. Phase self-check live (ST7301 only): for each of the 17 masters — list, search, add 1 "TEST APP <time>", change it, band / chalu where allowed; delete only test rows where allowed; every refusal path once

## Functional requirements
- REQ-176 [event] When Masters opens, the system shall list the masters from `GET /masters` in `order`, only those the person may see.
- REQ-177 [event] When a master opens, the system shall list `GET /masters/{key}` rows with search `q` and next pages by `cursor` / `offset`.
- REQ-178 [always] The system shall show add, change, band / chalu and delete buttons only where `can` allows them.
- REQ-179 [always] The system shall build every master form only from that master's `fields`.
- REQ-180 [event] When a list-backed field is tapped, the system shall open the Picker on the named global list.
- REQ-181 [event] When a form is opened, the system shall create a new `Idempotency-Key` for its save.
- REQ-182 [event] When Save is tapped on a new master, the system shall `POST /masters/{key} {values}` with that key.
- REQ-183 [event] When Save is tapped on a changed master, the system shall `PUT /masters/{key}/{id}` with the full form and the row's `stamp`.
- REQ-184 [event] When band / chalu is confirmed, the system shall `POST /masters/{key}/{id}/status {stamp}` with a new key.
- REQ-185 [event] When delete is confirmed, the system shall `DELETE /masters/{key}/{id}?stamp=` with a new key.
- REQ-186 [unwanted] If a change gets no answer, then the system shall resend the same body with the same key.
- REQ-187 [unwanted] If a change answers 409, then the system shall show "Kisi ne badal diya — dobara kholiye" and reload the row.
- REQ-188 [unwanted] If a change answers 404, then the system shall show "Yeh master ab list me nahi hai — list dobara kholiye" and reload the list.
- REQ-189 [unwanted] If a change answers 403 or 405, then the system shall show the pipeline's line.
- REQ-190 [unwanted] If a save answers 400 with field errors, then the system shall show each line as given.
- REQ-191 [state] While there is no internet, the system shall disable every master save.
- REQ-192 [event] When a party's bank accounts open, the system shall list and add them through `/masters/party/{id}/bank-accounts`.
- REQ-193 [always] The system shall show Client Companies only to the Owner.
- REQ-194 [event] When a master is tapped in the "+" sheet, the system shall open that master's add form.
- REQ-195 [event] When Darshan shows during a form, the system shall forget the form and its key.

## Quality requirements
```
Q-28  Tag: Safety.OneSave
      Scale: duplicate masters created by retries / double taps
      Meter: 10 saves with forced drops in ST7301; website list
      Must: 0
      Plan: 0
Q-29  Tag: Parity.Rights
      Scale: masters where app buttons differ from the website's for Owner / Checker / Site Supervisor
      Meter: 17 masters × 3 people
      Must: 0
      Plan: 0
Q-30  Tag: Look.Masters
      Scale: owner's verdict vs guide-5/looks/master-*.jpg parts + design system
      Meter: human screenshots Light / Dark
      Must: "beautiful"
      Plan: "perfect"
```
