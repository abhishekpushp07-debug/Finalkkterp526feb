# Phase 82 — Android readiness (25 pockets)

Goal: before the owner installs the APK, make every Android-specific behaviour solid by code review + device-like checks: hardware Back, keyboard, safe areas / notch / gesture bar, no-network and slow-network screens, app resume and lock, low memory, font scale, orientation, share/download, deep links, splash and icon. Context `../overview.md`, `PHONE-TEST.md`. Version: phase-82. No figure changes.

## Functional requirements
- REQ-1300 [event] When Android Back is pressed, the system shall close the top-most layer first (facts sheet → filter panel → "+" sheet → drill → report → tab Home) and on Home ask "App band karein?" on a second press within 2 s. (interpreted)
- REQ-1301 [state] While the keyboard is open (search, PIN, filter text), the system shall keep the focused field and its action button visible above the keyboard.
- REQ-1302 [always] The system shall respect status bar, notch and gesture bar insets on every screen (no content under bars; tab bar above gesture bar).
- REQ-1303 [state] While there is no network, the system shall show a calm "Internet nahi hai" strip, keep the last shown screen readable, and retry automatically when the network returns.
- REQ-1304 [state] While a request takes longer than 8 s, the system shall show "Thoda dheere chal raha hai…" with a cancel/retry option.
- REQ-1305 [event] When the app returns from background after > 2 min, the system shall ask for the PIN (existing rule) and, after PIN, restore the same screen and scroll place.
- REQ-1306 [always] The system shall hide app content in the Android recents preview (FLAG_SECURE or privacy cover) for the धर्म brand. (interpreted)
- REQ-1307 [always] The system shall lock orientation to portrait.
- REQ-1308 [always] The system shall keep layouts uncut at Android font scale 1.3 and display size large.
- REQ-1309 [event] When a file is ready, the system shall open the Android share sheet (and "Downloads me rakho" option) with the right file name and type.
- REQ-1310 [always] The system shall have adaptive icon, splash (light/dark) and app name "धर्म" correct in app.json for Android; ContractPe brand stays switchable.
- REQ-1311 [always] The system shall request no Android permission beyond what features need, and the permission list shall match the website privacy page (no contacts, SMS, call log, location).
- REQ-1312 [always] The system shall document each item's status (code-verified / browser-verified / needs phone) in `ANDROID-READY.md` and update `PHONE-TEST.md` steps for anything that only a phone can prove.

## Quality requirements
```
Q-1300 Tag: Android.BackOrder
       Scale: screens where Back closes the wrong layer
       Meter: browser Back simulation over all layers + code review of BackHandler
       Must: 0   Plan: 0
Q-1301 Tag: Android.Permissions
       Scale: permissions in the built manifest not needed by a feature
       Meter: expo prebuild manifest inspection (no build upload)
       Must: 0   Plan: 0
Q-1302 Tag: Resilience.Offline
       Scale: screens that crash or go blank when network drops
       Meter: browser offline emulation on 20 screens
       Must: 0   Plan: 0
Q-1303 Tag: Regression
       Scale: failing units / offline checks / harness differences
       Meter: full run
       Must: 0   Plan: 0
```
