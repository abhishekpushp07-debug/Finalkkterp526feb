# SitePe: the remaining phases of the three pipelines (धर्म app, billpe.com, platform)

This plan lists everything still to build. It covers three pipelines: the "धर्म" Android app pipeline, the billpe.com client portal pipeline, and SitePe's own platform pipeline, which is the release gate every change passes before Live.
Every number, right and save rule stays the website's own. Each piece is built as a small, separate pocket that does not touch the others.

## Who it's for
- **Owner:** runs the company from the website and the phone, and opens Live on 1 January 2027 with real entries.
- **Linked people (partner, staff, site people, checkers):** they get the same rights on the phone as on the website. Some have only the right to *create* an entry type, not to *view* it.
- **KKT Constructions on billpe.com:** the first client. They see read-only SitePe reports for their own sites only.
- **App Agent and the billpe.com builder:** they build the phone app and the website button from the guides this project gives them.

## Core features and experience

### Pipeline A: "धर्म" app
- **Create Without View:** a person with only the Create right can open the form, fill it, run Jaanch and save.
  - Lists show **names only**: party, site, wallet, item, unit, category.
  - **No money figures** appear: no wallet balance, no party dues, no bill balances.
  - Jaanch still shows the entry's own figures (amount, GST, TDS, net) and the website's error messages.
  - The site's GST % from the last saved receipt is still filled in. It is a rate, not money.
- **Photos by the Create right:** a person can add photos to **any entry of that type**, the same rule the website uses.
  - Without the View right, they see only the photo count and the photos they added themselves.
  - The limit is exactly 10 per entry, even when two phones upload at the same moment.
- **Checking From Home:** the Checking item on Home opens the new phone Checking flow directly: list → open → Check / Flag / Reject.
  - Home shows the waiting count by type.
  - The old read-only Checking report stays under "Aur reports".
- **Checking made complete:** the detail page shows the full entry, as on the website, with its own entry date (the business date).
  - Opening the detail starts the review.
  - The filters match the website: type, site, status and date.
- **Registers made complete:**
  - The filters match the website.
  - "Report check" compares row by row, not only totals.
  - Tapping a row opens its entry.
  - PDF / Excel are offered wherever the website offers them.
  - Individual Bill gets the "office expense" bill type.
- **Guide 4.1** for the App Agent: only what changed, with fresh sample files.

### Pipeline B: billpe.com client portal
- **Honest "Run check":**
  - A report says "Numbers barabar" only after a real number match.
  - A check with no report ticked says that nothing was checked.
- **Client report fixes:**
  - A link that carries only the Universal Book works.
  - Current Status Excel includes the tiles.
  - The portal page works from the keyboard.
  - The portal opens quickly for many clients.
  - The total-party-dues report no longer fails when type or party is left empty.
- **January handover pack:** a guide zip with the Live address, a step list for the owner, and a re-check of the Preview test client.

### Pipeline C: SitePe platform (release gate)
- **Jaanch safety proof:** the following must be proven:
  - No one else ever sees a Jaanch's figures.
  - A server stop in the middle of a Jaanch leaves nothing behind.
  - Entry numbers, history, wallets and photos stay exactly as they were.
  - If any of this cannot be proven, Jaanch switches to "checks only": the website's rules and messages, without its save.
- **Money correctness before Live:**
  - Govt Receipt picks the GST % of the last **saved** receipt.
  - Dashboard drilldowns show no errors, and their exports match the totals.
  - The Dashboard notices another person's save.
- **Release gate:** one whole regression in Preview.
  - The 73 phone reports, the 14 client reports and the website books must match to the paisa.
  - Phone security is re-checked: Emergency Lock, Unlink, the 8-hour sign-in, and blocking of direct website writes.
  - Then a publish checklist for the owner.

