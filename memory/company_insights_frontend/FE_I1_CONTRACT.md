# FE-I1 Contract: Company Insights UI Shell

## Date: 2026-02-28

## Scope
Pure UI shell for Company Insights — 3 tabs, 41 KPI cards, metallic icons. Zero API calls.

## Entry Point
- Existing `/dashboard` route with `?insights=1` URL param
- NO new route, NO new nav entry
- Lazy-loaded via `CompanyInsightsShell` in DashboardPage

## Files Changed
| File | Change |
|------|--------|
| `frontend/src/pages/CompanyInsightsPage.js` | Complete rewrite: removed all API calls, lucide imports; replaced with pure static shell + inline SVG metallic icons |
| `frontend/src/pages/DashboardPage.js` | Added `useSearchParams`, lazy import of CompanyInsightsShell, `?insights=1` gating (9 lines) |

## Files NOT Changed
- `backend/` — zero backend changes
- `App.js` — no new routes
- `package.json` — no new deps
- `feature_flags.py` — flags remain DISABLED

## What FE-I1 Includes
- 3 tabs: Financial (13), Operational (17), Ad-Hoc (11)
- 41 KPI cards with deterministic theme mapping (pastel gradients, colored badges)
- 6 metallic icon types: ATM, Helmet, Clipboard, Target, Warehouse, Alert
- 6 metallic palettes: gold, silver, rose, steel, chrome_blue, emerald
- All values show "--" (placeholder)
- "Tap for details" on each card
- Section labels: "SHELL" or "COMING SOON" badges
- Close button returns to `/dashboard`
- Footer: "v1 shell · 0 DB queries · Static UI"

## What FE-I1 Does NOT Include
- NO API calls (zero network requests to insights endpoints)
- NO data wiring (all "--" placeholder values)
- NO new routes or nav items
- NO new dependencies
- NO enabled feature flags
- NO backend changes

## Metallic Icon System
| Palette | Edge | Mid | Highlight | Used By |
|---------|------|-----|-----------|---------|
| gold | #4b3700 | #d6b35a | #fff2c6 | Revenue, Payables, Avg Bill, Challans, Advance |
| silver | #2b2b2b | #bfc6cf | #ffffff | Receivables, Transfers, BG Amount, Inactive Sites |
| rose | #3a171b | #d7a0a6 | #fff1f2 | Expenditure, Pending, Unchecked Bills, Overdue |
| steel | #0f141a | #7f93a3 | #f5fbff | Payments, Other Cost, Security Deposit, Cash Burn |
| chrome_blue | #050a14 | #3c7bd9 | #e9f2ff | Net Position, Bills, Parties, Activity, Stock |
| emerald | #02140c | #2bbf87 | #eafff6 | Cash in Hand, Active Sites, Efficiency, Conversion |

SVG technique: linearGradient (5-7 stops) + specular overlay (white translucent band) + rim stroke + micro shine circles. No filters, no blur, no canvas.
