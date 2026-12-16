# SECURITY.md: Phase 34 (Security and privacy audit)

Mode S: snapshot answers only; the website was never called. Evidence comes from:
- `scripts/security/audit.mjs`, run on the release-like web export. Its last run is in `scripts/security/audit-run.json`.
- The Android manifest as Expo builds it (`npx expo config --type introspect`).
- The release bundle (`scripts/release_check.sh`, plus `scripts/speed/bundle-map.mjs` for which packages are in it).
- Unit tests: `tests/unit/door.test.ts`, `auth.test.ts`, and the new `security.test.ts`.

**Result:** 2 real issues fixed (1 medium, 1 low); 0 critical, 0 high, 0 open (Q-780). FLAG_SECURE is written up as an
owner decision and left unchanged.
- **Behaviour and look:** unchanged. 16 screens, Light and Dark, are pixel-identical to before Phase 33.
- **Tests:** offline suite 67 pass / 0 fail / 25 live only, of 92; unit tests 93 of 93.
- **Release size:** +251 B of JS.

## Findings

| ID | Severity | Finding | Outcome |
|---|---|---|---|
| S-1 | **Medium** | On iPhone, NetInfo's own "is the internet reachable" check would call `https://clients3.google.com/generate_204` about every minute: iOS does not answer that question natively, so NetInfo asks Google. Android answers it natively, so no call there. The app only ever reads `isConnected`, and must talk to https://sitepe.app only. | **Fixed: F-34-1** |
| S-2 | **Low** | Shared files take the name the website gives in `Content-Disposition`, and that name was used as a path inside `cache/exports`. A name like `../../x` would have written outside the exports folder. The website is trusted and reached over HTTPS, so this is defence in depth. | **Fixed: F-34-2** |
| S-3 | Info (**owner decision**) | **FLAG_SECURE is not set.** Screenshots and screen recording are allowed. While the app is away, the Darshan cover is drawn over it. On iPhone the cover is up before the app-switcher picture is taken. On Android the recents picture is taken as the app pauses, and the cover comes from JS a moment later, so the last screen (business figures) may show in recents. | Not changed (see "FLAG_SECURE" below) |
| S-4 | Info | `dharm://…` links can open a screen while the app is unlocked, e.g. `dharm://entry?path=…`. Every such screen only reads, from the fixed `https://sitepe.app/api/owner-app/v1` base (a link cannot change the host), with the person's own rights. Nothing is written without a tap on Save / Check / Flag. While locked, any link lands on Darshan. | No change needed |
| S-5 | Info | Sign out forgets the code + phone and drops the token from memory, but does not tell the website. The token was never stored, so nothing on the phone can use it again; it ends at the website's own expiry. Telling the website would be a new request (a flow change). | Noted for the owner / website |
| S-6 | Low | `yarn audit --groups dependencies`: 7 high and 39 moderate advisories. Nearly all are build tooling that never ships (Expo CLI / Metro: `ws`, `terser`, `semver`, `minimatch`). `css-what` (moderate) comes through react-native-svg's CSS-in-SVG parser, which the app never uses: icons are SVG components, and no SVG or CSS text is parsed. | No change (not reachable) |
| S-7 | Info | Two things stay in memory after sign-out until the app restarts: the last sub-tab picked on the Bill / Payment hubs (a tab name, not data), and the theme. No business data stays. | No change needed |

### Fixes

- **F-34-1** (`src/checking/online.ts`): `NetInfo.configure({ reachabilityShouldRun: () => false })`. `isConnected` (the
  "Internet nahi hai" signal) is unchanged. Unit test: `security.test.ts`.
- **F-34-2** (`src/report/files.ts`): `safeName()` keeps only the last part of the name; `.`, `..` and an empty name
  become `report`. Normal names are unchanged. Unit test: `security.test.ts`, with traversal, backslash and encoded
  `%2F` cases.

### FLAG_SECURE: owner decision (no change made)

| Option | Effect |
|---|---|
| **Leave as is** (today) | People can screenshot, record and share the screen. iPhone's app switcher shows the Darshan photo. Android recents may show the last screen. |
| **FLAG_SECURE on Android** | Screenshots and recordings come out black. Recents shows a blank card. Screen sharing (meet / cast) is blank too. It needs a small config plugin or a native setting, and cannot be turned on per screen from JS. Owners who screenshot a report to send on WhatsApp could no longer do so (they would use the PDF / Excel share instead). |

A real-phone check is in "Left for a real phone" below.

## Pockets

