# Authorized live auth verification — blackbox checkpoint 2026-10-25

## Latest result (supersedes waiting-only instructions below)
- Live bundle main.5c3a4705.js; iteration106 real company/employee signup, pending403,
  approval, login/me/refresh, code confirmation and normalization PASS;3/3 API tests.
- Exactly one labelled LIVE TEST company ZZ3639; owner9792953639 and approved
  nonadmin employee9892953639. Both documented in memory/test_credentials.md.
  Do not create more live test companies for retesting.
- Mobile regular-click evidence mixed (iterations106/107 vs main fresh-context PASS).
  Preview-only mobile layers/navigation hardened and5/5 standard-click cycles+logout
  passed. This change is NOT published/live-verified; JS click is not acceptance.
- Deployer cannot read internal production state in this fork due job mapping;
  blackbox success does not prove pipeline status. No new deploy dispatched.
- Backup/reset security guards added after live tests are also preview-only.

## User authorization
User explicitly selected **Publish aur live test karo**. Allowed: publish tested
auth fixes to Sitepe.app and create an isolated clearly labelled TEST company/users
to verify signup/login. NOT allowed: changing existing companies/users, importing
JO2026/LO2600 or2million fixtures, resets, billing/payment actions or production
configuration/secret changes.

Deployment already dispatched ONCE, queued/running; reference
`0386b5e4-8ca9-41c2-9d34-4be9c1d3b26e`. Wait for completion notification; do not
dispatch another deployment or poll repeatedly. A readiness PASS is not proof of
this publication or live user flows.

## Required testing_agent work after deployment completion
1. Target **https://sitepe.app**, not preview. Canonical hostname is
   ceo-auth-refactor.emergent.host; production RCA verified both are same backend.
   www redirects to Sitepe.app. Confirm new auth inputs/test IDs and6-character
   normalization (old live bundle was main.a8dc2a89.js; build hash may change).
2. Browser viewport1920x800 and390x844. Test `'  xx1234  '` input normalization
   without submitting fake credentials. Native maxlength must not discard digits.
3. Create ONE clearly labelled TEST company using the real Company Signup UI;
   choose an unused code/fictional phone. On code/phone collision choose another,
   NEVER alter an existing record. No SMS/email/payment integration is involved.
4. Record actual company code/phone immediately under a separate **LIVE test
   accounts** heading in memory/test_credentials.md. No JWT/signing keys stored.
5. Verify displayed generated code remains visible until explicit Continue;
   Continue → dashboard → /auth/me correct company/owner. Logout and login with
   same code/phone via Enter; refresh; navigate; confirm stable authenticated state.
6. Create ONE new labelled TEST employee under only that test company. Join Team
   accepts full spaced/lowercase code, sends full6-character value, shows pending
   approval. Login while pending returns403. Record phone/status immediately.
7. Approve only this employee through official UI/API as that newly created owner,
   using a nonadmin designation. Login/refresh/me confirms correct tenant and role.
8. Preserve existing live data. Do not delete even the newly created test company
   after the run; user may need verified credentials to inspect it. Document it as
   empty signup-verification data, NOT the24-person story dataset.
9. Optional controlled503/network fault interception for session recovery uses
   MOCKED response ONLY in browser test context; no real service outage. Route/token
   must survive, real Retry restore same identity, real invalid token401 clear it.
10. Respect real rate limits. No forged IPs, bypass flags, repeated load, or
    production data edits. Capture exact failures and delegate production-only
    symptoms to deployer debug if necessary.
11. Only a testing_agent report establishes live verification. Main must read report,
    fix/verify reported bugs, update PRD and credentials. Do not call the entire ERP
    or2000-user capacity certified. Date-scoped journey checks/storage/capacity work
    remains separate.

## Existing evidence
Preview iteration104:13/13 backend auth/CORS/approval tests pass. Preview iteration105:
3/3 targeted backend tests and desktop/mobile normalization/signup/login/recovery
checks pass. Real happy APIs; only error-path interception MOCKED. Production data
has no JO2026/LO2600 accounts—earlier credentials were preview-only.