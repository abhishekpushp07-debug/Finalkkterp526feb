# Message for the website agent: always-on TEST website (staging)

> The owner has decided: the website (this project) will get a separate, always-on **TEST deployment** for the धर्म Android app's overnight testing. It does NOT replace https://sitepe.app.
>
> **What I need from you (website agent):**
> 1. After the owner publishes this project as a **new** deployment, confirm its URL (e.g. `https://<name>.emergent.host`), and that `/api/owner-app/v1/version` answers `pipeline: owner-app/v1`, `guide_version: 5.0.1`. Say whether it reads its own new database.
> 2. In that TEST deployment's database only, create the same test tenants the app uses on preview:
>    - **ST7301 "Step One Test Co"**: Owner "Step1 Owner", a Site Supervisor and a Checker, with the same phones and the same single test PIN as on preview, plus enough test data for the reports: sites, parties, bills, challans, payments, wallet, P2, salary, checking entries.
>    - **WA2606** (second company, for the separation tests).
>    - Best: copy ONLY these two test companies' data from the preview database. Otherwise use your seed scripts. Never copy any real company.
> 3. Keep `/api/auth/login`, `/api/auth/signup/*`, `/api/owner-app-links` and the whole `/api/owner-app/v1` exactly as on preview: same code, no changes made just for testing.
> 4. Turn OFF real outgoing messages in this test deployment if possible (SMS / email / WhatsApp), or make sure the test phones are fictional.
> 5. Tell the owner the final company codes if they differ from ST7301 / WA2606.
>
> **Never:** attach sitepe.app or any real domain to this deployment, put real company data in it, or change the live sitepe.app deployment.
