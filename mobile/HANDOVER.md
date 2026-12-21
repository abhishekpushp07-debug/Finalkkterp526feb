# धर्म — hand-over for the owner

## What you get
An Android app called **धर्म** (package `com.dharm.darshan`, version 1.0.0). A release build always talks to your Live website, `https://sitepe.app`. The preview / test website is used only while we build and test here. Nothing on the phone can change the server.

## Put it on the Play Store
1. **Google Play developer account.** You need your own account (one-time USD 25 fee) at https://play.google.com/console. Use your own Google account; the app is published under your name.
2. In Emergent, press **Publish** (top right) → **Publish to Play store** → **Generate new build**. Emergent builds the Android app (AAB) for you. You don't need Expo or Android Studio.
3. In the Play Console, create the app "धर्म" and fill in the listing. The text, privacy answers and screenshots are ready in `STORE.md` and the `store/` folder.
4. Upload the build Emergent gives you to a testing track first (Internal testing), install it on your phone, and check it. Then promote it to Production.

The package name `com.dharm.darshan` is permanent once the app is on the Play Store. Please don't change it.

## First time on your phone
1. Install धर्म from the Play Store (or the internal-testing link / APK).
2. Open धर्म. Darshan (a calm photo) shows. **Hold** the photo for about 2 seconds: the **Welcome** sheet opens. (The app never says this on the screens before sign-in — the hidden door stays hidden. After sign-in it is explained in Settings → Madad.)
3. **Sign in** with the same **company code, phone and PIN** as your SitePe website. (Or **New company** to start a company, or **Join company** to ask to join one; the Owner approves a join on the website.)
4. Next time: hold the photo and type your **4-digit PIN**. After more than 2 minutes away, the app asks for the PIN again and then reopens the same screen at the same place.
5. After an update, **"Naya kya hai"** shows once after the PIN (7 short lines). It can be opened again from Settings → Madad.
6. **Sign out**: Settings → Sign out. The phone then forgets the company code and phone.

The older way still works: on your website go to **Settings → Android app**, make a link code, and on the Welcome sheet tap **"I have a link code"**. Such a phone is taken away with **Unlink** on the same website page; it stops at once. The website's Emergency Lock closes every phone until you lift it.

## What changed in phases 64–85 (in plain words)
- **Cards (64–67):** every card has a name, one big figure and one short line; tap any card for every figure; a card with › opens a fuller report.
- **Reports (68–76):** filter chips under the title (× removes one), Hisse to jump inside long reports, Cards | Table, दिखाओ views, the page's main figure largest, colours only where they mean something.
- **Look (76–80, 84):** liquid-glass tabs, switches and cards; each tab its own light colour; Light theme with frosted cards, a white top edge and soft shadows; text kept readable (AA).
- **Little joys (81):** greeting by time of day, a small celebration when Checking is empty, a light vibration on taps (off with Remove animations).
- **Android (82–83):** Back works step by step (Home asks before closing), "Internet nahi hai" strip, a slow line with Dobara, after the PIN the same screen and place, smaller and faster app.
- **Help (85):** Settings → **Madad · App kaise chalayein** — 14 short cards (ContractPe: 13, no Darshan card) and "Naya kya hai".

## Good to know
- Nothing about your business is kept on the phone, and there is no tracking or analytics. The phone keeps only the company code and phone (secure keystore), a link-code phone's device key, the light / dark choice and the last "Naya kya hai" version seen. The report list and Home count stay in memory for the session only. **Never the PIN, never the session token.**
- Every person sees exactly what the website allows them (the same rights).
- A report file asks **Downloads me rakho** (Android's own folder picker, no storage permission) or **Share karo** (share box; the copy is deleted after sharing).
- Problems and website-side items found during testing are listed in `/app/memory/product/pending.md`.

## Before a public listing (needs the website)
- **Privacy + account deletion (F-73b):** Settings links to https://sitepe.app/privacy and https://sitepe.app/delete-account; use these URLs in the Play Console. `PRIVACY.md` is superseded (old draft, kept).
- **Account deletion** is in the app (Settings → Account band karo) and on the web (https://sitepe.app/delete-account). The Data safety answers are ready in `STORE.md` (personal info: name and phone, sent to your website; account creation: yes; no contacts, SMS, call log or location).

## Before you publish, please check (on a real phone)
- Follow `PHONE-TEST.md` (a short numbered checklist with OK / Not OK boxes).
- Opening time: Darshan should show in under 1.5 s. On the web preview, Home came about 0.8 s after the PIN.
- Large text (Settings → Display → Font size) and reduce motion: nothing cut off.
- The app icon (diya) on your home screen, including the themed (monochrome) icon on Android 13+.

## Make the APK and install it on your phone (Phase 39)
1. In Emergent, press **Publish** (top right) → **Publish to Play store** → **Generate new build**. Nothing else needs to change: the build always talks only to https://sitepe.app.
2. When the build is ready, Emergent gives you two files:
   - the **APK**: download it on your phone, open it, and allow "Install unknown apps" once. Use this one for your own phone test.
   - the **AAB**: this one is for the Play Store only (Play Console → upload). You do not need it for the phone test.
3. Open धर्म, hold the photo for 2 seconds, and sign in with your company code, phone and PIN.
4. Go through **PHONE-TEST.md** (sections A–D) and tick OK / Not OK.
5. **Feedback:** for anything Not OK, send the row number, a screen recording (PHONE-TEST.md, last section) and the time it happened. Your phone keeps no business data, so recordings are safe to share with us only.

What a release build is (checked offline in Phase 39, nothing built here): app **धर्म**, package `com.dharm.darshan`, version 1.0.0 (code 1), INTERNET + network state (no prompt) only, dark splash on dark phones, no backup of app data, Hermes on, Live website only.
