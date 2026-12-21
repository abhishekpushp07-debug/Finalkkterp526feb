# Phase 85 — In-app help, "Naya kya hai", handover docs (25 pockets)

Goal: the owner (and later staff) should discover the app's hidden powers without asking: Darshan 2-second hold, tap any card for every figure, chevron = opens further, pin to Home, files, filter chips, Hisse, Table view, Check everything, lock/PIN, Back behaviour. Add a calm help page and a one-time "Naya kya hai" sheet after an update; refresh owner docs for phases 64–84. Context `../overview.md`. Version: phase-85. No figure changes.

## Functional requirements
- REQ-1360 [always] The system shall add Settings → "Madad · App kaise chalayein" with 10–14 short illustrated cards (glass style), each one gesture/feature in plain Hindi-English.
- REQ-1361 [event] When the app version changes, the system shall show "Naya kya hai" once after PIN as a glass sheet with 5–7 lines (cards saaf, har card tap, chips, Hisse, lens, delight, Android), dismissable, re-openable from Settings.
- REQ-1362 [always] The system shall store only the last-seen version locally (no business data).
- REQ-1363 [always] The system shall not show Darshan's hidden-hold tip on any screen visible before sign-in (hidden access stays hidden); the tip lives only inside Madad after sign-in. (interpreted)
- REQ-1364 [always] The system shall keep the ContractPe brand's help without Darshan/deity content.
- REQ-1365 [always] The system shall refresh HANDOVER.md, PHONE-TEST.md (owner checklist, ≤ 40 steps, grouped), STORE.md (data safety = no contacts/SMS/call log/location; links sitepe.app/privacy and /delete-account) for phases 64–84.

## Quality requirements
```
Q-1360 Tag: Help.Coverage
       Scale: owner-facing features (list in REQ-1360 goal) without a help card
       Meter: checklist vs cards
       Must: 0   Plan: 0
Q-1361 Tag: Help.Once
       Scale: times "Naya kya hai" shows per version
       Meter: offline check across 3 reopen cycles
       Must: 1   Plan: 1
Q-1362 Tag: Secret.Darshan
       Scale: pre-sign-in screens mentioning the hold gesture
       Meter: DOM scan of pre-sign-in screens
       Must: 0   Plan: 0
Q-1363 Tag: Regression
       Scale: failing units / offline checks / harness differences
       Meter: full run
       Must: 0   Plan: 0
```
