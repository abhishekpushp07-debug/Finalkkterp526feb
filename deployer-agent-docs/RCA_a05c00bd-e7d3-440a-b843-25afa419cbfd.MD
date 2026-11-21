# RCA — Employee stays "pending" / cannot log in after Super-Admin approval

## Scope corrections (identity resolution)
- **Company**: the code is **`EG9708`**, not EG9706 (owner misremembered). `db.companies` id = `1d54d53f-ed4e-487f-94a8-04c3df9860e3`, name "e.g.KKT Construction". No company with code 9706 exists.
- **Employee**: `db.users` id = `42ed1380-e004-4a15-9d27-8845088a7d0e`, name **ABHIS**, phone `7004186276`, company_id matches EG9708. **Only one** user has this phone (no duplicate across companies).
- **Approver**: ANIT KUMAR PANDIT, user id `b5652f84-ca47-44c9-a789-64d50a6372ec` (the actor in every audit row / access-control call below).

## The blocking field
`db.users` for ABHIS:
```
status: "pending"      <-- THIS is the activation gate, never cleared
access_revision: 1     (bumped 0 -> 1)
rbac_version: 2, is_owner: false, password_hash: ""
created_at: 2026-11-21T15:59:33 (actor public_workflow = self-signup)
updated_at: 2026-11-21T16:00:02
```
There are NO `is_active / is_approved / approved_at / approved_by / is_super_admin / is_admin / role_ids / permission_keys` fields on the user doc in this schema — role/permission state lives in `user_has_roles` + `user_has_direct_permissions`, and the activation gate is the single `status` string. There is also no `signup_requests / join_requests / pending_employees / employee_signups` collection — self-signup (`POST /api/auth/signup/employee`) writes the user straight into `db.users` with `status:"pending"` (code routers/auth.py:170), so the pending user IS the request.

## What actually happened (audit + logs, 2026-11-21 ~15:59–16:00)
1. 15:59:33 — ABHIS self-registers → user created `status:"pending"` (audit actor `public_workflow`).
2. 16:00:02–03 — Anit grants **Super Admin via the Access Control screen**:
   - `PUT /api/access-control/users/42ed1380…` → **200 OK**
   - Creates `user_has_roles` = `["1d54d53f…:super_admin"]` (updated_by = Anit), creates `user_has_direct_permissions` (permission_keys: []), and bumps `access_revision 0→1`.
   - **Audit `changed_fields` for the user doc on this call shows ONLY `access_revision` and `updated_at` — `status` was NOT touched and stayed `"pending"`.**
3. Anit also repeatedly tried the **Approve screen**: `POST /api/users/approve` → **409 Conflict** every time (log shows ≥8 such 409s, body 70B/95B).
4. ABHIS's every login → `POST /api/auth/login` → **403 Forbidden** (body 54B). (A few 401s = wrong/empty credential attempts; the 403s are the real wall.)

## Root cause (proven in source — backend/routers/auth.py)
Two code paths, and the only two that could help contradict each other:

- **`POST /api/users/approve` (the only path that sets `status:"approved"`, lines 398–427)** refuses privileged designations:
  ```
  if designation.get("name","").lower() == "super admin" or designation.get("is_admin"):
      raise HTTPException(409, "Approve without privileged designation; assign access explicitly in Access Control")
  ```
  → This is exactly the **409** Anit hit when approving ABHIS with the **Super Admin** designation. By design, Super Admin is never granted here.

- **The Access Control path (`PUT /api/access-control/users/{id}`, 200)** — the path the code tells you to use for Super Admin — assigns roles + direct permissions and bumps `access_revision`, but **never writes `user.status`** (confirmed: no status write in access_control/service.py user-grant flow, and the audit diff proves status untouched).

- **Login gate (lines 229–230):**
  ```
  if user["status"] == "pending":
      raise HTTPException(status_code=403, detail="Your account is pending approval by admin")
  ```

**Net gap:** To grant Super Admin you are forced into Access Control (Approve refuses it with 409), but Access Control never clears `status:"pending"`. So a user whose only approval is a Super-Admin grant via Access Control is permanently stuck in `pending` and is blocked at login with 403 "Your account is pending approval by admin". Role + permissions are correctly attached; the account activation state simply never flips.

## Fix
### Code (E1) — root cause
Close the gap so granting access via Access Control also activates the account. Preferred: in the Access Control user-grant handler (`PUT /api/access-control/users/{id}` in backend/access_control), when a role/permission grant is applied to a user whose `status` is `"pending"`, also set `status:"approved"` (+ `approved_by`, `approved_at`) and `auth_cache_invalidate(user_id)`. (Alternative: allow `POST /api/users/approve` to accept the Super-Admin case and perform the activation while delegating the privileged role to Access Control.) Either way, a Super-Admin-via-Access-Control user must end up with `status != pending`.

### User — immediate unblock (no code change, no data edit by me)
Anit can activate ABHIS right now using the supported two-step sequence:
1. On the **Approve** screen, approve ABHIS with any **non-privileged** designation/role (NOT "Super Admin") → this returns 200 and sets `status:"approved"`, so login works.
2. Then on the **Access Control** screen, grant the **Super Admin** role (as already done).
This clears `pending` without touching Super Admin on the approve call.

## Not changed
No production data was modified (read-only RCA).
