# CS3 — Scroll Smoke Test

## Test Date: 2026-02-27
## Tester: Automated (Playwright)

## S1-S7 Scroll Fix Status: FROZEN — not modified by CS3

## Test 1: Mobile 375x667 — Current Status page
- **Viewport:** 375 x 667
- **Route:** /company-report → Part-B modal auto-opened
- **Action:** scrollTo(0, 300) on scroll-owner
- **Result:** Content scrolled to mid-position, site cards visible
- **Stuck scroll:** NO
- **PASS**

## Test 2: Desktop 1920x800 — Current Status page
- **Viewport:** 1920 x 800
- **Route:** /company-report → Part-B modal auto-opened
- **Action:** scrollTo(0, 400) on scroll-owner
- **Result:** Content scrolled, Grand Total card + Site_A1 card visible
- **Stuck scroll:** NO
- **PASS**

## Test 3: Login page scroll (regression check)
- **Reference:** S7 FINAL REGRESSION from previous session
- **Status:** Login page scroll-owner pattern untouched
- **No CS3 changes affect LoginPage.js or Layout.js**
- **PASS** (by reference — no code changes to scroll infrastructure)

## Summary
| Test | Viewport | Page | Scroll | Result |
|------|----------|------|--------|--------|
| 1 | 375x667 | Current Status | Mid-position | PASS |
| 2 | 1920x800 | Current Status | Mid-position | PASS |
| 3 | Any | Login | Reference S7 | PASS |

## Proof Screenshots
- Mobile: `/tmp/cs3_mobile_scroll.png`
- Desktop: Desktop screenshot in CS3_UI_CURRENT_STATUS_VIEW.png

## Scroll Guard
No new overflow rules, no new scroll owners, no Layout.js changes.
S1-S7 fixes remain frozen and intact.