| # | Pocket | Evidence | Status |
|---|---|---|---|
| 1 | Storage audit | **Phone (SecureStore):** `device_key`, and `sign_in` = `{code, phone}`, set by `keepSignIn` from those two fields only. **AsyncStorage:** `theme` only. **Web run after a full session:** sessionStorage holds only `sign_in` `{"code":"ST7301","phone":"9111107301"}`; localStorage holds only `theme` (`"light"`, once the switch was used); no cookies, no IndexedDB, no Cache Storage. After sign-out, sessionStorage is empty and only `theme` is left. | done |
| 2 | Memory audit | The token lives only in `door.ts`'s `session` variable (and as part of a shared-GET key in memory, deleted when that request ends). It is in no storage and not in the DOM (audit run). `closeSession()` runs on the 2-min away rule, 401, 451, Unlinked, unlink and sign out. After a lock, 0 requests carried a token (2-min away run and 401 run). | done |
| 3 | Log audit | App code logs only under `__DEV__` (storage helper, error boundary); both strings are absent from the release bundle. `LogBox.ignoreAllLogs`. Web export run: the only console line was the browser's own "401 (Unauthorized)" resource line, with no token, PIN, phone or amount. | done |
| 4 | Recents / screenshot | The Darshan cover is up while hidden and gone on return (audit run). Away for 2 min 10 s → Darshan. FLAG_SECURE: S-3, owner decision. | done (decision documented) |
| 5 | Clipboard | One use: `NewCompanyForm` copies the new company code. Nothing else writes or reads the clipboard. | done |
| 6 | Deep links / intents | Manifest: `MainActivity` has the launcher filter and `VIEW` for the `dharm` scheme only. There is no `+native-intent`. Routes are inside `Stack.Protected` (session). S-4. | done |
| 7 | Release config | Manifest: `allowBackup="false"` (plus SecureStore backup / data-extraction rules). The only permission left is `INTERNET`; camera, microphone, location, contacts, overlay, vibrate and storage carry `tools:node="remove"`. No `usesCleartextTraffic` (Expo sets it only in the debug manifest; Android's release default is off). No `debuggable` (release default is off). iOS: no usage descriptions are needed, as no sensor is used. | done |
| 8 | Network | The release base is `https://sitepe.app/api/owner-app/v1`, from the brand file; a link cannot change it. Release bundle: preview host absent; `http://` appears only in library strings. S-1 fixed. Every web run had 0 escaped requests. | done |
| 9 | Dependencies + licences | 33 direct production dependencies: 32 MIT, 1 ISC (lucide). 60 packages in the release bundle: 57 MIT, 3 ISC (lucide-react-native, semver, @ungap/structured-clone). Fonts: Noto, SIL OFL 1.1. Audit: S-6. | done |
| 10 | Error lines never echo secrets | Lines are fixed words or the website's own `detail`; no line is built from a token, PIN or phone (code read: `door.ts`, `auth/client.ts`, `Keypad.tsx`). Typed digits live in a ref, cleared on idle, close, back and unmount. | done |
| 11 | Session rules recap | **Unit tests (`door.test.ts`):** 401 closes the session; 401 "Unlinked" also forgets the key; 451 closes; 423 retries; 429 is quiet / the books line. **Audit run:** 2-min away → Darshan; a 401 mid-session → Darshan, then no token requests. Emergency Lock and a website-side PIN change reach the app as the next call's 401 / 451; `/alive` runs every 60 s. | done |
| 12 | Quick PIN disguise | Keys are silent (`android_disableSound`) with no vibration; nothing shows how many digits were typed; a refusal is silent (`auth.test.ts`: "quick PIN refusal is silent"); taps are ignored while a try is in flight. The only visible difference between right and wrong is that Home opens. | done |
| 13 | Rate-limit / lock lines | "Too many attempts…" (429) and lock lines exist only in the Welcome sign-in sheet (`auth/client.ts`), which is visible. The Darshan keypad shows nothing on any refusal. | done |
| 14 | Files / exports | Every shared file is written to `cache/exports`, deleted in `finally` after the share, and the whole folder is cleared when the session ends (`clearExports`). S-2 fixed. | done |
| 15 | Web build secrets | Release bundle and web export: 0 hits for the preview host, test phones, PINs, sample tokens, `EXPO_PUBLIC_`, or common key patterns (`sk_`, `AIza`, `BEGIN PRIVATE`, `ghp_`, `xox`). The dev preview carries the preview test host by design; it is not a secret and not a release. | done |
| 16 | SECURITY.md | This file | done |
| 17 | **F-34-1** NetInfo check off | `src/checking/online.ts`; unit test | done |
| 18 | **F-34-2** Export file name | `src/report/files.ts`; unit test | done |
| 19–23 | Fix pockets | No further real issue found | done (justified) |
| 24 | Re-check | Audit run after both fixes (`audit-run.json`); offline suite, unit tests and release check below | done |
| 25 | Wrap-up | tsc clean; lint = the 8 known O-2 advisories; PROGRESS.md and the commit log updated | done |

**Release check:** after Phase 34, `release_check.sh` says "Live base present, preview host absent". JS is 3,339,058 B
and assets 3,879,480 B. The +251 B against the end of Phase 33 are the two fixes.

## Left for the owner / a real phone

- **Owner:** decide on FLAG_SECURE (S-3).
- **Website team:** decide whether sign-out should end the website session (S-5).
- **Android phone, recents:** open a report, press Home, and open recents. Note whether the report or the Darshan
  photo shows.
- **Android phone, share:** share a PDF to WhatsApp or Gmail, and check that the file arrives. The app deletes its copy
  as soon as the share sheet returns.
- **iPhone:** run behind a proxy for 5 minutes and confirm no request to `clients3.google.com` (F-34-1).
