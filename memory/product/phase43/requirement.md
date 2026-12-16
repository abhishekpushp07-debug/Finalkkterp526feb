# Phase 43 — Brand isolation for ContractPe (in this codebase, no new app)

Master plan row 28 · Mode S. Goal: the same code can become ContractPe (public, no deity, open sign-up) by changing only `src/brand.ts` (+ assets folder + app config values), proven by a dev-only switch. धर्म build unchanged.

## Pockets
1. Audit: every brand-specific value (name, words, Darshan image/flow, icons, colours if brand, server, package, store text, privacy URL) — list where it lives.
2. Move each remaining hard-coded one into brand.ts / brand assets (no visible change for धर्म).
3. `darshan: false` mode: app opens straight to the Welcome sheet (no hidden door); sign-in/new company/join visible; quick PIN on a plain lock screen (no deity).
4. Brand assets folder layout (brands/dharm, brands/contractpe placeholder art — neutral, no deity).
5. app.config.js reads name/package/icons from the brand (dev switch `BRAND=contractpe`), default dharm.
6. release_check per brand (dharm → sitepe.app only; contractpe → its server value, placeholder = sitepe.app until decided).
7. Offline suite run in both brands (contractpe skips Darshan checks, adds plain-lock checks).
8. Unit tests for brand switch.
9. BRAND.md: how ContractPe will be made (separate Emergent project from GitHub, change brand + package; what to never change).
10–24. Fix pockets.
25. Wrap-up.

## Functional requirements
- REQ-430 [state] While brand is dharm, the system shall behave exactly as today.
- REQ-431 [state] While brand is contractpe, the system shall open to the Welcome sheet with no deity image or hidden door.
- REQ-432 [always] The system shall read every brand-specific value from the brand file.

## Quality requirements
```
Q-430  Tag: Brand.Leak
       Scale: deity/धर्म strings or images present in a contractpe dev bundle
       Meter: bundle grep + screenshots
       Must: 0
       Plan: 0
```
