# Phase 1 journeys — Darshan, door, shell

Test setup: Expo web preview (390×844) against the Preview test website https://kkt-construction-erp--0j3lwram.preview.emergentagent.com, TEST company ST7301 only (logins in `/app/memory/test_credentials.md`, section "धर्म app — Preview test website"). Figures are random test data: judge behaviour, never amounts. A fresh 8-digit Link code comes from the website: Owner sign-in `POST /api/auth/login` → `POST /api/owner-app-links {user_id}` → `code` (10 min, single use). Count sign-ins (10 / min / machine, then 5 min lockout) and wrong PINs (5 = 15 min lock). Unlink every phone you linked at the end (`POST /api/owner-app-links/{link_id}/unlink` or the app's Unlink).

- id: JRN-1
  steps: Open the app fresh.
  expected: Full-screen श्री राम दरबार photo; no button, text, logo, bar or company name anywhere.
- id: JRN-2
  steps: Swipe left 19 times, then right once.
  expected: Photos change one by one in guide order (हनुमान जी second … सूर्य देव last); the right swipe goes back to photo 19; nothing else appears.
- id: JRN-3
  steps: Turn the network off, open the app, swipe through photos.
  expected: All 20 photos still show.
- id: JRN-4
  steps: Tap the photo briefly; then press and hold for 2 seconds.
  expected: A short tap does nothing; the 2-second hold opens a glassy dialer keypad (0–9); no box, dot or digit is shown anywhere.
- id: JRN-5
  steps: With no phone linked, hold 2 s, type a wrong 8-digit code.
  expected: Nothing visible happens (no message, no shake); Darshan stays.
- id: JRN-6
  steps: Hold 2 s, type 3 digits, press Back; hold 2 s again, type the fresh 8-digit Link code.
  expected: The 3 digits are forgotten (the code links on its own 8 digits); after the 8th digit nothing visible changes; the website's Linked phones list now shows this phone (device name present).
- id: JRN-7
  steps: Hold 2 s, type 2 digits, wait 11 seconds, then type the correct 4-digit PIN.
  expected: The early 2 digits were forgotten; the 4th PIN digit opens Home without pressing any OK.
- id: JRN-8
  steps: On a linked phone, hold 2 s and type a wrong 4-digit PIN once.
  expected: Nothing visible happens: no message, no vibration; Darshan stays.
- id: JRN-9
  steps: Open with the right PIN; look at the top of Home.
  expected: "धर्म" wordmark, the person's name (Step1 Owner), the company name "Step One Test Co" (Owner), today's date in "13 Dec 2026" style from the server, and a round profile bubble at top-right.
- id: JRN-10
  steps: Look at the Checking strip on Home.
  expected: "Checking me baaki" with the same total as `GET /api/owner-app/v1/checking?limit=1` and up to 3 type counts; the Checking tab shows the same number as a badge; tapping the strip opens the Checking tab.
- id: JRN-11
  steps: Look at the stories row and scroll it.
  expected: Round story rings with a very light teal→sky ring and a faint rose hint; first "Wallet", second "P2", then Labour Contractor, Salary, Work Programme, then the other modules; no story named Bill, Payment or Checking; a story whose reports are all unavailable in /catalog is absent.
- id: JRN-12
  steps: Tap the "P2" story.
  expected: A glass module page titled P2 lists only P2 reports available in /catalog (e.g. P2 Deal Summary, P2 Pending); Back returns to Home.
- id: JRN-13
  steps: Look at the main grid.
  expected: Two columns × three rows: Company Report, Current Insights, Audit Reports, Real Stock Status, All Payments, All Loans (unavailable ones left out, gap closed); below it a full-width "All reports"; tapping a tile opens a report screen titled with that report and a back button. (interpreted)
- id: JRN-14
  steps: Tap "All reports".
  expected: The /catalog home groups appear in the owner's order ("Company Report aur Current Insights", "Saare Register", "Stock aur kaam", "Books aur hisaab") followed by the more groups; names match /catalog.
