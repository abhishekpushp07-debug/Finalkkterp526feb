# Phase 26 — Sign in like the website (Sign in · New company · Join company) + brand-ready

Version: phase-26 (runs right after Phase 11; owner approved 2026-12-13: "Haan, yahi design banao") · Product: `/app/memory/product/overview.md`. Supersedes parts of Phase 1 (REQ-8..16 link-first door, REQ-28 storage) as stated below; every other Phase 1–10 rule stays.

## Goal
Any company can come in from the app exactly like the website: sign in with the website's own company code + phone + PIN, create a new company, or join a company — the same login works on the website and the app, both ways. Darshan stays the front for धर्म; next opens need only the 4-digit PIN. The code is brand-ready so a later "ContractPe" project can switch brand in one file.

## Verified facts (2026-12-13, preview)
- `POST /api/auth/login {company_code, phone, pin}` → `token`; that token is accepted by `/api/owner-app/v1/*` (GET /version 200 as ST7301 Owner).
- `POST /api/auth/signup/company {company_name, phone, owner_name, owner_digits_4, pin, confirm_pin}` → new company, Owner approved at once (website rate-limited).
- `POST /api/auth/signup/employee {company_code, phone, name, pin, confirm_pin}` → user `status: pending` until the Owner approves on the website.
- Code: `/app/backend/routers/auth.py` (read only).

## Decisions (CTO)
- D-15 Door order on Darshan 2-second hold: if a sign-in is remembered → the hidden 4-digit PIN keypad (as today); else → frosted "Welcome" sheet with three liquid tabs: Sign in · New company · Join company, and a small "I have a link code" row (old 8-digit link flow kept).
- D-16 Remembered on the phone (Keystore only): company code + phone of the last sign-in (or the old device_key for link-code phones) + theme. PIN, token and data never stored. Supersedes REQ-28.
- D-17 Quick PIN (remembered sign-in): 4th digit → `POST /api/auth/login` with remembered code + phone + PIN; wrong → nothing visible (disguise); website lock / rate lines are not shown on Darshan.
- D-18 The visible sheet shows the website's own lines (wrong PIN, pending approval, invalid company code, phone already registered, rate limit) as given.
- D-19 Settings: "Sign out" (forget code + phone, memory wiped, Darshan) replaces Unlink for signed-in phones; link-code phones keep "Unlink".
- D-20 Remote control = website: PIN change / user stopped / Emergency Lock → next call 401 / 451 → Darshan (no per-phone unlink for signed-in phones).
- D-21 Never offer the website's special Emergency-Lock / Open-code login in the app.
- D-22 Brand file `src/brand.ts`: app name, Darshan on/off, release server, sign-up visible, welcome words, icon set. धर्म = Darshan on, server https://sitepe.app. (ContractPe later: Darshan off, own name / icon / package / server — in its own project.)
- D-23 Tests: sign-ups only on the preview test website — at most 1 new company "TEST APP Co <hhmm>" and 1 join request into ST7301 per run; never on Live.

## Pockets
1. Brand file `src/brand.ts` (D-22) and every brand-specific value read from it
2. Auth client: login, signup company, signup employee (website `/api/auth/*`, same base host as the pipeline); token kept in memory and used as Bearer for the pipeline
3. Welcome sheet (frosted, liquid tabs Sign in · New company · Join company, faint red hint)
4. Sign in form: company code (6 chars, auto-uppercase), phone (10 digits), PIN (4, hidden dots allowed here), Sign in pill; website lines shown
5. New company form: company name, owner name, phone, 4 digits for the code, PIN + confirm PIN; success card "Your company code: XX1234" (copy button) → Home
6. Join company form: company code, name, phone, PIN + confirm; success line "Request sent — the Owner approves it on the website" → back to Darshan
7. Remember sign-in (D-16) in the key store; quick PIN keypad uses it (D-17)
8. "I have a link code" row → the existing 8-digit link flow (unchanged)
9. Session rules for website tokens: 401 → Darshan (remembered code + phone kept); 451 → Darshan; 2 min background → Darshan + PIN; cold start → Darshan
10. Settings: Sign out (confirm) for signed-in phones; Unlink stays for link-code phones; shows company code + person
11. Switch account: Settings → Sign out → hold → Welcome sheet
12. Rate-limit / lock lines on the visible sheet only (D-18); quick PIN silent (D-17)
13. Keyboard-safe forms, 360 × 640 usable, Light / Dark, reduce-motion
14. Privacy re-audit: no PIN / token in logs or storage; only code + phone (+ device_key if any) + theme
15. Release check: auth calls go to https://sitepe.app in release, preview host only in dev
16. Regression: Phase 1–10 saved checks (link-code path) still pass
17. Live test on preview: sign in ST7301 Owner; new company (1); join ST7301 (1, then the owner rejects / stops it on the website via API); quick PIN; sign out; 401 / 451 intercepted
18. Pending item for the website: in-app account deletion request (Google Play rule for apps that create accounts) — W-26 (W-23…W-25 are taken by Phase 11)

## Look (after Phase 27)
- Every new surface (Welcome sheet, its three tabs, forms, success card, Sign out confirm) is built only from the Phase 27 material in `src/ui/glass/` (Track, Lens, Pane, Silk, useLiquid) and the existing pills/toggles — no new one-off styles. The three tabs are a Segmented track with the travelling lens; Darshan stays clear behind the frosted sheet.
- Text contrast ≥ 4.5:1 in Light and Dark (Phase 27 contrast pocket applies here too).

## Functional requirements
- REQ-250 [event] When Darshan is held for 2 seconds with no remembered sign-in, the system shall open the Welcome sheet with Sign in, New company and Join company.
- REQ-251 [event] When Darshan is held for 2 seconds with a remembered sign-in, the system shall open the hidden 4-digit PIN keypad.
- REQ-252 [event] When Sign in is sent, the system shall call `POST /api/auth/login` with company code, phone and PIN.
- REQ-253 [event] When sign-in answers with a token, the system shall remember company code + phone in the key store and open Home.
- REQ-254 [unwanted] If sign-in on the sheet is refused, then the system shall show the website's line as given.
- REQ-255 [event] When New company is sent, the system shall call `POST /api/auth/signup/company` and show the new company code.
- REQ-256 [event] When Join company is sent, the system shall call `POST /api/auth/signup/employee` and show that the Owner approves it on the website.
- REQ-257 [event] When the 4th quick-PIN digit is typed, the system shall sign in with the remembered code + phone and that PIN.
- REQ-258 [unwanted] If the quick PIN is refused, then the system shall show nothing.
- REQ-259 [always] The system shall never store the PIN or the token on the phone.
- REQ-260 [event] When Sign out is confirmed, the system shall forget the remembered code + phone, wipe memory and show Darshan.
- REQ-261 [always] The system shall keep the 8-digit link-code way working for phones that use it.
- REQ-262 [always] The system shall never offer the website's Emergency-Lock / Open-code sign-in.
- REQ-263 [always] The system shall read the app name, Darshan on / off, release server and sign-up visibility from the brand file.

## Quality requirements
```
Q-50  Tag: Parity.Login
      Scale: credentials that work on the website but not in the app (or the reverse)
      Meter: Owner, Supervisor, Checker of ST7301 + the new test company, app vs website
      Must: 0
      Plan: 0
Q-51  Tag: Security.Storage
      Scale: PIN / token found in storage or logs
      Meter: privacy audit
      Must: 0
      Plan: 0
Q-52  Tag: Look.Welcome
      Scale: owner's verdict on the Welcome sheet
      Meter: human screenshots Light / Dark
      Must: "beautiful"
      Plan: "perfect"
```
