# SitePe: Salary fix-up, payee bank in Checking, page fitting and drill-down as full page, deep audit

The Salary module makes each month's dues by itself. Every slip can be edited (bonus, penalty, leave, any line) and paid from a form that always shows its Save button.
Checking shows exactly whose bank account the money went to. Popups always fit the screen, and drill-downs open as full pages with a Back button. One deep audit then says how strong the platform is.

## Who it's for
- **Owner and accountants (website):** run salary, check payments, read reports on a laptop or phone.
- **Checkers:** verify payments against the bank statement.
- **Staff:** they never sign in, but the dues and payments are theirs.

## Core features and experience

### 1. Salary dues made automatically every month
- On the **1st of every month** (night, 2:30 AM IST), SitePe makes last month's salary slip for every active staff member who doesn't have one yet. It uses their saved salary and options (HRA, PF/ESI, TDS, advance recovery).
- This runs inside the night job that already exists: no new schedule and no extra cost. New slips arrive as "unchecked" in Checking, and the morning mail gets one line: "Nov ki 23 slips bani".
- **If a night is missed**, the Salary home page shows a banner such as "Nov ki slips abhi nahi bani – Abhi banaiye". The button only makes the missing slips; pressing it twice never makes double slips.
- The **Payroll Run** button stays for any month, as it works today.

### 2. Edit, cancel and penalty on every slip
- **Edit slip:** monthly amount for this month only, leave/absent days, bonus/incentive, **penalty/fine**, HRA, Salary TDS, and any number of named lines that add to or cut from the salary.
- Every edit needs a reason, keeps the history and sends the slip to Checking again.
- **Leave cut** = monthly amount ÷ calendar days of that month × days absent. The slip shows the working.
- **Limits:**
  - A slip can be edited until it is fully paid.
  - On a partly paid slip, the net cannot go below what is already paid.
  - A fully paid slip is corrected by an adjustment line on the next month's slip, or by reversing the payment first.
- **Cancel slip** (instead of delete) works only while nothing is paid. The slip stays in history, counts nowhere and is not remade by the night job. A **Make again** button is available.

### 3. Salary payment that always saves
- In every salary payment form, the **Save button always stays visible**, on phone and laptop.
- If a staff member has no unpaid slip, the form says so plainly and offers two buttons: **Slip banaiye** and **Advance dijiye**. It no longer fails silently with "fill required fields".
- Staff Master gets **bank details** (banking name, bank, account no., IFSC, UPI optional). The payment form shows them, so the payer knows where to send the money.

### 4. Payee bank in Checking
- A payment's Checking detail (website and phone app) shows the **party's or staff member's bank account the money went to: full account number, IFSC, bank and banking name**. It sits next to the company bank it went from.
- The party payment form gets a **"Party ka account"** picker, with the party's main account chosen first.
- Older payments without a chosen account show the party's main account, labelled "Party Master ka main account (payment me chuna nahi gaya tha)".

### 5. Every popup fits the screen
- Every form popup stays within the screen height. It scrolls inside, and its Save / Cancel row stays fixed at the bottom.
- This is one change in the single shared popup frame that every popup already uses, so all forms are fixed at once, without editing each page.

### 6. Drill-down opens as a full page, with Back
- The drill-down theme stays; only its size changes. Every drill-down opens as a full page, with the same coloured header and a **‹ Back** button at top left.
- The phone's or browser's Back button closes only the top page. You return to the exact place you were.
- **How this works without touching hundreds of pages:**
  - Every popup and drill-down already sits in one shared frame, which already has a "Full screen" switch.
  - The change goes into that shared frame and the few shared drill-down shells (Insights KPI drill-downs, Current Status drill-down, report drill-downs), not into each page.
  - Each area is switched over in its own pocket, and checked on phone and laptop before the next one.
  - One setting turns any area back to the old popup at once. Nothing is lost if something looks wrong.
- **Less "fetching":**
  - When a filter changes, the drill-down keeps showing the last figures with a thin "updating" line, not a blank spinner.
  - Reopening the same view in the same visit opens instantly.
  - Typing in search filters the rows already loaded, without asking the server again.

