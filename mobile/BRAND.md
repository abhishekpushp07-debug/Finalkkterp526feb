# BRAND.md: one codebase, two brands (Phase 43)

Dharm (धर्म) is the default and is never changed by any of this. ContractPe is the same app with another face: public,
with no deity, open sign-up and its own name and package.

## Where a brand lives

| What | Dharm (default) | ContractPe (placeholder) |
|---|---|---|
| Brand file: name, front door, server, sign-up, Welcome words, front-door word, icon paths | `brands/dharm/brand.ts` | `brands/contractpe/brand.ts` |
| Front-door photos | `FRONT_PHOTOS` in `brands/dharm/brand.ts` (`assets/darshan/*.webp`) | `FRONT_PHOTOS = []` |
| Art: icon, adaptive, monochrome, splash, favicon | `assets/images/*` (app.json) | `brands/contractpe/*.png` (neutral "CP" wordmark) |
| App name / slug / scheme / package / iOS id / background | `app.json` (`धर्म`, `com.dharm.darshan`) | `app.config.js` → `BRANDS.contractpe` (`ContractPe`, `com.contractpe.app` placeholder) |
| Live server | `https://sitepe.app` | placeholder `https://sitepe.app` until decided |
| Store text | `STORE.md` | written in the ContractPe project |

The app's code reads only `src/brand.ts` (`BRAND`) and `src/darshan.ts` (`DARSHAN`). Both re-export
`src/brand.active.ts`, which `app.config.js` writes: `export { BRAND, FRONT_PHOTOS } from "@/brands/<brand>/brand"`.
Only the active brand's file, and so its art, is in a bundle. Dharm's photos and name are not in a ContractPe bundle.

## Dev switch (this project only)

- Normal start, publish or build, with no `BRAND`: Dharm, app.json unchanged, package `com.dharm.darshan`.
- `BRAND=contractpe npx expo export -p web --dev` (or `start`): the ContractPe face, for checking only. Afterwards
  run any expo command without `BRAND` (or `node -e 'require("./app.config.js")({config:{}})'`); `src/brand.active.ts`
  goes back to Dharm.
- **Never publish this project with `BRAND` set.** Release builds of this project are Dharm only.

## How ContractPe becomes its own app (later)

1. On GitHub, copy this repository as a new repository (e.g. `contractpe-app`).
2. In Emergent, create a **new project from that GitHub repository**.
3. In the new project, change only the brand:
   - `app.json`: `name` "ContractPe", `slug` `contractpe`, `scheme` `contractpe`, `android.package` and
     `ios.bundleIdentifier` = ContractPe's own id, decided once and never changed after the first Play upload.
   - Point `icon`, `adaptiveIcon`, `monochromeImage`, `splash` and `favicon` at the final ContractPe art (replace the
     placeholders in `brands/contractpe/`).
   - Set `src/brand.active.ts` to `@/brands/contractpe/brand` and set `server` in `brands/contractpe/brand.ts` to
     ContractPe's Live website. Delete `brands/dharm/` and `assets/darshan/` there.
   - Write ContractPe's own STORE.md, privacy URL and Data safety answers.
4. Run the offline suite and the release check in the new project (`scripts/release_check.sh` must find only
   ContractPe's server).

## Never change

- In this project: `android.package` `com.dharm.darshan`, the app name धर्म, app.json identity and the Darshan
  photos. A changed package is a different app on the Play Store, and phones would lose the installed one.
- Rules, figures and screens are shared code: a brand changes faces and words, never what a report shows.
- testIDs stay the same in both brands (`darshan-*` ids simply do not render in ContractPe).

## Brand audit (Phase 43 pocket 1–2): what moved into the brand file

| Value | Before | Now |
|---|---|---|
| Name / Home wordmark | `src/brand.ts` | `brands/<b>/brand.ts` `name` |
| Wordmark type (Devanagari vs Latin) | hard-coded `hindi("Bold")` in `src/ui/Frame.tsx` | `wordmark` |
| Front door on/off | `src/brand.ts` `darshan` | `darshan` (ContractPe: false → Welcome first, quick PIN on a plain lock screen, `front-plain`) |
| Darshan photos (20 × webp) + app-switcher cover | `src/darshan.ts` + `app/_layout.tsx` | `FRONT_PHOTOS`; with none, the cover is a plain screen (same testID) |
| "Back to Darshan" (Join done button) | hard-coded in `src/auth/JoinForm.tsx` | `words.backToFront` |
| Welcome title / line / link-code words | `src/brand.ts` | `welcome` |
| Live server | `src/brand.ts` | `server` (door.ts reads it) |
| Sign-up visible | `src/brand.ts` | `signUpVisible` |
| Icons / splash paths | app.json (+ list in brand.ts) | Dharm: app.json unchanged; ContractPe: `app.config.js` + `brands/contractpe/*.png` |
| App name, slug, scheme, package, iOS id, background | app.json | Dharm: app.json unchanged; ContractPe: `app.config.js` |
| Comments naming धर्म in shipped code | `src/brand.ts`, `src/ui/Frame.tsx` | reworded (no धर्म in any ContractPe bundle) |

Left as they are on purpose: the internal names `darshan` (property), `DARSHAN`, the module `src/darshan.ts` and the
`darshan-*` testIDs. They are never shown, and testIDs are kept by rule.

Note for the tests: `tests/unit/brand.test.ts` runs app.config.js with `BRAND=contractpe` for a moment and puts
`src/brand.active.ts` back to Dharm. Do not run it while a browser suite is running against the dev server.
