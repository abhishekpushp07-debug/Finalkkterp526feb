# Stage 1 — Scroll Debug Instrumentation Contract
# PATH: /app/memory/frontend/scroll_fix/S1_CONTRACT.md

## Purpose
Stage 1 instrumentation ONLY. Adds a debug banner that exposes computed scroll state.
ZERO behavior changes to existing layout, scrolling, CSS, routing, or UI.

## How to enable
Append `?debugScroll=1` (or `?debugScroll=true`) to any URL.
Without the query param, the component returns null and does NOTHING (no effects, no DOM, no listeners).

## What it prints
```
body ovY:{value} pos:{value} | html ovY:{value} | root ovY:{value} pos:{value} rootH:{px}
main({tag}) ovY:{value} | mainH:{px} scrollH:{px} clientH:{px}
innerH:{px} docH:{px}
overlay: display:{value} pointer:{value} z:{value}   ← only if overlay detected
```

### Fields captured
| Field | Source | Description |
|-------|--------|-------------|
| bodyOvY | getComputedStyle(document.body).overflowY | Body overflow-y |
| bodyPos | getComputedStyle(document.body).position | Body position |
| htmlOvY | getComputedStyle(document.documentElement).overflowY | HTML element overflow-y |
| rootOvY | getComputedStyle(#root).overflowY | React root div overflow-y |
| rootPos | getComputedStyle(#root).position | React root div position |
| rootH | #root.getBoundingClientRect().height | React root height in px |
| mainTag | <main> or [data-scroll-owner] tag name | Scroll owner candidate tag |
| mainOvY | getComputedStyle(main).overflowY | Main element overflow-y |
| mainH | main.getBoundingClientRect().height | Main element height |
| mainScrollH | main.scrollHeight | Main element scroll height |
| mainClientH | main.clientHeight | Main element client height |
| innerH | window.innerHeight | Viewport inner height |
| docH | document.documentElement.clientHeight | Document client height |
| overlay | .modal/.dialog/.overlay or [data-overlay=true] | Blocking overlay detection |

## Safety statement
- Prints ONLY CSS computed values and DOM dimensions
- NO PII: no tokens, no phone, no company name, no API payloads
- `pointerEvents: 'none'` on banner — cannot intercept clicks
- No new dependencies added
- Gated: zero runtime cost when disabled

## Files modified
1. NEW: `frontend/src/components/ScrollDebugBanner.js` (83 lines)
2. EDIT: `frontend/src/App.js` (+1 import line, +1 mount line)
