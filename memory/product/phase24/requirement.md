# Phase 24 — App ↔ website 100 % sync (real screens both sides)

Mode L only (preview website UI in the browser + the app). Owner's vision: a company made on the app works on the website and vice versa; everything stays in sync. Test companies only (ST7301, WA2606, TE3200) + at most one new "TEST APP Co <hhmm>" and one "TEST WEB Co <hhmm>" per run. No real company. Website UI is driven in the browser exactly like a user (login page /login, Settings, Users, Checking, Masters).

## Pockets
1. Website UI login with an app-made company (TE3200 Owner) → website Home opens, company name/code same as app.
2. Website UI sign-up of "TEST WEB Co <hhmm>" → app Sign in with the same code + phone + PIN → app Home of that empty company.
3. App join into TEST WEB Co → website Users shows pending → Owner approves on website → app sign-in works, shows rights given.
4. Website reject of a join → app shows the website's rejected line.
5. Rights change on website (give/remove a report right to a TEST user) → app catalog follows after refresh / next sign-in.
6. Checking: decision on app (TEST entry in ST7301 created on website by the tester, name TEST E2E…) → website Checking shows the same status, checker, time.
7. Checking: decision on website → app list and entry sheet show it after refresh.
8. Masters: add/edit a TEST master on app → website list shows it; edit on website → app shows it; band/chalu both ways.
9. Link-code: approve phone on website → app link → website phone list shows it → website unlink → app Darshan within a minute.
10. Sign out on app → website session of that person ends (5.4 §6) and vice versa (website Logout → app Darshan within a minute).
11. PIN change on website → app quick PIN with old PIN silent; new PIN works.
12. Account close request on app (TEST user) → website Settings → Account shows it → Owner approves on website → app sign-in shows closed line.
13. Company close request on website for TEST WEB Co → app shows "Company <din> ko band hogi" → cancel on app → website shows cancelled.
14. Same figure: a TEST entry made on website appears in app reports/Checking counts exactly as website shows.
15. Time/day: server_day same on both.
16. Company isolation recheck with the new TEST WEB Co.
17. SYNC.md matrix (action × direction × result).
18–23. Fix pockets (app only); website findings → pending.md.
24. Cleanup: TEST entries soft-deleted/rejected per website rules; TEST users closed; TEST WEB Co close requested (30-day) — never ST7301/WA2606 Owners.
25. Wrap-up; phones [].

## Functional requirements
- REQ-240 [always] The system shall let any company made on the website sign in on the app, and any company made on the app sign in on the website.
- REQ-241 [event] When a change is made on either side, the system shall show the website's current state on the other side after a refresh.
- REQ-242 [always] The system shall keep the app's figures equal to the website's for the same company and filters.

## Quality requirements
```
Q-240  Tag: Sync.Mismatch
       Scale: actions whose result differs between app and website
       Meter: SYNC.md matrix
       Must: 0
       Plan: 0
Q-241  Tag: Safety.RealData
       Scale: writes outside test companies / TEST names
       Meter: test log
       Must: 0
       Plan: 0
```
