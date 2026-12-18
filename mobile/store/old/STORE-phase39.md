# धर्म — Play Store listing (final for the private build, Phase 39)

Package `com.dharm.darshan` · version 1.0.0 (versionCode 1) · category **Business** · content rating: Everyone · price: free · no ads.

## App name
धर्म

## Short description (max 80 characters)
Your business at a glance: reports, books, checking and masters, all in one place.

## Full description
धर्म is a calm, private window into your own business: for the owner and the team members he lets in.

**See everything at a glance**
• Home shows today's position: stories by module, the main reports, books and what waits for checking.
• Open any report the way your office sees it, with the same numbers, the same filters and the same pages.
• Tap a line to go one level deeper, then come back to exactly where you were.

**Books, ready to share**
• Make the Universal Report book: pick chapters, pick filters, see the page count, prepare it and read it chapter by chapter.
• Share any report or book as a PDF or Excel file. The file goes to the share box and is deleted from the phone right after.

**Checking**
• Every entry that waits for checking, with its photos and edits. Check, flag for a second opinion, or reject with a reason.

**Masters on the phone**
• See, search, add and change units, items, parties, sites and the other masters, with exactly the rights your office gives you.

**Private by design**
• Opens with Darshan: a calm photo. A long press opens the Welcome sheet: sign in with the same company code, phone and PIN as your SitePe website, start a new company, or ask to join one. After that, a long press and your 4-digit PIN open the app.
• Nothing about your business is stored on the phone. Figures stay in memory only and are gone when the app closes or goes back to Darshan. After more than 2 minutes away the app asks for the PIN again.
• No tracking, no analytics, no ads, no crash reporting.
• Sign out from Settings at any time. A phone linked the older way (a link code from Settings → Android app on your website) can be unlinked there at any time.

Light and dark looks, large text and reduce-motion are supported.

## Privacy statement (for the Data safety form and the privacy policy page)
Updated for Phase 26 (sign in / new company / join company) and Phase 28 (look only, nothing new stored).

- **Accounts.** The app can create an account on the owner's website: **New company** (company name, owner name, phone, 4 digits for the company code, PIN) and **Join company** (company code, name, phone, PIN; the Owner approves it on the website). **Sign in** sends the company code, phone and PIN to the website.
- **Sent to the website only** (`sitepe.app`, HTTPS): the name and phone (personal info) and the PIN, for signing in and making the account. Nothing goes to anyone else.
- **Kept on the phone** (the phone's secure keystore): the **company code and phone**, so the next sign-in only needs the PIN; for a phone linked the older way, its **device key**. Plus the light / dark choice. **Never the PIN and never the session token**: the token lives in memory only and is gone when the app closes, goes back to Darshan, or the person signs out.
- No business figures, PINs, link codes or tokens are written to storage or logs. Report and book files are shared through the system share box and deleted from the app's cache right after.
- No analytics, advertising, crash-reporting or tracking SDK is included.
- **Sign out** (Settings) forgets the kept company code and phone at once; unlinking a link-code phone on the website ends its access at once.
- **Account deletion (Phase 56, D-52; W-26 closed by guide 5.4.0):** inside the app, Settings → **Account band karo** (staff: a close request the Owner approves; Owner: the whole company closes 30 days after the request, Cancel stops it). Web page without sign-in for the store listing: **https://sitepe.app/delete-account**. Nothing is erased: entries and accounts stay in the company's records (the website's words).

### Data safety answers
| Question | Answer |
|---|---|
| Does your app collect or share any of the required user data types? | **Yes, collects** (sent to the developer's own website); **not shared** with third parties |
| Data types | **Personal info → Name**, **Personal info → Phone number** |
| Collected for | App functionality, Account management |
| Processed ephemerally? | No (the website keeps the account) |
| Required or optional? | Required to use the app |
| Is all data encrypted in transit? | **Yes** (HTTPS) |
| Does the app let users create an account? | **Yes**: phone + PIN (New company, Join company); also sign-in with an existing website account |
| Can users request that their data is deleted? | **Yes**: in the app (Settings → Account band karo) and on the web page **https://sitepe.app/delete-account** (account closed; the company's business records are kept, as the website says) |
| Financial info, location, contacts, photos, files, app activity, device IDs | Not collected |

## Permissions
Internet, plus the network / Wi-Fi state check that lets the app say "Internet nahi hai" (ACCESS_NETWORK_STATE, ACCESS_WIFI_STATE; added by the network-status and image libraries). Nothing else. No camera, microphone, location, contacts or storage permission (they are blocked in `app.json`). See PROGRESS.md → Release readiness for the checked list.

## Screenshots
`/app/mobile/store/`, 1080 × 1920, Light and Dark:

| # | Screen | Files |
|---|---|---|
| 01 | Darshan | `01-darshan-light.jpg`, `01-darshan-dark.jpg` |
| 02 | Home | `02-home-*.jpg` |
| 03 | Story (P2) | `03-story-p2-*.jpg` |
| 04 | Report (Company Report) | `04-report-current-status-*.jpg` |
| 05 | Bill | `05-bill-*.jpg` |
| 06 | Payment | `06-payment-*.jpg` |
| 07 | Checking | `07-checking-*.jpg` |
| 08 | Filter panel (Bills Register) | `08-filter-bills-register-*.jpg` |
| 09 | Book outline | `09-book-outline-*.jpg` |
| 10 | Masters | `10-masters-*.jpg` |

Note: these were taken on the preview test company ("Step One Test Co", test data only). For the public listing, choose screens where no real company name or real figures show, or retake them on a demo company.

## Assets
- Icon: `assets/images/icon.png` (1024 px). Adaptive icon: `adaptive-icon.png` on `#E3F6F7`. Android 13 themed icon: `monochrome-icon.png`.
- Splash: `assets/images/splash-image.png` on `#E3F6F7`.
- Feature graphic (1024 × 500): to be made from the icon on the light teal background when the owner wants one.

## Status (Phase 39)
- Final for the **private** धर्म build (owner + people he lets in; no public sign-up).
- The **ContractPe** listing is kept separate. It will be written for its own project (Phase 43, BRAND.md); no ContractPe words or art are in this listing.
- Permissions (REQ-392, accepted): **INTERNET + network state (no prompt)**. Network state is used only to say "Internet nahi hai". No camera, location, contacts, storage or microphone.