### 7. Deep architecture audit (read-only)
- **What it covers:**
  - money correctness (every report against the books, to the paisa)
  - data safety (backups, history, reversals)
  - who-sees-what (company, site, role)
  - speed and load (heaviest pages, growth to many companies and staff)
  - screen fit (a list of every popup and drill-down)
  - code health (lean rules)
  - running cost
- **What comes out:** one plain report rating every area green, amber or red, with a fix list.
- Red items (wrong money, data leak, data at risk) are fixed inside this phase. Amber items move to Phase 2.

## User flow
1. **1st of the month:** slips appear by themselves. The owner sees the count in the morning mail and Checking.
2. **Change a slip:** Salary Slips → **Edit slip** (add penalty / bonus / leave, give a reason) → Save. The slip goes to Checking.
3. **Pay:** Pay on the slip (or Salary Payments → New Payment) → the staff member's bank shows → amount, mode, company bank → **Save** (always visible).
4. **Check a payment:** Checking → open the payment → company bank it went from, and the payee's full account, IFSC and bank → Check / Flag / Reject.
5. **Drill down a report:** tap a figure → it opens as a full page → tap deeper → **‹ Back** (or the phone's Back) returns step by step to the report.

## UI/UX feel
- Same SitePe look and colours. Drill-down pages keep their gradient header and totals cards, now using the whole screen.
- Forms: content scrolls, and the Save row stays fixed at the bottom. Money stays in Indian style with paise.
- Short, plain Hinglish messages that say what to do next ("Pehle slip banaiye").

## Implementation phases

### Phase 1 – now (MVP), in small separate pockets
1. Salary payment forms fit, Save always visible, the no-slip message with its buttons, staff bank details.
2. Slip edit with all lines (bonus, penalty, leave, monthly amount, named lines), Cancel slip and Make again.
3. Automatic monthly slips in the existing night job, the missed-month banner and the morning mail line.
4. Payee bank in Checking (website and phone app), and the party account picker on payments.
5. The shared popup frame fix: every popup fits.
6. Drill-down as a full page with Back, area by area (Salary and Insights first, then Current Status, then the others), and no blank refreshes.
7. The deep audit report, with red items fixed.

### Phase 2 – after Phase 1 is approved and published
- Salary from site attendance (haazri), where staff attendance is kept.
- Pay many staff in one go, with a bank upload file.
- Salary slip as PDF / WhatsApp to the staff member.
- The audit's amber items and the smaller review items from before (photo edge cases, salary filter details).
- The Phase 2 items already agreed earlier: 5 more phone Creates, offline forms, client registers, and night-job checks.

### Phase 3 – later
- Settings and rights inside the phone app, a daily summary, more client companies.
- Preparing for very large scale. Paid load tests or hosting changes happen only with your cost approval.

## Assumptions
- **Automatic slip run:**
  - On Live, the first automatic run is **1 February 2027**, for January's salaries.
  - December 2026 and earlier months are made with the button if needed.
  - Preview is tested with the button, never by waiting for the night.
- **Who is included:** active staff only. Staff who joined after the month ended or left before it began are skipped. Daily-rate staff get a slip that shows its days, and changing the days changes the amount.
- **Leave cut** uses that month's calendar days.
- **Full account number visibility:** only people who can open that entry (its View right or the Checking right) see the full number, IFSC and bank. Lists and reports keep showing only the last 4 digits.
- **Rollback:** the drill-down change can be switched back per area with one setting. Data and figures are never touched by the screen changes.
- **Delete:** no slip, payment or record is hard-deleted. "Delete" means **Cancel**, with history kept, as everywhere else in SitePe.
- **Quality and cost:**
  - Each pocket is checked once against its own written checklist, on phone and laptop sizes, using the test companies only (ST7301 / WA2606).
  - One independent review happens at the end of the phase. No random or repeated test runs, no paid services.
- **Publishing:** you alone publish. Live (production) gets nothing until you publish, and nothing is written to Live from here.
- The golden / diamond rules stay in force. Accounting, Checking, history, reversals, CA/Tally exports and company/site separation keep working exactly as they do today.
