# Ledger Layout Spec — After Rebuild

## Layout Structure
```
Page (full width)
├── Header Card        — Title + Export (Excel/PDF) only when ledger loaded
├── Filter Card        — Single compact row, wraps on mobile
│   ├── Row 1: [ServerSelect Party] [MultiSelectDropdown Sites] [DateDropdown] [Apply] [Reset] [Advanced▼]
│   └── Row 2 (if Advanced open): [Party Type select] 
│   └── Date range chip (active dates shown as badge)
├── Empty State        — full width (when no party selected)
├── Loading State      — full width spinner
├── Error State        — full width with Retry button
└── Ledger Content     — full width (when loaded)
    ├── Party Header   — green card with party name + type
    ├── KPI Cards      — 4 cards in grid
    ├── Section Label  — "Transactions (N)"
    └── Transaction Table — full width, sticky header
        ├── Opening Balance row
        ├── Transaction rows with React.Fragment + remark sub-row
        └── Closing Balance row (dark purple)
```

## Components Used
| Control | Component | Notes |
|---------|-----------|-------|
| Party   | ServerSelect | Typeahead, endpoint /api/masters/smart/parties, auto-loads on select |
| Sites   | MultiSelectDropdown | Portal-based dropdown, never expanded inline |
| Date    | DateDropdown (custom) | Button → dropdown list of presets, close on select |
| Party Type | HTML select | In Advanced drawer (collapsed by default) |
| Date inputs | HTML input[type=date] | Only visible when Custom selected |

## Key Behavior
- Party selection → auto-load ledger (UX expectation)
- Date/Site/PartyType change → only apply on "Apply" button
- No expanded lists rendered on page (0 items inline)
- Advanced drawer collapsed by default

## Space Usage
- Filter bar: ~52px height (1 row)
- Advanced bar (when open): ~52px height
- Date chip: ~18px height
- Remaining height: ALL for ledger table
