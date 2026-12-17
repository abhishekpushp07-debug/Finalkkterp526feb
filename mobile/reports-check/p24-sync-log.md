# Phase 24 sync log (2026-12-17)
- 06:20 UTC CREATED website company TE0620 "TEST WEB Co 0620", owner "TEST WEB Owner" 7494850620 (user 2312dc91-212f-45d6-b5e7-1ef444d1e477), via website UI signup, preview PIN.
- 06:22 APP JOIN 'TEST APP Join 0622' 7494850621 into TE0620 (user 19fbda55-2f8a-4fb3-858c-78edaa5fddf0), pending
- 06:23 WEBSITE APPROVED TEST APP Join 0622 (designation Accounts Manager; no roles exist in TE0620 so no report right given)
- 06:25 APP (Step Checker 9111107303) FLAGGED ST7301 challan CH00383/2026-27 id 82cee7a3-fc8f-45c0-9826-291554c62857 reason 'TEST E2E p24 app flag' → went to 2nd Opinion
- 06:26 app master add attempt in TE0620 party 'TEST E2E 0627' → refused (party_type missing, ok:false) → NOTHING created.
- 06:27 website preview went to sleep (502 then `emergent-preview-state: static`, /api → 404 page not found). Still asleep at 06:40.
## Not done (blocked by sleeping website backend)
- CH00382/2026-27 (634c7784-49e1-49ac-81be-28dfff3f0a6d) NOT decided on website (still unchecked).
- No master rows created/edited/banded. No account-close request. No sign-out sync test.
## Open sessions / cleanup still owed
- Sessions possibly alive (8h token expiry): TE0620 Owner (app+web), TE0620 TEST APP Join 0622 (app), TE3200 Owner (web), ST7301 Step Checker 9111107303 (app+web). Phones list for ST7301/TE3200 not verified as [] (backend down).
- Residue kept on purpose: company TE0620 'TEST WEB Co 0620' + 2 users; CH00383 flagged (1st opinion, waits in 2nd Opinion for Step Checker Two).
- 06:56 WEBSITE (Step Checker) FLAGGED CH00382 (634c7784) 'TEST E2E p24 web flag' -> app 2nd Opinion shows FLAGGED (card+sheet)
- 06:58 APP added party 'TEST E2E 0658' (8de7a648, supplier) in TE0620; 06:59 WEBSITE saw it + renamed to 'TEST E2E 0658 WEB'
- 07:00 APP banded party 8de7a648 (website API status inactive). 07:00 APP join 0622 asked account close (fc81f784); 07:01 WEBSITE owner approved; app sign-in -> 403 'Aapka account band ho chuka hai'
- 07:01 APP sign-out TE0620 Owner (/sign-out 200) -> website TE0620 tab reload went to /login.
- 07:02 WEBSITE Logout TE3200 Owner -> app TE3200 session reached Darshan after 38 s (401).
## Cleanup 07:03 (website live)
- GET /api/owner-app-links: ST7301 phones [] ; TE3200 phones [].
- /sign-out (everywhere) done for TE3200 Owner, ST7301 Step Checker 9111107303, TE0620 Owner (/auth/me -> 401). TE0620 Join 0622 account is CLOSED (approved). One ST7301 Owner curl session (used only to read phones) left to expire (not signed out everywhere to avoid kicking other users).
- Residue: party 'TEST E2E 0658 WEB' (8de7a648, inactive) in TE0620; CH00382 + CH00383 flagged (1st opinion) in ST7301 2nd Opinion.
