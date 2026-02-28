# Site Lifecycle V1 — API Contract

## Site Fields (added)
| Field | Type | Default | Description |
|-------|------|---------|-------------|
| status | enum: `active`, `inactive`, `archived` | `active` | Site lifecycle state |
| inactivated_at | ISO8601 string or null | null | Timestamp when site was deactivated |
| archived_at | ISO8601 string or null | null | Timestamp when site was archived |
| status_reason | string | "" | Reason for last status change |

## Status Transitions
```
active → inactive
inactive → active
inactive → archived
archived → inactive
```
OFFICE sites cannot transition away from `active`.

---

## API: GET /api/sites

### Request
```
GET /api/sites?include_inactive=true&include_archived=true
Authorization: Bearer <token>
```

### Query Parameters
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| project_id | string | null | Filter by project |
| status | string | null | Exact status filter (overrides include_* params) |
| include_inactive | bool | false | Include inactive sites (only when flag ON) |
| include_archived | bool | false | Include archived sites (only when flag ON) |

### Response (flag ON, include_inactive=true)
```json
{
  "sites": [
    {
      "id": "f466c9a4-36bd-5f50-b8a5-2d52f20cab57",
      "name": "SITE_A1 (Civil)",
      "code": "A1",
      "status": "inactive",
      "inactivated_at": "2026-02-28T17:56:24.335207+00:00",
      "status_reason": "P2 proof test",
      "is_office": false,
      "company_id": "d584ffa5-...",
      "project_name": "Golden Construction Project"
    },
    {
      "id": "6e880703-...",
      "name": "SITE_A2 (Finishing)",
      "status": "active",
      ...
    }
  ]
}
```

---

## API: PUT /api/sites/{site_id}/lifecycle

### Request
```
PUT /api/sites/{site_id}/lifecycle
Authorization: Bearer <token>
Content-Type: application/json

{
  "new_status": "inactive",
  "reason": "Project phase completed"
}
```

### Success Response (200)
```json
{
  "message": "Site status changed to 'inactive'",
  "site_id": "f466c9a4-36bd-5f50-b8a5-2d52f20cab57",
  "previous_status": "active",
  "new_status": "inactive"
}
```

### Error Responses
- 400: Flag disabled, invalid status, invalid transition, office site
- 404: Site not found

---

## Tenant Safety
- All queries include `company_id` from authenticated user's JWT
- `PUT lifecycle` validates `site.company_id == user.company_id`
- `GET /api/sites` scoped to `user.company_id`
- Proven: Company 0002 cannot see Company 0001's inactive sites
