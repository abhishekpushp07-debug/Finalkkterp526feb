# WEBSITE-FINAL — website asks found in Phases 63–67 (one line each; sent once at the end)

- P63-1: ST7301 has direct New Bill switched off ("Seedha New Bill band hai…"), and WA2606 has no bill items (`/create/bill/options/items` is empty). So an Individual Bill cannot be saved from the app on either test company, and JRN-909 Save and the JRN-910 duplicate-invoice warning cannot be tested live. Please switch direct bills on for one test company, or add items on WA2606.
- P63-2: `GET /create` still lists Individual Bill when the company has direct New Bill off. The person fills the whole form and only Jaanch says "band hai". Please leave it out of `types[]`, or say so in its `about`.
- P63-3: Jaanch answers `warnings: []` (a list), but 01-PIPELINE §11 names `warning` (one object). The app reads both; please make the guide and the answer use the same name.
- P63-4: `/entries/{module}/{id}` has no history line, so the app cannot show or confirm the "App se" mark on a new entry (07 says it is on the website's history).
- P63-5: `/create/payment/options/slips` is empty for ST7301 and WA2606, so the staff-slip fill rule (type Staff Salary + slip balance) is untested live. Please add one unpaid slip on a test company.
