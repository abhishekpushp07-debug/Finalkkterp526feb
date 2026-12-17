# Phase 56 — Adapt to website guides 5.3.0 + 5.4.0 (reports, Checking, account)

Mode L (snapshot fallback). Website guide copy (outside git): `/app/mobile/.snapshot/guide/5.3.0/g/<folder>/` — read `16-CHANGES-5.3.md`, `17-CHANGES-5.4.md`, samples `checking.late.json`, `wallet-ledger.json`, `jobs.check.json`, `catalog.empty.json`, `account.close.json`. Website now answers guide **5.4.0**.
Out of scope (entry forms locked by owner): 5.3 §1–2 Create form `days` box + Jaanch old-day lines — record in MAPPING as "for entry phase".

## Decisions (CTO)
- D-45 `above` columns (any report): cell shows the column value bold, the `above` target column's value below in small muted text; the target column is not drawn separately; one only → that one; equal (case-insensitive) → once.
- D-46 Checking `late`: small calm tag next to Unchecked on the card: `late.text` · `written_at` in India time ("16 Dec, 10:42 am"); same tag in the entry sheet header.
- D-47 Background jobs (5.4 §1): Check everything → `POST /jobs/check` then poll `GET /jobs/{id}` every 3 s while the screen/sheet is open (pause in background, resume on return; 404 → offer "Dobara shuru karo"); show `done/total` progress (Flux liquid bar) and the `result` exactly as the old `/check` rendering; `failed` → website `error` line. Excel/PDF: small reports keep direct `GET /reports/{id}/files/{fmt}`; when the report entry says to use the background route (or a direct call answers 409/413/timeout), use `POST /jobs/files/...` with the screen's filters → progress → `GET /jobs/{id}/file` → share. One job per kind (a new start replaces the old).
- D-48 `either` (5.4 §3): before asking such a report, open its filter panel with the line "Party type ya Party chuniye" (website words if given); no request until one of the listed filters is set.
- D-49 `empty` catalog (5.4 §4): show `empty.text` + `empty.fix` as the calm Home/All Reports state (replaces the app's own line when present).
- D-50 Company name (5.4 §6): `/version.company.name` shows on top of Home for everyone; `closes_at` → calm rose line "Company <din> ko band hogi".
- D-51 Sign out (5.4 §6): Settings Sign out → `POST /sign-out` (ends all sessions) → then forget {code, phone} as today; if the call fails offline, still sign out locally and show nothing scary. Link-code phones keep Unlink.
- D-52 Account (Play Store): Settings → "Account band karo":
  - Staff: shows `GET /account/close` (`ask`), form PIN + reason → `POST /account/close`; open request → "Maang bheji gayi · Owner manzoor karenge" + Cancel (`/account/close/cancel`).
  - Owner: clear warning "30 din baad poori company band hogi" (website words), PIN + reason → `POST`; while open → line with the date + Cancel. Owner also sees "Staff ki maang" list (`/account/close/requests`) with Approve / Decline (PIN).
  - Closed account / company lines (403) shown as sent; quick PIN never reveals them (silent) but the visible sheet shows them.
  - Store listing link: `https://sitepe.app/delete-account` in STORE.md.
- D-53 Wallet ledger rejected rows: draw credit/debit empty as sent (no app logic).
- D-54 `/alive` 401 after website sign-out / PIN change / closed account → Darshan within a minute (already the rule; verify).

## Pockets
1. Guide constant 5.4.0 (same-major tolerance stays).
2. `above` column rendering (D-45) + unit tests.
3. Checking `late` tag (D-46).
4. Company name + closes_at (D-50).
5. `either` gate (D-48).
6. `empty` catalog state (D-49).
7. Jobs client (start, poll, pause/resume, 404/failed/423) + unit tests.
8. Check everything via jobs (D-47) + progress UI.
9. Files via jobs for big reports (D-47) + share.
10. Files on the new 25 + views (now listed) — buttons appear.
11. Sign out → POST /sign-out (D-51).
12. Account close — staff flow (D-52).
13. Account close — owner flow + staff requests list (D-52).
14. Closed account / company lines (403) on sheet; silent quick PIN.
15. Wallet ledger rejected row check (D-53).
16. /alive 401 after website sign-out (D-54).
17. Snapshot refresh under 5.4.0 + samples as fixtures.
18. Offline fixtures + checks for all of the above.
19. Live journeys JRN-560…569 (writes only: account close on a TEST user in ST7301 + cancel; never the Owner's company close except request+cancel within the same minute on TE3200 — TEST company — then cancel; never approve closing ST7301 Owner).
20. Look shots Light/Dark.
21. Contrast + a11y.
22. Offline suite + unit tests green; live regression Home/Checking/75 reports spot.
23. release_check; STORE.md delete-account link; PROGRESS/MAPPING/WORDS.
24. Website findings → pending.md.
25. Wrap-up; phones [].

## Functional requirements
- REQ-560 [always] The system shall draw an `above` column as the value with its `above` target below it.
- REQ-561 [state] While a Checking card has `late`, the system shall show the late tag with India time.
- REQ-562 [event] When Check everything starts, the system shall start a background job and show its progress until done or failed.
- REQ-563 [state] While a report has `either`, the system shall ask for one of those filters before requesting the report.
- REQ-564 [state] While the catalog has `empty`, the system shall show its text and fix lines.
- REQ-565 [always] The system shall show the company name from /version on Home.
- REQ-566 [event] When the user signs out, the system shall call POST /sign-out and forget the remembered sign-in.
- REQ-567 [event] When a person asks to close the account with their PIN, the system shall send POST /account/close and show the open request with Cancel.
- REQ-568 [always] The system shall keep Home's lines, the 75 reports' figures, Checking decisions, masters, PIN and look unchanged.

## Quality requirements
```
Q-560  Tag: Jobs.Progress
       Scale: Check everything runs that end with a drawn result or a website line (not a hang)
       Meter: live + fixtures (done, failed, 404, 423, background/resume)
       Must: 100 %
       Plan: 100 %
Q-561  Tag: Account.Safety
       Scale: real company closes or real account closes caused by tests
       Meter: test log
       Must: 0
       Plan: 0
```
