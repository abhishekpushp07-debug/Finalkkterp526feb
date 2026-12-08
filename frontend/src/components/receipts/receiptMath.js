// Owner rule for a govt receipt: income = gross − retention; TDS / GST / other = kharcha that day; retention is income only when it comes.
export const PARTS = ['tds', 'gst', 'other'];
export const LABEL = { tds: 'TDS', gst: 'GST', other: 'Other', retention: 'Retention' };
// Named parts saved inside the Other deduction (its total stays in other_deduction).
export const OTHER_PARTS = [['seigniorage_fee', 'Royalty / Seigniorage'], ['time_extension_charge', 'Penalty / Time Extension'], ['labour_cess', 'Labour Cess']];
export const num = v => Number(v || 0);
const r2 = v => Math.round(v * 100) / 100;
export const rupee = v => num(v).toLocaleString('en-IN', { style: 'currency', currency: 'INR' });
export const otherParts = r => OTHER_PARTS.filter(([k]) => num(r[k])).map(([k, l]) => `${l} ${rupee(r[k])}`).join(', ');
// Owner note 8 Dec: every govt cut sits in one of three boxes (same saved fields; kharcha rule unchanged).
export const classes = r => [['tax-credit', 'Tax Credit', 'Income Tax (TDS) + GST', r2(num(r.tds_deduction) + num(r.gst_deduction)), 'bg-sky-50 border-sky-100 text-sky-900'],
  ['refundable', 'Refundable', 'Security Deposit / Retention', num(r.retention_deduction), 'bg-amber-50 border-amber-100 text-amber-900'],
  ['non-refundable', 'Non-refundable', otherParts(r) || 'Labour Cess, Royalty, Penalty, Other', num(r.other_deduction), 'bg-slate-50 border-slate-200 text-slate-800']];
export const split = r => {
  const gross = num(r.gross_amount), retention = num(r.retention_deduction);
  const kharcha = r2(PARTS.reduce((s, k) => s + num(r[`${k}_deduction`]), 0));
  return { gross, retention, kharcha, cut: r2(kharcha + retention), cheque: r2(gross - kharcha - retention), income: r2(gross - retention) };
};

export const pendingOf = p => Object.fromEntries([...PARTS, 'retention'].map(k => [k, r2(num(p?.balances?.[k]) + num(p?.refund_pending?.[k]))]));

export const settled = (events, component, kinds) => r2((events || []).filter(e => e.component === component && kinds.includes(e.kind)).reduce((s, e) => s + num(e.amount), 0));

export const lastDate = (receipt, events) => [receipt.receipt_date, ...(events || []).map(e => e.date)].sort().pop();

const BASE = { collection: c => (c === 'retention' ? 'Retention received' : `${LABEL[c]} refund received`), writeoff: c => `${LABEL[c]} closed — will not come` };
export const eventName = e => {
  if (e.kind === 'receipt_reversal') return 'Receipt reversed';
  const [kind, rev] = e.kind.split('_');
  const name = (BASE[kind] || (() => e.kind.replaceAll('_', ' ')))(e.component);
  return rev ? `Reversed: ${name}` : name;
};
export const eventEffect = e => (e.kind === 'collection' ? 'Income' : e.kind === 'collection_reversal' ? 'Income reversed' : e.kind === 'receipt_reversal' ? 'Receipt undone' : 'No profit change');