## User flow
1. **Create-only person:** Home → Create → picks a type → names-only lists → photo → Jaanch (entry's own figures) → Save → "Entry ban gayi, Checking me gayi".
2. **Checker:** Home → Checking (count by type) → list with website filters → opens an entry (full detail, date, photos) → Check / Flag / Reject → next entry.
3. **Owner:** Home → a register → website filters → taps a row → the entry → PDF / Excel → "Report check" OK row by row.
4. **KKT on billpe.com:** "Site Reports" button → SitePe's read-only page → only KKT's sites → an honest Run check.
5. **Owner at go-live:** the release gate passes → the owner publishes → Live is read and checked without writing → real entries from 1 January.

## UI/UX feel
- No new website screens. Every changed piece looks and behaves the way it does today.
- On the phone, the App Agent keeps the same drawing and form code. Hidden figures simply don't appear; there is no blank box or "0".
- Error lines use the website's own words, with "Try again". A wrong or half-finished number never shows.
- Light and fast: no extra screens, no extra taps, nothing heavy added.

## Implementation phases

### Phase 1 (MVP, now, before 1 January 2027): 13 small pockets
| Pocket | Pipeline | Work |
|---|---|---|
| 1 | A | Create Without View: names-only lists for all 7 forms, money figures hidden |
| 2 | A | Photos by the Create right: any entry of that type, own photos only without View, exactly 10 |
| 3 | A | Checking From Home: Home item opens the new flow, count by type |
| 4 | A | Checking made complete: full detail, entry date, opening starts review, website filters |
| 5 | A | Registers made complete: website filters, row-by-row check, row opens entry, PDF / Excel, office expense bill type |
| 6 | A | Guide 4.1 for the App Agent |
| 7 | B | Honest Run check on the client portal |
| 8 | B | Client report fixes (Universal-Book-only link, Excel tiles, keyboard, speed, total-party-dues empty filter) |
| 9 | B | January handover pack for billpe.com |
| 10 | C | Jaanch safety proof (or switch to "checks only") |
| 11 | C | Govt Receipt GST % from the last saved receipt |
| 12 | C | Dashboard drilldown errors, export totals, another person's save |
| 13 | C | Release gate and the owner's publish checklist |

### Phase 2 (January 2027, after Live)
- **A:** five more Create types, for 12 in total: Wallet transfer, Other Income, GRN, Consumption, Site Transfer (Labour and PC follow if they fit the same form code).
  - Reply to a flagged entry from the app: the person fixes their own entry and it goes back to Checking.
  - An in-app "Khabar" list for flagged, rejected and second-opinion entries.
  - Offline entry: the form is kept on the phone and sent once when the network returns.
- **B:**
  - The new registers are offered to clients, ticked per client and limited to their own sites.
  - The monthly pack link can be shared through the phone's share sheet.
  - A client activity log (who opened what, and when) on the owner's website and app.
  - A photos on/off switch per client.
- **C:**
  - Read-only checks on Live of the night jobs (after 2 January 2027), the first monthly book (1 February), the morning mail and the backups.
  - Speed work: the first phone open on slow 4G within 2.5 s, and Home with 20 people at once.
  - The shared store is turned on only if its startup check is within 30 ms, and only with the owner's yes on the cost.

### Phase 3 (after Phase 2 settles)
- **A:**
  - Settings in the app: people, rights, and the Android app and Security pages.
  - A short "aaj ka saar" on Home.
  - Phone push notifications, free if the app is built on a supported phone framework.
  - Voice entry, which needs the owner's yes on the cost.
- **B:**
  - More client companies, each with its own key and website.
  - A per-client role page for report choices.
  - A WhatsApp pack.
- **C:**
  - Preparation for 10 lakh staff: data split, India hosting, and a production load test (cost needs the owner's yes).
  - The Budget rework and deep employee tracking from the saved list.

## Assumptions (decisions taken without asking)
- "buildpay.com" means the **billpe.com client portal** for KKT Constructions.
- A create-only person sees **names only, no money figures**. The entry's own Jaanch figures and the site's GST rate are not counted as hidden figures.
- Photos follow the website rule: **any entry of that type**. Without the View right, only the count and the person's own photos show.
- The website's own screens, and its behaviour for create-only people, stay unchanged in Phase 1. Only the phone pipeline gets names-only lists.
- The old read-only Checking report is not removed. It moves under "Aur reports".
- Jaanch keeps using the website's own save and undo. It switches to "checks only" only if the safety proof fails.
- Frozen modules keep their logic. New work goes into separate pipeline pieces.
- Test writes happen only in ST7301 / WA2606 in Preview. Nothing is deleted, the scheduled jobs are never triggered, and test leftovers stay until the owner decides.
- Nothing is published by the agent. The owner publishes, and Live is only read for checks.
- No paid service in Phase 1. The shared store, the load test and voice entry each wait for the owner's yes on cost.
- Real entries begin on 1 January 2027, and Phase 1 is planned to finish before that.
