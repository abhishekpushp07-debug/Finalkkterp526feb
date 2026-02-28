# FE-I1 Metallic Icon Spec

## SVG Technique (no deps, no filters)
Each metallic icon uses:
1. **Base gradient**: `linearGradient` with 5-7 stops (dark edge → mid → highlight → mid → dark edge)
2. **Specular overlay**: White translucent band (`linearGradient` with opacity 0.30 → 0.08 → 0)
3. **Rim stroke**: 0.8px stroke in mid-tone color for depth
4. **Micro shine**: 1-2 small circles (`opacity: 0.12-0.18`) on edges

No SVG blur filters, no canvas, no WebGL.

## Icon Types (6)
| Icon | Shape | Used For |
|------|-------|----------|
| ATM | Rounded rect body + screen + keypad dots + slot line | Financial KPIs (primary) |
| Helmet | Dome shape + visor band | Parties, operational |
| Clipboard | Rect body + top clip + line items | Bills, challans, categories |
| Target | Concentric circles + center dot | Efficiency, ratios, activity |
| Warehouse | Peaked roof + door + window | Sites, site expenditure, stock |
| Alert | Triangle + exclamation | Unchecked, overdue, alerts |

## Metallic Palettes (6, locked)
```
gold:        #4b3700 → #7a5c00 → #d6b35a → #fff2c6 → #d6b35a → #c89a2b → #4b3700
silver:      #2b2b2b → #3c3c3c → #bfc6cf → #ffffff → #bfc6cf → #9aa3ad → #2b2b2b
rose:        #3a171b → #5a2b2f → #d7a0a6 → #fff1f2 → #d7a0a6 → #b97b83 → #3a171b
steel:       #0f141a → #1f2a33 → #7f93a3 → #f5fbff → #7f93a3 → #556a79 → #0f141a
chrome_blue: #050a14 → #0b1a3d → #3c7bd9 → #e9f2ff → #3c7bd9 → #1f4ea3 → #050a14
emerald:     #02140c → #05311f → #2bbf87 → #eafff6 → #2bbf87 → #159a68 → #02140c
```

## Deterministic Mapping (kpi_key → icon + palette)
Each KPI has a hardcoded entry in `ICON_REG`:
- Financial cards: ATM icons (gold, rose, chrome_blue, silver, emerald, steel)
- Operational: Warehouse (emerald, silver), Helmet (chrome_blue), Clipboard (gold, rose, chrome_blue), Alert (rose, steel), Target (chrome_blue, emerald)
- Ad-Hoc: ATM (chrome_blue, silver, gold, steel), Alert (gold, rose, steel), Target (gold), Clipboard (emerald, silver)

At least 5 palettes visible in any single tab view.
