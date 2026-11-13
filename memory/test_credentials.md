# Preview test access — 2026-10-24

Existing authentication uses company code + phone; no password is requested by current login API/UI. Old `password123` documentation is obsolete.

| Purpose | Company code | Phone | Status |
|---|---|---|---|
| Preserved journey owner | GC0001 | 9000000001 | Approved owner preserved; API login verified in iterations 89/90 |
| Existing second-company owner / isolation probe | XX0000 | 1 | Approved owner preserved; API login verified in iterations 89/90 |

CEO credentials are in existing environment variables CEO_PHONE/CEO_CODE. Do not copy their values to reports. Production user from old handoff is not present in the current preview and is not used in this campaign.

Append actual new limited-role staff company codes/phones when signup succeeds. Never store bearer tokens, signing keys or object-storage keys here. All new accounts must be labeled fictional preview test identities and created via normal signup/approval APIs. Preserve existing owners and company access during reset.

## Connected journeys signups (2026-10-24, fictional preview identities)

| Name | Company code | Phone | Role intent | Signup/API status |
|---|---|---|---|---|
| Meera Accountant | GC0001 | 9000000102 | Accountant | Signed up and approved |
| Iqbal Checker | GC0001 | 9000000103 | Checker | Signed up and approved |
| Ravi Supervisor | GC0001 | 9000000104 | Supervisor | Signed up and approved |
| Nisha Supervisor | GC0001 | 9000000105 | Supervisor | Signed up and approved |
| Mohan Storekeeper | GC0001 | 9000000106 | Storekeeper | Signed up and approved |
| Kavita Cashier | GC0001 | 9000000107 | Cashier | Signed up and approved |
| Dev ReadOnly | GC0001 | 9000000108 | Read-only | Signed up and approved |

## Iteration 90 role assignment + API verification (non-destructive)

| Name | Phone | Designation assigned via API | Site scope | API-tested status |
|---|---|---|---|---|
| Meera Accountant | 9000000102 | CJ90_Accountant | Global | Login + /auth/me PASS; bill restore + negative edit rejection PASS |
| Iqbal Checker | 9000000103 | CJ90_Checker | Global | Login + /auth/me PASS |
| Ravi Supervisor | 9000000104 | CJ90_Supervisor_A | Site-A only (`14603a2b-a620-4700-a858-2c0bece7c668`) | Login + site-scope deny tests PASS; auth cache invalidation PASS |
| Nisha Supervisor | 9000000105 | CJ90_Supervisor_B | Site-B only (`bffcc701-751e-450d-98af-238d9f50addd`) | Login + site-B write PASS |
| Mohan Storekeeper | 9000000106 | CJ90_Storekeeper | Global | Login + /auth/me PASS |
| Kavita Cashier | 9000000107 | CJ90_Cashier | Global | Login + /auth/me PASS (non-admin) |
| Dev ReadOnly | 9000000108 | CJ90_ReadOnly | Global | Login + /auth/me PASS; write denied PASS (non-admin) |

## Clean story JO2026 test identities (fictional preview)

| Name | Company code | Phone | Role intent | Signup/API status |
|---|---|---|---|---|
| Arjun Fictional Journey | JO2026 | 9000000201 | owner | created/reused via API |
| Meera Accountant | JO2026 | 9000000202 | accountant | created/reused via API |
| Iqbal Checker | JO2026 | 9000000203 | checker | created/reused via API |
| Ravi Supervisor | JO2026 | 9000000204 | supervisor_a | created/reused via API |
| Nisha Supervisor | JO2026 | 9000000205 | supervisor_b | created/reused via API |
| Mohan Storekeeper | JO2026 | 9000000206 | storekeeper | created/reused via API |
| Kavita Cashier | JO2026 | 9000000207 | cashier | created/reused via API |
| Dev Auditor | JO2026 | 9000000208 | auditor | created/reused via API |

## Capacity fixture identities (2026-10-24, synthetic load-only)

| Name | Company code | Phone | Role intent | Signup/API status |
|---|---|---|---|---|
| Load Owner (synthetic) | LO2600 | 9000999000 | owner | Signed up via API for capacity fixture |

- Load user phone pattern (synthetic only): `9002600XXXX` where `XXXX` is zero-padded index `0001..2000`.
- These identities are isolated for capacity fixture data only and must not be reused for JO2026/GC0001/XX0000 flows.


## Iteration 103 auth/signup regression identities (fictional preview)

| Name | Company code | Phone | Role intent | Signup/API status |
|---|---|---|---|---|
| Owner IG | TE4676 | 9335430810 | owner | Company signup + login + /auth/me PASS |
| Emp Pending | TE4676 | 9387753503 | non-admin employee | Employee signup pending PASS → approved via /api/users/approve → login + refresh + /auth/me PASS |


## Iteration 103 UI auth journey identities (fictional preview)

| Name | Company code | Phone | Role intent | Signup/API status |
|---|---|---|---|---|
| Owner 7134 | TE7134 | 93456713401 | owner | Company signup success-screen+copy+continue PASS; login/relogin PASS |
| Emp Flow3 | TE7134 | 934567724422 | non-admin employee | Signup pending PASS; pending login 403 PASS; owner approval via /api/users/approve PASS; login+refresh+/auth/me PASS (designation: Accounts Manager) |


## Auth regression reruns (fictional preview only)

| Name | Company code | Phone | Role | Status |
|---|---|---|---|---|
| Owner OW | TE1475 | 9396144511 | owner | Created through preview signup API |
| Emp Pending | TE1475 | 9376129975 | non-admin employee | Approved via official API |
| Mobile Emp | TE1475 | 9394308105 | non-admin employee | Pending; created by iteration104 mobile UI test, confirmed through scoped read-only lookup |

