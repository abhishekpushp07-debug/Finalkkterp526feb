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
