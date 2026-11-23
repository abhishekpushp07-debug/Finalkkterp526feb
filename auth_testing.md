# SitePe authentication regression plan

Preserve the existing company-code + phone JWT contract. The generic auth playbook
was consulted; email/password, new signing keys, automatic admin seeding, and a
provider migration are NOT applicable to this bug fix.

Current contract (not a new generic email/password policy): JSON JWT + explicit
Authorization: Bearer, stored by the existing web client; no app session cookie.
CORS is therefore non-cookie credential mode. Existing auth limiter allows10
attempts/60s per process/IP, then300s lockout; it is NOT a5-failure account lock.
Test this actual contract deterministically, without hammering live endpoints.
Cross-worker/persistent limiting and a cookie/CSRF migration are separate security
design work, not silently added requirements for this registration bug fix.

1. Read memory/test_credentials.md. Use preview's REACT_APP_BACKEND_URL and existing
   MONGO_URL/DB_NAME/JWT_SECRET_KEY. Never print tokens/keys or alter environment files.
2. Production RCA: sitepe.app and canonical host share the same release. JO2026 /
   LO2600 preview accounts are absent on production;401 is expected. Do not migrate
   data or create production users without explicit approval.
3. Reproduce Join Team code truncation (old maxLength4 vs backend AA0000). Test both
   390x844 and1920x800, including keyboard typing, lowercase and whitespace paste.
4. In a NEW labeled preview test company only: create company → see/save its exact
   six-character code → explicit continue → authenticated dashboard → logout →
   login with same code/phone → refresh → /auth/me confirms same tenant.
5. Join Team with a new test employee: correct six-character code reaches backend,
   pending approval is visible; login must remain403 until approved. Then approve
   as that test company's owner and verify read-only employee login/tenant scope.
6. Keep all new test phone/code credentials in memory/test_credentials.md. Never
   mutate JO2026/LO2600 stories or production records for these tests.
7. Error cases: duplicate code/phone, wrong credentials, incomplete code,422 detail
   arrays, transient5xx and cancelled/stale session checks. Error rendering must
   remain readable and never crash React or erase a newer authenticated session.
8. Session requests must not share page-cancellation/deduplication promises. Real
   server session/tenant validation remains mandatory. Fault-path mocks are tests
   only; successful company/employee signup/login must be exercised on real APIs.
9. Observe login/signup rate limits; no IP spoofing, rate-limit disabling, forced
   approval, cache-clearing advice, or blanket success claims. After fixes call
   testing_agent; only its verified results count. Preview success is NOT live
   success until the tested code is explicitly published and live verified.

## 2026-11-23 change: login request has a 20 s time limit (frontend only)
File: `frontend/src/context/AuthContext.js` -> `login()` passes `{ timeout: 20000 }`. Nothing changed on the server, in tokens or in sessions.
Check, in preview only:
a. Normal login (NI0901 / 9111100901) -> `/dashboard`, toast "Welcome back!".
b. Wrong company code or phone -> the server's own message in `login-error`; Sign In usable again.
c. Server gives no answer (browser test routes `**/api/auth/login` so it never responds) -> after about 20 s `login-error`
   shows "Unable to reach the server. Please try again." and `login-submit` is enabled again. Before this change it kept spinning.
d. A saved valid token still opens the app; logout returns to `/login`.
UI automation: `page.keyboard.type` and `page.fill` both work on `login-company-code` and `login-phone`.
