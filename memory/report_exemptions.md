# Report Shell Exemptions Register

> Pages listed here are EXEMPT from the `report_shell_guard.py` CI gate.
> Every entry requires a reason. Guard will fail on undocumented exemptions.

## Exempt Pages

| ID | page_file | Route | Reason | Approval | Revisit |
|---|---|---|---|---|---|
| EX-RP-001 | ReportsHubPage.js | /reports/hub | Navigation hub only — no individual report logic | AUTO | Phase 3 |
| EX-RP-002 | ReportsPage.js | /reports/old | Legacy page, not actively used | AUTO | Phase 3 |

## Reason Codes

| Code | Meaning |
|---|---|
| NAV_ONLY | Page is pure navigation/hub, no report execution |
| LEGACY | Old/deprecated page, not actively used |
| SPECIAL | Special-purpose page with non-standard layout (requires separate review) |
| AUTO | Auto-exempted during initial rollout |
