# FE-I1.1 Contract: Icon Policy Update

## Date: 2026-02-28

## Scope
Update icon system: metallic icons ONLY for summary sections, abstract geometric icons for KPI sections. Helmet icon banned.

## Files Changed
| File | Change |
|------|--------|
| `frontend/src/pages/CompanyInsightsPage.js` | Removed IconHelmet. Added 8 abstract icon components. Split ICON_REG into ICON_REG_METALLIC (summary) + ICON_REG_ABSTRACT (KPI). Updated InsightCard + SectionBlock to pass `isSummarySection` flag. |

## Files NOT Changed
- `backend/` — zero backend changes
- `App.js` — no changes
- `DashboardPage.js` — no changes
- `package.json` — no new deps

## Icon Policy

### Summary Sections (metallic icons)
| Section | KPIs | Icon Types Used |
|---------|------|-----------------|
| financial_summary (3) | total_revenue, total_expenditure, net_position | ATM (gold, rose, chrome_blue) |
| operational_summary (8) | active_sites...last_activity_days | Warehouse, Target, Clipboard, Alert |
| adhoc_summary (5) | retention_money...overdue_bills_count | ATM, Alert |
**Total**: 16 cards with metallic icons

### KPI Sections (abstract icons)
| Section | KPIs | Icon Types Used |
|---------|------|-----------------|
| financial_kpis (10) | outstanding_payables...other_cost_total | SolidRing, Star5, Rhombus, Cube, Infinity, Spark, Wave, TriStack |
| operational_kpis (9) | avg_payment_days...challan_conversion_rate | Rhombus, Cube, Infinity, Spark, Wave, TriStack, SolidRing, Star5 |
| adhoc_kpis (6) | interest_accrued...month_on_month_change | SolidRing, Infinity, Spark, Wave, TriStack, SolidRing |
**Total**: 25 cards with abstract icons

### Abstract Icon Set (8 shapes)
1. **SolidRing** — double concentric circles
2. **Star5** — 5-point star
3. **Rhombus** — rotated diamond with inner highlight
4. **Cube** — isometric hexagonal cube
5. **Infinity** — infinity loop
6. **Spark** — 4-point starburst
7. **Wave** — double wave lines
8. **TriStack** — overlapping triangles

All icons: bold stroke, card accent color, consistent 32px size, subtle highlight circles.
Deterministic mapping: `kpi_index % 8` selects from set.

### Banned
- IconHelmet: component DELETED, zero references remain.