## Iteration 105 auth/signup verification identities (fictional preview)

| Name | Company code | Phone | Role intent | Signup/API status |
|---|---|---|---|---|
| Iter105 Owner | IT5105 | 9348751676 | owner | Company signup UI success; continue to dashboard verified |
| Iter105 Mobile Preview Emp | TE1475 | 9348749539 | non-admin employee | Join Team UI submit with spaced/lowercase code succeeded; login returns pending approval |

## LIVE test accounts (2026-10-25, fictional production identities)

| Name | Company code | Phone | Role intent | Signup/API status |
|---|---|---|---|---|
| TEST LIVE OWNER 106 | ZZ3639 | 9792953639 | owner | LIVE company signup + /auth/me + logout/relogin/refresh PASS |
| TEST LIVE EMP 106 | ZZ3639 | 9892953639 | non-admin employee | LIVE Join Team pending PASS; pending login 403 PASS; approved via /api/users/approve with non-admin designation Accounts Manager; login + /auth/me + refresh PASS |

These LIVE identities are an isolated labelled signup-verification company, NOT the
24-person story dataset. No password is used. Iteration107 created no identities.
Main live mobile menu/logout passed once normally; testing-agent runs reported
intermittent menu clicks. Preview mobile hardening now passes5/5 standard-click
open/close cycles+logout; it is not yet published. Do not describe live mobile
reliability as fully verified or import JO2026/LO2600 into production.

## Iterations116–119 (preview only)
- Reused existing XX0000 owner phone `1`, and actual JO2026 actors for read-only regression; no password required by current existing auth.
- No permanent auth accounts/credentials created or changed. PHAUD staff records are business parties/payroll records, not login users.
- A tester initially inserted temporary T117 fake-company user fixtures; tests now use in-memory actors only and no auth account provisioning. Do not seed those as real users or copy them into production.


## Iteration 126 RBAC preview identity (fictional)

| Name | Company code | Phone | Role intent | Signup/API status |
|---|---|---|---|---|
| RBAC126 Employee | XX0000 | 9000000126 | non-admin employee for RBAC zero-access verification | Signed up via `/api/auth/signup/employee` and approved via `/api/users/approve` with non-admin designation |

### Verification state — 2026-10-26 (iterations136–138)
- No new accounts, passwords or login tokens were created/persisted as credentials.
- Existing RBAC126 Employee temporary direct grants, role IDs and assigned site IDs
  were restored to empty after real role/site-scope checks and the final141-pass bundle.
- Company-code+phone login remains unchanged; there is no password for these users.
- PHAUD138 is a closed zero-drawdown loan fixture, NOT a new user/account. See
  `/app/test_reports/phaud138_permissions_manifest.json`; never reopen/recreate.
- Test helpers cache real sessions only in memory and pace cache-miss logins9.2s.
  Never relax actual auth limits, spoof request IPs, or persist bearer tokens to run tests.

### Final verification state — 2026-10-26 (iterations139–150)
- Same existing accounts, unchanged company-code/phone login; no new credentials.
- Confirmed actual `user_has_roles.role_ids=[]`,
  `user_has_direct_permissions.permission_keys=[]` and users.assigned_site_ids=[]
  for RBAC126 Employee after final tests. Do NOT infer grants from fields on users;
  grant documents live in those separate tenant-scoped collections.
- All PHAUD144/145/146/147 permission BG fixtures are CLOSED/zerocharges; personal
  PHAUD144 saved filter deleted. Do not reopen/recreate financial sources to run
  read-only regressions. Manifest `/app/test_reports/phaud146_147_permissions_manifest.json`.
- Current preview frontend serves `build` via static_server.mjs. After UI edits,
  `yarn build` and verify new served asset hash before testing; do not clear cache
  or broaden grants to compensate for testing an older bundle.

## Iteration 175 full175 fictional company (preview)

| Name | Company code | Phone | Role intent | Signup/API status |
|---|---|---|---|---|
| Full175 Owner | FU1750 | 9017532522 | owner | Signed up via `/api/auth/signup/company`; login verified |


### Iteration 176 full175 role actors (preview)

| Name | Company code | Phone | Role intent | Signup/API status |
|---|---|---|---|---|
| F175 site_a_viewer | FU1750 | 9017532602 | site-scoped viewer A | Login and scoped reads verified; opposing-site requests denied in final WP/Quick regressions |
| F175 site_b_viewer | FU1750 | 9017532603 | site-scoped viewer B | Login/scoped WP reads and opposing-site denial verified |
| F175 read_only | FU1750 | 9017532604 | read-only actor with SiteA report access | Login and scoped report reads200 verified; writes denied. This is NOT a no-permission actor. |
| Full175 payroll staff master | FU1750 | 9017532601 | salary staff master | Created via `/api/salary-v2/staff` |

### 2026-10-28 verification guidance
- No credentials or grants changed in the final read-only verification. Use the existing company-code/phone login, with `/app/backend/tests/auth_session_helper.py` and paced in-memory sessions.
- Do not infer permissions from a role name, and never broaden grants or bypass rate limits for a test. Native role grants live in their tenant-scoped grant collections.
- Final evidence: `/app/test_reports/iteration_186.json`, XML files `iteration188_q09_q16_focused.xml` and `iteration188_prior22_batch.xml`.

## Speed-work write probe company (2026-11-13, fictional preview only)

| Name | Company code | Phone | Role intent | Status |
|---|---|---|---|---|
| Perf Probe Owner | PE9301 | 9093010001 | owner | Created via signup API by tests/perf/write_probe.py; has "Perf Site" + "Perf Supplier". Use THIS company for any new save/write tests — never write into FU1750 (Batch1/2 fixture journals). |
| Full175 Owner (read-only use) | FU1750 | 9017532522 | owner | Read/GET checks only |
