# Phase 7 journeys — Masters

Setup as Phase 1. Writes ONLY in ST7301; every test row named "TEST APP <hhmm>".

- id: JRN-105
  steps: Profile → Masters.
  expected: 17 masters (Owner) in the pipeline's order starting Unit → Item Category → Service → Item → Party, as glass cards.
- id: JRN-106
  steps: Open Items; search 3 letters; scroll to load more.
  expected: Rows from /masters/item with q=…; next page via cursor / offset without duplicates; status badge per row.
- id: JRN-107
  steps: Items → Add: fill name "TEST APP <hhmm>", pick Unit and Category from pickers, Save.
  expected: POST /masters/item with Idempotency-Key; the website's message ("Items: naya jud gaya"); the row appears in the list and on the website's Items page.
- id: JRN-108
  steps: Intercept that Save to drop the connection; let the app resend.
  expected: The resend uses the same key and body; only one item exists on the website.
- id: JRN-109
  steps: Open the new item, change its description, Save.
  expected: PUT with the full form + the row's stamp; success message; list shows the change.
- id: JRN-110
  steps: Open the item in the app, change it on the website, then Save in the app.
  expected: "Kisi ne badal diya — dobara kholiye"; the row reloads with the fresh stamp.
- id: JRN-111
  steps: Band the new item (confirm), then chalu.
  expected: POST …/status with stamp and a new key each time; badge flips; the website shows the same.
- id: JRN-112
  steps: Try band / chalu on Units.
  expected: The button is absent (can false) or the 405 line "Units me band / chalu website par bhi nahi hota".
- id: JRN-113
  steps: On a master where the website allows delete, delete a TEST APP row (confirm).
  expected: DELETE with ?stamp and a key; row gone; elsewhere no delete button.
- id: JRN-114
  steps: Save an Item with the name empty.
  expected: The pipeline's 400 field line(s) shown as given; nothing saved.
- id: JRN-115
  steps: Party → a party → Bank accounts → Add a TEST APP account.
  expected: Listed via /masters/party/{id}/bank-accounts; add uses a key; appears on the website.
- id: JRN-116
  steps: As the Site Supervisor open Masters → Site ↔ Party links; try a link on another site (intercept or pick).
  expected: Only his sites' links; another site gives the 403 line.
- id: JRN-117
  steps: As the Checker open Masters.
  expected: Only masters he may see, no add / change buttons where he lacks the right; Client Companies absent.
- id: JRN-118
  steps: Tap "+" → "Units".
  expected: The Units add form opens directly; after save back to the sheet.
- id: JRN-119
  steps: Open an add form, turn the network off.
  expected: Save disabled with "Internet nahi hai".
- id: JRN-120
  steps: Open an add form, intercept the next call with 451.
  expected: Darshan; reopening after PIN shows an empty form with a new key.
- id: JRN-121
  steps: View Masters home, a list, a form with picker open, and the delete confirm in Light and Dark.
  expected: Matches the parts of guide-5/looks/master-*.jpg in our liquid-glass look; readable. (human)
