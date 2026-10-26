# RBAC + global history — implementation contract, 2026-10-26

User mission takes priority over paused ERP work. Preserve existing FastAPI/Mongo
and login; Laravel trait intent is implemented as a database mutation adapter,
not a second PHP service. Integration playbook obtained before auth-context work.

## Invariants
- Tenant is derived from validated existing identity, never a client tenant header.
- New employees: zero business permissions even after account approval, until
  explicit role/direct assignment. Existing approved users retain legacy grants
  until an admin explicitly saves their new access; never mass reset them.
- Roles plural, direct grants additive. Catalogue groups module > feature > action;
  group select-all expands explicit leaves, never an implicit mutable wildcard.
- Owner/protected Super Admin always unrestricted within own company. Cannot edit
  protected role, restrict its holder, deactivate/reject it, or grant Super Admin
  from old designation endpoints. Only protected admin manages access.
- Authorization fresh from primary database each request, reused only inside that
  request. No five-minute stale user/permission cache. API guard authoritative;
  frontend hides controls and revalidates on focus/navigation/permission errors.
- Route inventory registers new features automatically; new unmapped business
  routes default to explicit permission, not public access. Explicit health/auth
  and existing platform-CEO boundaries remain separately classified.
- Source/site checks still mandatory; permission does not authorize another tenant.

## Storage and audit
Mongo collections: roles, permissions (new catalogue rows separate from old
company legacy rows), role_has_permissions, user_has_roles,
user_has_direct_permissions. Arrays in relation documents provide one atomic
bounded relationship set per role/user; no duplicate unbounded per-checkbox writes.
Existing designations remain HR metadata/legacy access only until explicit migration.

Global mutation adapter intercepts insert/update/replace/delete, including bulk
variants, records redacted first-before/final-after and changed_fields with actor,
request ID, peer IP, company, collection/module and stable record ID. Pure reads,
no-op updates, caches, number sequences and audit's own writes are excluded.
Audit persistence is part of existing recoverable save journal for business writes;
failed commands must remove corresponding change records. Preserve old business
audit events; new automatic rows have audit_version=2 to avoid fake duplication in
new timeline. No password/token/key snapshots. No new audit update/delete API.

History controls use source record identity, not page text. Central audit page
admin-only, indexed keyset filters company/user/module/date/record; no full export
without a separate export permission. Whole catalogue/frontend surface coverage
must be inventoried and tested, not inferred from counts.

## Acceptance
Same session grant/revoke; union of two roles + direct grants; role edits immediate;
zero new employee access; cross-tenant rejection; super-admin mutation guards;
view/create/edit/delete/export separation; source-history CRUD old/new diff and
redaction; no view/no-op logs; audit failure rollback; mixed write variants;
desktop/mobile admin tree+save+timeline. Existing financial regression suite kept.

## Paused work
Iteration124 receipts/fuel backend99pass/9skip, but UI bank mapping and review
countdown were blocked. Fixes applied and iteration125_build.log compiled; NOT
yet independently verified when user paused. Resume that UI acceptance after this
mission; then loan/receipt/fuel report migration, remaining originating families,
capacity/private storage blockers. Never label these complete now.