- id: JRN-15
  steps: As the Owner, look at the Books section; tap each tab.
  expected: One liquid tab per Universal book from /universal/options (5 books, e.g. Whole, Finance, Site, Stock, Party as named by the pipeline); the glossy bubble slides to the tapped tab within 250 ms and the list below shows that book's chapter titles; "Other books" chips below (Dues & Advance Book, Bank Book, Cash Day Book, Individual Ledger, Loan & Interest, Audit).
- id: JRN-16
  steps: Look at the bottom bar; tap each item.
  expected: Order Home, Bill, "+", Payment, Checking; "+" is a raised round frosted bubble with a very faint rainbow rim and a plus sign; the selected tab sits in a liquid bubble with a very faint red hint that slides with a spring.
- id: JRN-17
  steps: Tap "+".
  expected: A frosted sheet slides up listing the masters this person may add (names from GET /masters with can.add true); swipe down closes it.
- id: JRN-18
  steps: Tap the profile bubble.
  expected: Profile shows the person's name and company, plus "Settings" and "Masters" entries.
- id: JRN-19
  steps: In Settings, look at the controls; flip Light / Dark; close and reopen the app and sign in.
  expected: The Light / Dark switch sits next to the Unlink button; flipping restyles every screen at once (Dark = deep navy with smoky glass); after reopening the chosen theme is kept; Settings shows "Guide 5.0.1 · owner-app/v1" and the server's guide version.
- id: JRN-20
  steps: Signed in, wait 3 minutes on Home with the network panel open.
  expected: `GET /api/owner-app/v1/alive` is called about once every 60 seconds; no other address than <server>/api/owner-app/v1/... is ever called.
- id: JRN-21
  steps: Signed in, unlink this phone from the website (Settings → Android app → Unlink); wait up to 60 s.
  expected: The app returns to Darshan by itself; holding 2 s now takes 8 digits (the old PIN opens nothing).
- id: JRN-22
  steps: Link again, open with the PIN; in Settings tap Unlink, then No; tap Unlink, then Yes.
  expected: "Unlink this phone?" appears; No keeps everything; Yes shows Darshan and the website no longer lists the phone; a 4-digit PIN opens nothing.
- id: JRN-23
  steps: Make a signed-in call answer 451 (company locked) — simulate by intercepting the response with status 451 and body {"detail": ""}.
  expected: Only Darshan, no word, no sign; the next PIN attempt shows nothing while locked; device_key is still stored (after the lock is lifted the PIN opens again without a new code).
- id: JRN-24
  steps: Intercept one call to answer 401; separately intercept a call to answer 401 with detail "Unlinked".
  expected: 401 → Darshan, the PIN opens again; 401 "Unlinked" → Darshan and the keypad now needs 8 digits.
- id: JRN-25
  steps: Intercept `/phone/open` to answer 429 with Retry-After: 30, then type the PIN again within 30 s.
  expected: Nothing is shown; no new `/phone/open` call is sent before 30 s.
- id: JRN-26
  steps: Intercept the Home catalog call to answer 503 with detail "Abhi band hai"; then with network off.
  expected: The line "Abhi band hai" with a "Try again" button; offline shows "Internet nahi hai" with "Try again"; never a blank screen or a made-up number.
- id: JRN-27
  steps: Signed in, send the app to the background for 3 minutes, come back.
  expected: Darshan; the PIN is needed again; nothing of Home flashes before Darshan.
- id: JRN-28
  steps: Signed in, send the app to the background for 30 seconds, look at "recent apps", come back.
  expected: Recent apps shows the Darshan photo, not Home; coming back within 2 minutes shows Home again. (device / human)
- id: JRN-29
  steps: Inspect storage and the console after JRN-6..JRN-22.
  expected: Only device_key (key store) and the theme are stored; no PIN, code, token or report data in console, logs or storage.
- id: JRN-30
  steps: Turn on the phone's reduce-motion; switch tabs and Books tabs.
  expected: Bubbles jump without animation; everything else works.
- id: JRN-31
  steps: View Home, bottom bar, "+" sheet, a story page and Settings in Light and Dark at 390×844 and 360×800.
  expected: Very light teal + very light sky-blue look, frosted glass cards with a thin bright rim, liquid bubble selections with a faint red hint, Noto fonts, Indian tabular numbers, nothing cut or overlapping; text readable on glass. (human)
