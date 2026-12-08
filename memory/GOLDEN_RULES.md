# Owner's golden rules (2026-11-28) — follow always, never ask technical questions
Owner gave full technical authority. Only new cost / irreversible steps go to him for approval.
1. Protect what is built. Break nothing. Build on the original, no needless rebuild. No effect on Live JEELIVE.
2. Always small phases. Test + review each phase before moving on.
3. Architecture / DB / server / cache / Redis / logging ready for 1 million concurrent users. Claim capacity only after tests pass.
4. Never stop. If blocked (permission, failing test, storage), keep working on another safe part. Put needed cost/storage decisions to owner in time.
5. Give your best: fastest, lightest, capable, powerful — never at the cost of quality or safety.
- "We are at the end of production": never break while building new.
- Preview ONLY until owner says redeploy.
- Decision 2026-11-28: supplier many challans -> one bill = same supplier, ANY site.
- CHECKING GOLDEN RULE (owner, 2026-12): one rule for EVERY entry of every kind. Approve = value counts. Reject = goes to second opinion first; second opinion also rejects = final "Rejected": entry still shows (named Rejected) but its value is NOT counted anywhere. Flag = straight to second opinion. Today (before this work) only PC follows it; elsewhere reject = back to operator and still counted. Never again ask the owner module-wise technical questions about rejection.


- OWNER FACTS (2026-12-04, never ask again):
  - REAL entries start 1 Jan 2027. Everything before is TEST data: no migration / no "old entries" questions. A stored "rejected" is simply Rejected.
  - Business is LEDGER-PAYMENT: bills (and challans) sit on one side of the party ledger, payments on the other. A payment is never tied to a bill. A rejected bill only drops out of the bill side; payments are untouched. Never ask "bill paid then rejected" type questions.
  - Order chosen: Phase 2 (final Rejected out of every total) FIRST, then 2nd Opinion reminder, TDS deposit Checking + Edit (future dates allowed), P2 stuck cancel + P2 Edit on deal AND collection (reason, history, back to Checking).


- OWNER KHARCHA RULE (2026-12-07, final, never ask again; replaces 26 Nov lines for staff / lender / supplier advance):
  - SUPPLIER: kharcha = only its challan amount (until converted) / bill amount (after convert; bill edits go through Checking).
    Every supplier payment (Payment module or Wallet) shows in the Payment list but is NEVER kharcha. Supplier advance (paid beyond
    bill + challan) is only SHOWN ("itna advance diya"), never counted as kharcha.
  - EVERY OTHER INDIVIDUAL (labour contractor, subcontractor, staff salary, lender, bank, govt, transporter, consultant, rented, any new
    type): every payment given, advance included, whatever the bill (even zero), is kharcha of that site / company. Bank payment from the
    Payment module and cash from a Wallet both show in the Payment list and both are kharcha. Their bills / challans = dues record only.
  - Unbilled supplier challan: still kharcha AND part of the supplier's baaki; in the ledger show it in a different colour (yellow).
  - Work style: one module / pocket / phase at a time, go slow, think deep, never rush.


- LEDGER SYSTEM, NEVER BILL-WISE (owner 2026-12-07, repeated because it was forgotten — NEVER design against it):
  We create bills and we make payments; we work on the LEDGER, never on a bill. No "pay this bill", no bill-by-bill clearing,
  no FIFO matching. Example: bill 5 L + old dues 2 L, payments 8 L, 9 L, 12 L, 6 L — just a running ledger balance.
  A payment may be tagged to a DEAL (for that deal's own ledger), never to a bill.
- CONTRACTOR DEALS (owner 2026-12-07): 100% flexible. Many deals for one contractor on the same work; a deal can hold many
  stages, each stage its own pay mix (fixed / sq ft / attendance / any mix, e.g. half roof sq ft + half roof attendance);
  stages typed by hand OR taken from Work Programme (progress shown, billing manual). Separate ledger per deal + combined ledger.
  A Labour Register entry without a deal must land in a default deal. Old Deals tab to be removed (test phase).

- GOLDEN RULES PART 2 (owner 2026-12-08, never ask again):
  - NEVER ask the owner questions. Analyse and decide yourself (full authority). If something truly needs him, park it in
    /app/plan/plan_round_2026-12-08.md "Owner ke aane par" and ask on his visit; never stop work because of a question.
  - Keep working pocket by pocket until all work is done. Every pocket belongs to a phase; a pocket never disturbs another pocket.
  - Do not rush, give your best, be very sensitive to what is built: last phase, lightest + most powerful platform.
  - FILTERS: be flexible everywhere (e.g. site filter = many sites, never a silent reset to All).
  - RECENT FIRST: every screen with a list of transactions (dashboard drilldowns, ledgers, bills, CA Master Book / audit ...)
    gets a "Recent First" button at the top right. It only flips the order on screen; numbers, totals, report logic and exports untouched.

