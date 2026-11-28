"""Pocket 21 (2026-11-28): words only. TDS we cut from a party (bill or payment) = "Individual TDS"; TDS Govt cut from our receipts = "Govt TDS"
where both appear together. No key, field, number or Tally ledger name changes. Each replacement must match exactly once."""
import sys
B, F = "/app/backend/", "/app/frontend/src/"
EDITS = [
 # ---- backend: payment kinds and messages
 (B+"payment_tds.py", 'KINDS = {PAYMENT: "Payment", WITH_TDS: "Payment + TDS", ONLY_TDS: "Only TDS"}', 'KINDS = {PAYMENT: "Payment", WITH_TDS: "Payment + Individual TDS", ONLY_TDS: "Only Individual TDS"}'),
 (B+"payment_tds.py", '"Choose Payment, Payment + TDS or Only TDS"', '"Choose Payment, Payment + Individual TDS or Only Individual TDS"'),
 (B+"payment_tds.py", '"TDS can be saved only with Payment + TDS or Only TDS"', '"Individual TDS can be saved only with Payment + Individual TDS or Only Individual TDS"'),
 (B+"payment_tds.py", '"TDS goes to Govt only from a bank account; a cash payment stays the Payment kind"', '"Individual TDS goes to Govt only from a bank account; a cash payment stays the Payment kind"'),
 (B+"payment_tds.py", '"TDS to Govt must be greater than 0"', '"Individual TDS to Govt must be greater than 0"'),
 (B+"payment_tds.py", '"TDS challan no. is required"', '"Individual TDS challan no. is required"'),
 (B+"payment_tds.py", '"Only TDS cannot be linked to a bill, salary slip or loan"', '"Only Individual TDS cannot be linked to a bill, salary slip or loan"'),
 (B+"payment_tds.py", '"Only TDS: the amount must be the TDS to Govt"', '"Only Individual TDS: the amount must be the Individual TDS to Govt"'),
 (B+"payment_tds.py", 'f"TDS cancelled · challan {challan}" if amount < 0 else f"TDS deposited with Govt · challan {challan}"', 'f"Individual TDS cancelled · challan {challan}" if amount < 0 else f"Individual TDS deposited with Govt · challan {challan}"'),
 (B+"routers/supplier_settlements.py", '"Only TDS cannot be linked to a bill, salary slip or loan"', '"Only Individual TDS cannot be linked to a bill, salary slip or loan"'),
 # ---- backend: bill TDS deposit messages
 (B+"bill_settlement_events.py", '"TDS deposit date cannot be before the bill date"', '"Individual TDS deposit date cannot be before the bill date"'),
 (B+"bill_settlement_events.py", '"TDS deposit is more than the TDS still to deposit on this bill"', '"Individual TDS deposit is more than the Individual TDS still to deposit on this bill"'),
 (B+"bill_settlement_events.py", '"This bill is waiting in Checking. Get it checked, then deposit its TDS"', '"This bill is waiting in Checking. Get it checked, then deposit its Individual TDS"'),
 (B+"bill_settlement_events.py", '"This reference is already used for a TDS deposit from this bank account"', '"This reference is already used for an Individual TDS deposit from this bank account"'),
 (B+"bill_settlement_events.py", '"TDS deposit saved; the bill goes back to Checking"', '"Individual TDS deposit saved; the bill goes back to Checking"'),
 # ---- backend: ledgers, books, reports
 (B+"trade_ledger.py", '"Tax withheld; not supplier cash paid"', '"Individual TDS withheld; not supplier cash paid"'),
 (B+"bank_book_report.py", '"bill_withholding_remittances": "TDS deposited"', '"bill_withholding_remittances": "Individual TDS deposited"'),
 (B+"bank_book_report.py", '("TDS cancelled" if value < 0', '("Individual TDS cancelled" if value < 0'),
 (B+"audit_reports.py", '"bill_withholding_remittances": "TDS deposit"', '"bill_withholding_remittances": "Individual TDS deposit"'),
 (B+"company_cash_report.py", '("operating", "TDS / tax deposited", "out", "supplier_bills")', '("operating", "Individual TDS deposited", "out", "supplier_bills")'),
 (B+"site_inactive_facts.py", '("TDS Remittances", "remittance_date", "amount")', '("Individual TDS deposits", "remittance_date", "amount")'),
 (B+"liability_reports.py", '"supplier_withholding": "TDS withheld (to deposit)"', '"supplier_withholding": "Individual TDS withheld (to deposit)"'),
 (B+"liability_reports.py", '"Govt receipt recoverable (TDS / GST / other / earned retention)"', '"Govt receipt recoverable (Govt TDS / GST / other / earned retention)"'),
 (B+"quality_reports.py", 'line("TDS deducted from parties, still to deposit"', 'line("Individual TDS deducted from parties, still to deposit"'),
 (B+"quality_reports.py", '"TDS at a higher rate applies without PAN — collect the PAN"', '"Individual TDS at a higher rate applies without PAN — collect the PAN"'),
 (B+"quality_reports.py", 'line("TDS deducted by govt on receipts (claim in income tax)"', 'line("Govt TDS deducted on our receipts (claim in income tax)"'),
 (B+"dues_book.py", '"TDS ki entry"', '"Individual TDS ki entry"'),
 (B+"universal_book/chapters_parties.py", '"tds": "TDS (your entry)"', '"tds": "Individual TDS (your entry)"'),
 (B+"current_status_comparisons.py", '"Paid = cash/bank paid + TDS you entered + advance', '"Paid = cash/bank paid + Individual TDS you entered + advance'),
 # ---- backend: Audit (CA)
 (B+"audit_book.py", '("other_out", "FD placed and TDS deposited", "paid",', '("other_out", "FD placed and Individual TDS deposited", "paid",'),
 (B+"audit_book.py", '"Every govt receipt with TDS, GST, retention and other deductions."', '"Every govt receipt with Govt TDS, GST, retention and other deductions."'),
 (B+"audit_book.py", '["tds", "TDS", M], ["gst", "GST", M], ["retention", "Retention", M]', '["tds", "Govt TDS", M], ["gst", "GST", M], ["retention", "Retention", M]'),
 (B+"audit_book.py", 'ref=t.get("reference") or t.get("reference_no") or "", kind="TDS deposited",', 'ref=t.get("reference") or t.get("reference_no") or "", kind="Individual TDS deposited",'),
 (B+"audit_book.py", 'ref=p.get("tds_challan_no") or "", kind="TDS deposited", mode=BANK,', 'ref=p.get("tds_challan_no") or "", kind="Individual TDS deposited", mode=BANK,'),
 # ---- backend: CA Master Book (section titles / keys stay)
 (B+"ca_book/reports.py", "with TDS {'is' if d.tds_left['bills'] == 1 else 'are'} not In Audit, so the TDS sheet leaves \"", "with Individual TDS {'is' if d.tds_left['bills'] == 1 else 'are'} not In Audit, so the TDS sheet leaves \""),
 (B+"ca_book/reports.py", 'b.col("tds", "TDS cut by Govt", R), b.col("gst_cut", "GST cut by Govt", R)', 'b.col("tds", "Govt TDS cut", R), b.col("gst_cut", "GST cut by Govt", R)'),
 (B+"ca_book/reports.py", 'b.tile("TDS with Govt", total(govt, "tds"), sub="cut from our receipts")', 'b.tile("Govt TDS", total(govt, "tds"), sub="cut from our receipts")'),
 (B+"ca_book/reports.py", 'b.tile("TDS still to deposit", due, sub="cut on party bills")', 'b.tile("Individual TDS still to deposit", due, sub="cut on party bills and payments")'),
 (B+"ca_book/reports.py", '"TDS with Govt", "TDS the Govt cut from our receipts, and TDS we cut on party bills", [', '"TDS with Govt", "Govt TDS: cut by Govt from our receipts · Individual TDS: we cut on party bills and payments", ['),
 (B+"ca_book/reports.py", 'b.tile("TDS cut by Govt", total(govt, "tds"), sub="to claim in the return"), b.tile("TDS we cut on party bills", total(held, "tds"), sub="in this period")',
                          'b.tile("Govt TDS cut", total(govt, "tds"), sub="to claim in the return"), b.tile("Individual TDS we cut", total(held, "tds"), sub="bills + payments, in this period")'),
 (B+"ca_book/reports.py", 'b.tile("TDS deposited", total(held, "paid"), sub="in this period"), b.tile("TDS still to deposit", total(held, "due"), sub=f"as on {day_text(d.end)}")',
                          'b.tile("Individual TDS deposited", total(held, "paid"), sub="in this period"), b.tile("Individual TDS still to deposit", total(held, "due"), sub=f"as on {day_text(d.end)}")'),
 (B+"ca_book/reports.py", 'b.heading("TDS the Govt cut from our receipts")', 'b.heading("Govt TDS: cut by Govt from our receipts")'),
 (B+"ca_book/reports.py", 'b.col("tds", "TDS cut", R)], quarters,', 'b.col("tds", "Govt TDS cut", R)], quarters,'),
 (B+"ca_book/reports.py", 'b.col("tds", "TDS cut", R)], sites,', 'b.col("tds", "Govt TDS cut", R)], sites,'),
 (B+"ca_book/reports.py", 'b.col("tds", "TDS cut", R), b.col("amount", "Net received", R)], govt,', 'b.col("tds", "Govt TDS cut", R), b.col("amount", "Net received", R)], govt,'),
 (B+"ca_book/reports.py", 'b.heading("TDS we cut on party bills")', 'b.heading("Individual TDS: we cut on party bills and payments")'),
 (B+"ca_book/reports.py", 'b.col("bill", "Bill amount", R), b.col("tds", "TDS cut", R), b.col("paid", "TDS deposited", R), b.col("due", "Still to deposit", R)], held,',
                          'b.col("bill", "Bill amount", R), b.col("tds", "Individual TDS cut", R), b.col("paid", "Individual TDS deposited", R), b.col("due", "Still to deposit", R)], held,'),
 (B+"ca_book/reports.py", 'deposits and b.table("TDS deposited in this period",', 'deposits and b.table("Individual TDS deposited in this period",'),
 (B+"ca_book/reports.py", "with TDS {b.fmt(d.tds_left['tds'], 'money', 'exact')} that", "with Individual TDS {b.fmt(d.tds_left['tds'], 'money', 'exact')} that"),
 (B+"ca_book/reports.py", "+ (f\"; TDS deposited on {'it'", "+ (f\"; Individual TDS deposited on {'it'"),
 (B+"ca_book/reports.py", "listed in 'FD placed and TDS deposited')", "listed in 'FD placed and Individual TDS deposited')"),
 (B+"ca_book/reports.py", 'f"Included above: TDS cut on payments (Payment + TDS / Only TDS), ', 'f"Included above: Individual TDS cut on payments (Payment + Individual TDS / Only Individual TDS), '),
 (B+"ca_book/reports.py", 'b.col("gross", "Gross", R), b.col("tds", "TDS", R), b.col("gst", "GST", R), b.col("retention", "Retention", R), b.col("other", "Other deduction", R),',
                          'b.col("gross", "Gross", R), b.col("tds", "Govt TDS", R), b.col("gst", "GST", R), b.col("retention", "Retention", R), b.col("other", "Other deduction", R),'),
 (B+"ca_book/reports.py", 'b.tile("TDS cut", total(rows, "tds")), b.tile("GST cut", total(rows, "gst"))', 'b.tile("Govt TDS cut", total(rows, "tds")), b.tile("GST cut", total(rows, "gst"))'),
 (B+"ca_book/reports.py", 'b.table("FD, TDS deposit and other bank movement",', 'b.table("FD, Individual TDS deposit and other bank movement",'),
 (B+"ca_book/tally.py", '"Payment + TDS / Only TDS: the TDS part is its own voucher', '"Payment + Individual TDS / Only Individual TDS: the Individual TDS part is its own voucher'),
 # ---- frontend: payment kinds
 (F+"components/payments/TdsChip.jsx", "export const KIND_LABEL = { payment: 'Payment', payment_tds: 'Payment + TDS', tds_only: 'Only TDS' };", "export const KIND_LABEL = { payment: 'Payment', payment_tds: 'Payment + Individual TDS', tds_only: 'Only Individual TDS' };"),
 (F+"components/payments/TdsChip.jsx", "{label || KIND_LABEL[kind] || 'TDS'}", "{label || KIND_LABEL[kind] || 'Individual TDS'}"),
 (F+"components/payments/PaymentKindPicker.jsx", "{ key: 'payment_tds', label: 'Payment + TDS', line: 'Party ko paisa, aur TDS usi din Govt ko', icon: Split },", "{ key: 'payment_tds', label: 'Payment + Individual TDS', line: 'Party ko paisa, aur Individual TDS usi din Govt ko', icon: Split },"),
 (F+"components/payments/PaymentKindPicker.jsx", "{ key: 'tds_only', label: 'Only TDS', line: 'Sirf TDS Govt ko, party ke khate me', icon: Landmark },", "{ key: 'tds_only', label: 'Only Individual TDS', line: 'Sirf Individual TDS Govt ko, party ke khate me', icon: Landmark },"),
 (F+"pages/PaymentFormPage.js", "{ tds_only: 'Bill se judi payment me Only TDS nahi' }", "{ tds_only: 'Bill se judi payment me Only Individual TDS nahi' }"),
 (F+"pages/PaymentFormPage.js", "toast.error('Payment kind chuniye: Payment, Payment + TDS ya Only TDS')", "toast.error('Payment kind chuniye: Payment, Payment + Individual TDS ya Only Individual TDS')"),
 (F+"pages/PaymentFormPage.js", "toast.error('TDS to Govt must be greater than 0')", "toast.error('Individual TDS to Govt must be greater than 0')"),
 (F+"pages/PaymentFormPage.js", "toast.error('TDS challan no. is required')", "toast.error('Individual TDS challan no. is required')"),
 (F+"pages/PaymentFormPage.js", "${kind === 'payment' ? 'Payment' : kind === 'tds_only' ? 'Only TDS' : 'Payment + TDS'} created!", "${kind === 'payment' ? 'Payment' : kind === 'tds_only' ? 'Only Individual TDS' : 'Payment + Individual TDS'} created!"),
 (F+"pages/PaymentFormPage.js", "'Company ka bank account (TDS kahan se gaya) *'", "'Company ka bank account (Individual TDS kahan se gaya) *'"),
 (F+"pages/PaymentFormPage.js", 'data-testid="payment-tds-same-bank">TDS bhi isi bank se, isi din Govt ko jaata hai. Reference party wale paise ka hai; TDS ka challan neeche.', 'data-testid="payment-tds-same-bank">Individual TDS bhi isi bank se, isi din Govt ko jaata hai. Reference party wale paise ka hai; Individual TDS ka challan neeche.'),
 (F+"components/payments/TdsAmountFields.jsx", 'label="TDS to Govt *"', 'label="Individual TDS to Govt *"'),
 (F+"components/payments/TdsAmountFields.jsx", "<Label>TDS challan no. *</Label>", "<Label>Individual TDS challan no. *</Label>", 2),
 (F+"components/payments/TdsAmountFields.jsx", "{share !== null ? `TDS = ${share}% of total` : 'TDS = — of total'} · TDS usi din, isi bank se Govt ko jaata hai.", "{share !== null ? `Individual TDS = ${share}% of total` : 'Individual TDS = — of total'} · Individual TDS usi din, isi bank se Govt ko jaata hai."),
 (F+"components/payments/TdsAmountFields.jsx", "Bill Kul rakam (party + TDS) se chukta hota hai", "Bill Kul rakam (party + Individual TDS) se chukta hota hai"),
 (F+"components/payments/TdsPartsCard.jsx", "['TDS to Govt', payment.tds_amount, 'payment-part-tds'],", "['Individual TDS to Govt', payment.tds_amount, 'payment-part-tds'],"),
 (F+"components/payments/TdsPartsCard.jsx", '<h3 className="font-semibold text-slate-800">TDS</h3>', '<h3 className="font-semibold text-slate-800">Individual TDS</h3>'),
 (F+"components/payments/TdsPartsCard.jsx", "'Yeh TDS bank se Govt ko gaya;", "'Yeh Individual TDS bank se Govt ko gaya;"),
 (F+"components/payments/BillTdsNote.jsx", "<span>Is party ke bill par {rupees(due)} TDS pehle se kata hai, Govt me jama karna baaki. Woh bill page ke 'Deposit TDS' se jama hota hai; yahan TDS kaatne se do baar katega.</span>",
                                          "<span>Is party ke bill par {rupees(due)} Individual TDS pehle se kata hai, Govt me jama karna baaki. Woh bill page ke 'Deposit Individual TDS' se jama hota hai; yahan Individual TDS kaatne se do baar katega.</span>"),
 (F+"pages/PaymentDetailPage.js", "kindOf(payment) === 'tds_only' ? 'TDS to Govt' : 'Payment Amount'", "kindOf(payment) === 'tds_only' ? 'Individual TDS to Govt' : 'Payment Amount'"),
 (F+"pages/PaymentsPage.js", "['Payment No','Date','Type','Kind','Site','Party','Mode','Amount','TDS','TDS challan','Status']", "['Payment No','Date','Type','Kind','Site','Party','Mode','Amount','Individual TDS','Individual TDS challan','Status']"),
 (F+"pages/PaymentsPage.js", "{ payment_tds: 'Payment + TDS', tds_only: 'Only TDS' }[kindOf(p)] || 'Payment'", "KIND_LABEL[kindOf(p)]"),
 (F+"pages/PaymentsPage.js", "import { TdsChip, kindOf, rupees } from '../components/payments/TdsChip';", "import { KIND_LABEL, TdsChip, kindOf, rupees } from '../components/payments/TdsChip';"),
 (F+"pages/PaymentsPage.js", 'data-testid={`payment-tds-line-${r.id}`}>TDS {rupees(r.tds_amount)}', 'data-testid={`payment-tds-line-${r.id}`}>Individual TDS {rupees(r.tds_amount)}'),
 (F+"pages/CheckingPage.js", '<span className="text-[10px] font-semibold text-cyan-800">TDS {rupees(entry.tds_amount)}</span>', '<span className="text-[10px] font-semibold text-cyan-800">Individual TDS {rupees(entry.tds_amount)}</span>'),
 (F+"components/wallet/CancelPaymentDialog.jsx", "</>}TDS {formatLedgerMoney(payment.tds_amount)}.</>}", "</>}Individual TDS {formatLedgerMoney(payment.tds_amount)}.</>}"),
 # ---- frontend: ledger words
 (F+"components/ledger/LedgerEntries.jsx", "withholding: 'Tax withheld (TDS) · noncash'", "withholding: 'Individual TDS withheld · noncash'"),
 (F+"components/ledger/LedgerEntries.jsx", "tax_remittance: 'TDS deposited'", "tax_remittance: 'Individual TDS deposited'"),
 (F+"components/ledger/LedgerEntries.jsx", "payment_tds: 'TDS deposited', payment_tds_reversal: 'TDS reversal', salary_tds: 'Salary TDS deposited', salary_tds_reversal: 'Salary TDS reversal'",
                                           "payment_tds: 'Individual TDS deposited', payment_tds_reversal: 'Individual TDS reversal', salary_tds: 'Salary · Individual TDS deposited', salary_tds_reversal: 'Salary · Individual TDS reversal'"),
 # ---- frontend: bill TDS
 (F+"pages/BillFormPage.js", '<Label htmlFor="bill-withholding-amount">Tax withheld (TDS)</Label>', '<Label htmlFor="bill-withholding-amount">Individual TDS withheld</Label>'),
 (F+"pages/BillFormPage.js", "'TDS is cut on this bill, so it is kept In Audit: the CA sees the TDS cut and the TDS deposited.' : 'TDS is cut on this bill but the Audit switch is OFF: the CA\\'s TDS sheet will leave this bill out.'",
                             "'Individual TDS is cut on this bill, so it is kept In Audit: the CA sees the Individual TDS cut and deposited.' : 'Individual TDS is cut on this bill but the Audit switch is OFF: the CA\\'s TDS sheet will leave this bill out.'"),
 (F+"components/BillLiabilityPanel.jsx", "toast.success(action.kind === 'remit' ? 'TDS deposit recorded' : 'Retention updated')", "toast.success(action.kind === 'remit' ? 'Individual TDS deposit recorded' : 'Retention updated')"),
 (F+"components/BillLiabilityPanel.jsx", "['Tax withheld (TDS)', 'withholding_amount'], ['TDS deposited', 'withholding_remitted'], ['TDS still to deposit', 'withholding_due']",
                                         "['Individual TDS withheld', 'withholding_amount'], ['Individual TDS deposited', 'withholding_remitted'], ['Individual TDS still to deposit', 'withholding_due']"),
 (F+"components/BillLiabilityPanel.jsx", '<Landmark className="w-4 h-4 mr-2" />Deposit TDS</Button>', '<Landmark className="w-4 h-4 mr-2" />Deposit Individual TDS</Button>'),
 (F+"components/BillLiabilityPanel.jsx", '<p className="font-medium text-sm">TDS deposited · {formatCurrency(e.amount)}</p>', '<p className="font-medium text-sm">Individual TDS deposited · {formatCurrency(e.amount)}</p>'),
 (F+"components/BillLiabilityPanel.jsx", "'Deposit TDS (tax withheld on this bill)'", "'Deposit Individual TDS (withheld on this bill)'"),
 (F+"components/BillLiabilityPanel.jsx", '<Label htmlFor="settlement-remittance-reference">TDS challan / bank reference</Label>', '<Label htmlFor="settlement-remittance-reference">Individual TDS challan / bank reference</Label>'),
 (F+"components/positionParts.js", "tds: 'TDS (your entry)'", "tds: 'Individual TDS (your entry)'"),
 (F+"components/positionParts.js", 'TDS is counted only where you entered "Tax withheld (TDS)" on a bill.', 'Individual TDS is counted where you entered it on a bill ("Individual TDS withheld") or a payment (Payment + Individual TDS / Only Individual TDS).'),
 # ---- frontend: reports and Audit (mixed places)
 (F+"components/reports/incomeReportConfig.js", "['period_withholding', 'TDS withheld from parties'], ['period_tax_remitted', 'TDS deposited'], ['tax_due', 'TDS still to deposit'], ['opening_tax_due', 'Opening TDS due']",
                                               "['period_withholding', 'Individual TDS withheld from parties'], ['period_tax_remitted', 'Individual TDS deposited'], ['tax_due', 'Individual TDS still to deposit'], ['opening_tax_due', 'Opening Individual TDS due']"),
 (F+"components/reports/registerReportConfig.js", "['withholding_amount', 'TDS']", "['withholding_amount', 'Individual TDS']"),
 (F+"components/reports/controlReportConfig.js", "money('tds_held', 'of which TDS')", "money('tds_held', 'of which Individual TDS')"),
 (F+"components/reports/controlReportConfig.js", "['tds_to_deposit_amount', 'TDS to deposit'], ['govt_tds_amount', 'TDS by govt (26AS)']", "['tds_to_deposit_amount', 'Individual TDS to deposit'], ['govt_tds_amount', 'Govt TDS (26AS)']"),
 (F+"pages/AuditBookPage.js", "sub={`Govt gross ${rupees(s.govt_gross)} · TDS ${rupees(s.govt_tds)}", "sub={`Govt gross ${rupees(s.govt_gross)} · Govt TDS ${rupees(s.govt_tds)}"),
 (F+"components/ca/EntriesBook.jsx", "sub={`Govt gross ${rupees(s.govt_gross)} · TDS ${rupees(s.govt_tds)}", "sub={`Govt gross ${rupees(s.govt_gross)} · Govt TDS ${rupees(s.govt_tds)}"),
 (F+"components/audit/auditExport.js", "other_out: 'FD and TDS'", "other_out: 'FD and Individual TDS'"),
 (F+"components/audit/auditExport.js", "['  TDS deducted', s.govt_tds]", "['  Govt TDS deducted', s.govt_tds]"),
 (F+"components/audit/auditKit.jsx", "gross: 'Gross', tds: 'TDS',", "gross: 'Gross', tds: 'Govt TDS',"),
 (F+"components/insights/ExpenseAggregateModal.jsx", "const govtSub = `TDS: ${fmt(eb?.govt_expense_tds || 0)}", "const govtSub = `Govt TDS: ${fmt(eb?.govt_expense_tds || 0)}"),
 (F+"components/insights/ExpenseAggregateModal.jsx", "[['TDS deduction', eb.govt_expense_tds]", "[['Govt TDS deduction', eb.govt_expense_tds]"),
]
dry = "--dry" in sys.argv
texts, bad = {}, []
for edit in EDITS:
    path, old, new, count = (*edit, 1) if len(edit) == 3 else edit
    s = texts.setdefault(path, open(path).read())
    if s.count(old) != count:
        bad.append((path, s.count(old), old[:90]))
        continue
    texts[path] = s.replace(old, new)
if bad:
    for b in bad: print("NO MATCH", b)
    sys.exit(1)
if not dry:
    for path, s in texts.items(): open(path, "w").write(s)
print(("checked " if dry else "written ") + f"{len(EDITS)} edits in {len(texts)} files")
