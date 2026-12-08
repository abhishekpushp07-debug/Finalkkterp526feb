# Stage 7 — Final Scroll Regression Pack Contract
# PATH: /app/memory/frontend/scroll_fix/S7_CONTRACT.md

## Test Matrix

| ID | Viewport | Route | What tested | Pass criteria |
|----|----------|-------|-------------|---------------|
| A1 | 375x667 | /login | scroll-owner exists + scrollable | sH>cH, scrollTo works |
| A1b | 375x400 | /login (keyboard) | input visible + scroll works | input visible, sH>cH, scrollTop>0 |
| A2 | 375x667 | /dashboard | main scroll-owner scrollable | sH>cH, scrollTo works |
| A2b | 375x667 | /dashboard mid-scroll | content moved | scrollTo(600) => top>0 |
| B1 | 360x800 | /login | Android viewport scroll | sH>cH, scrollTo works |
| B2 | 360x800 | /dashboard | Android dashboard scroll | sH>cH, scrollTo works |
| C1 | 1920x800 | /dashboard | Desktop initial | sH>cH, scrollTo works |
| C2 | 1920x800 | /challans | Nav + scroll | sH>cH, scrollTo works |
| C3 | 1920x800 | /bills | Nav + scroll | sH>cH, scrollTo works |
| C4 | 1920x800 | /dashboard (return) | Nav cycle + scroll | sH>cH, scrollTo works |
| D1 | 1920x800 | /challans | Heavy page 1 | sH>cH, scrollTo works |
| D2 | 1920x800 | /bills | Heavy page 2 | sH>cH, scrollTo works |
| D3 | 1920x800 | /daily-kharch | Heavy page 3 | sH>cH, scrollTo works |

## Environments
- Preview domain: `https://kkt-construction-erp--0j3lwram.preview.emergentagent.com`
- Debug mode: `?debugScroll=1` on all routes
- Viewports: 375x667 (iPhone SE), 375x400 (keyboard sim), 360x800 (Android), 1920x800 (Desktop)

## No new behavior changes
Stage 7 is proof-only. No code changes were made.
