import React from 'react';
import { Link } from 'react-router-dom';
import { formatCurrency } from '../../services/api';

const VERDICT = {
  refund: ['bg-emerald-50 border-emerald-200 text-emerald-800', 'Refund milega'],
  aur_dena: ['bg-rose-50 border-rose-200 text-rose-800', 'Aur dena hai'],
  barabar: ['bg-slate-50 border-slate-200 text-slate-700', 'Barabar: na dena, na refund'],
};

const Tile = ({ id, title, value, hint }) => (
  <div className="rounded-xl border border-slate-200 bg-white/90 p-4 min-w-0" data-testid={`tax-box-${id}`}>
    <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">{title}</p>
    <p className="text-xl font-extrabold tabular-nums text-slate-900 break-words" data-testid={`tax-box-${id}-value`}>{formatCurrency(value)}</p>
    {hint && <p className="text-xs text-slate-500">{hint}</p>}
  </div>
);

// Owner 1E.4: credit + paid - tax bana. Tax bana is only information (no entry is made from it).
export const TaxBox = ({ data, taxDue, setTaxDue, canEdit, onSave, saving }) => {
  const b = data.box;
  const gst = data.head === 'gst';
  const [tone, word] = VERDICT[b.verdict] || ['bg-amber-50 border-amber-200 text-amber-800', ''];
  return (
    <section className="space-y-3" data-testid="tax-fy-box">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <Tile id="credit" title={gst ? 'GST cut by Govt (receipts)' : 'TDS credit (Govt ne kaata)'} value={b.credit} hint="Receipt se apne aap; dobara kharcha nahi" />
        <Tile id="paid" title="Tax jama kiya" value={b.paid} hint="Tax payment (kharcha 'Tax')" />
        <Tile id="refund" title="Refund aaya (is FY mein darj)" value={b.refund} hint="Other income" />
        <div className="rounded-xl border border-slate-200 bg-white/90 p-4 min-w-0 space-y-2">
          <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">{gst ? 'GST bana (is FY ka)' : 'Tax bana (is FY ka)'}</p>
          <div className="flex gap-2"><input type="number" step="0.01" min="0" value={taxDue} disabled={!canEdit} onChange={e => setTaxDue(e.target.value)} placeholder="Zaroori nahi"
            className="w-full min-w-0 rounded-lg border border-slate-300 px-3 py-1.5 text-sm tabular-nums" data-testid="tax-due-input" />
            {canEdit && <button type="button" onClick={onSave} disabled={saving} data-testid="tax-due-save" className="rounded-lg bg-emerald-600 px-3 text-sm font-bold text-white transition-colors hover:bg-emerald-700 disabled:opacity-50">Save</button>}</div>
        </div>
      </div>
      <div className={`rounded-xl border p-4 text-sm font-semibold ${tone}`} data-testid="tax-verdict">
        {b.verdict ? <>{word}{b.verdict !== 'barabar' && <> <span className="tabular-nums" data-testid="tax-verdict-amount">{formatCurrency(Math.abs(b.net))}</span></>}
          <span className="block text-xs font-normal opacity-80">{formatCurrency(b.credit)} credit + {formatCurrency(b.paid)} jama − {formatCurrency(b.refund)} refund aaya − {formatCurrency(b.tax_due)} bana</span></>
          : 'Tax bana bhariye (zaroori nahi): app batayega "Aur dena hai" ya "Refund milega".'}
      </div>
    </section>
  );
};

const KIND = { credit: 'text-emerald-700', payment: 'text-sky-700', refund: 'text-amber-700' };

const MONTH = m => new Date(`${m}-01T00:00:00`).toLocaleString('en-IN', { month: 'short', year: 'numeric' });
const GST_COLS = [['deposited', 'Hamne jama kiya'], ['govt_cut', 'Govt ne kaata (GST TDS)'], ['itc', 'Supplier bill ITC (GSTIN)'], ['itc_no_gstin', 'ITC, bina GSTIN']];

// Owner 1E.5: GST month by month, only information (no entry is made from it). Tap an amount: the entries behind it.
export const GstMonths = ({ months, onPick }) => (
  <div className="overflow-x-auto rounded-xl border border-emerald-200 bg-white/90" data-testid="gst-months">
    <p className="px-4 pt-3 text-sm font-bold text-slate-700">GST mahine ke hisaab se <span className="font-normal text-xs text-slate-500">· Rejected bill nahi gina; bina GSTIN wale ka ITC alag</span></p>
    <table className="w-full text-sm">
      <thead><tr className="text-left text-xs text-slate-500"><th className="p-3">Mahina</th>{GST_COLS.map(([k, h]) => <th key={k} className="p-3 text-right">{h}</th>)}</tr></thead>
      <tbody>{months.map(m => (
        <tr key={m.month} className="border-t" data-testid={`gst-month-${m.month}`}><td className="p-3 font-semibold">{MONTH(m.month)}</td>
          {GST_COLS.map(([k, h]) => <td key={k} className="p-3 text-right tabular-nums" data-testid={`gst-month-${m.month}-${k}`}>{m[k]
            ? <button type="button" className="underline decoration-dotted hover:text-emerald-700" onClick={() => onPick({ month: m.month, part: k, title: `${h} · ${MONTH(m.month)}` })}
              data-testid={`gst-month-${m.month}-${k}-open`}>{formatCurrency(m[k])}</button> : formatCurrency(m[k])}</td>)}</tr>))}
        {!months.length && <tr><td colSpan={5} className="p-6 text-center text-slate-500" data-testid="gst-months-empty">Is FY mein GST ki koi entry nahi</td></tr>}
      </tbody>
      {months.length > 0 && <tfoot><tr className="border-t font-bold"><td className="p-3">Total</td>{GST_COLS.map(([k]) => (
        <td key={k} className="p-3 text-right tabular-nums" data-testid={`gst-months-total-${k}`}>{formatCurrency(months.reduce((s, m) => s + m[k], 0))}</td>))}</tr></tfoot>}
    </table>
  </div>
);

export const TaxLedger = ({ lines }) => (
  <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white/90" data-testid="tax-ledger">
    <table className="w-full text-sm">
      <thead><tr className="text-left text-xs text-slate-500">{['Date', 'Entry', 'Ref', 'Site / period', 'Amount'].map(h => <th key={h} className="p-3">{h}</th>)}</tr></thead>
      <tbody>{lines.map((l, i) => (
        <tr key={`${l.kind}-${l.ref}-${i}`} className="border-t" data-testid={`tax-line-${i}`}>
          <td className="p-3 whitespace-nowrap">{l.date}</td><td className={`p-3 font-semibold ${KIND[l.kind]}`}>{l.label}</td>
          <td className="p-3">{l.link ? <Link to={l.link} className="underline decoration-dotted" data-testid={`tax-line-link-${i}`}>{l.ref || 'Open'}</Link> : l.ref}{l.ra_bill_no ? ` · ${l.ra_bill_no}` : ''}{l.challan ? ` · Challan ${l.challan}` : ''}</td>
          <td className="p-3">{l.site || l.period || '-'}</td><td className="p-3 text-right font-bold tabular-nums">{formatCurrency(l.amount)}</td>
        </tr>))}
        {!lines.length && <tr><td colSpan={5} className="p-6 text-center text-slate-500" data-testid="tax-ledger-empty">Is FY mein koi entry nahi</td></tr>}
      </tbody>
    </table>
  </div>
);
