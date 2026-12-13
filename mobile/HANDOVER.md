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
1. Install धर्म from the Play Store (or the internal-testing link).
2. On your website (Live), go to **Settings → Android app** and make a link code for yourself (or for a team member).
3. Open धर्म. Darshan (a calm photo) shows. Long-press the photo, type the **8-digit link code**, then set a **4-digit PIN**.
4. Next time: long-press the photo and type your PIN.

To take a phone away, **Unlink** it on the same website page; it stops at once. The website's Emergency Lock closes every phone until you lift it.

## Good to know
- Nothing about your business is kept on the phone, and there is no tracking or analytics. The phone keeps only its link key and the light / dark choice.
- Every person sees exactly what the website allows them (the same rights).
- A book or report file goes straight to the share box and is deleted from the phone after sharing.
- Problems and website-side items found during testing are listed in `/app/memory/product/pending.md`.

## Before you publish, please check (on a real phone)
- Opening time: Darshan should show in under 1.5 s. On the web preview, Home came about 0.8 s after the PIN.
- Large text (Settings → Display → Font size) and reduce motion: nothing cut off.
- The app icon (diya) on your home screen, including the themed (monochrome) icon on Android 13+.
