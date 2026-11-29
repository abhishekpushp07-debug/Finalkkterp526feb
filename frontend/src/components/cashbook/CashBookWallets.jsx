import React from 'react';
import { ArrowRight } from 'lucide-react';
import { formatCurrency } from '../../services/api';

const money = v => (v == null ? '—' : formatCurrency(v));

const WalletRow = ({ w, i }) => (
  <tr className={`border-b border-slate-100 ${w.disabled ? 'bg-slate-50 text-slate-500' : ''}`} data-disabled={w.disabled ? 'true' : undefined} data-testid={`cash-book-wallet-${i}`}>
    <td className={`py-2 px-3 ${w.disabled ? '' : 'bg-white'}`}><p className={`font-medium ${w.disabled ? 'text-slate-600' : 'text-slate-800'}`}>{w.wallet}</p><p className="text-[11px] text-slate-400">{w.wallet_type}</p></td>
    {['opening', 'cash_in', 'cash_out', 'transfer_in', 'transfer_out', 'closing'].map(k => (
      <td key={k} className={`py-2 px-3 text-right tabular-nums whitespace-nowrap ${w.disabled ? 'text-slate-500' : k === 'closing' ? 'font-bold text-slate-900' : 'text-slate-700'}`}
        data-testid={`cash-book-wallet-${i}-${k}`}>{money(w[k])}</td>
    ))}
  </tr>
);

// Disabled wallets come last under their own heading: listed, never inside Opening / Closing (wallets).
export const CashBookWallets = ({ wallets, siteFilter }) => { const live = wallets.filter(w => !w.disabled), off = wallets.filter(w => w.disabled); return (
  <section className="rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden" data-testid="cash-book-wallets">
    <h3 className="px-4 py-3 font-bold text-slate-900 border-b border-slate-100">Wallet-wise hisaab{siteFilter && <span className="ml-2 text-xs font-normal text-amber-700" data-testid="cash-book-wallets-note">(poore wallet ka balance; site filter sirf upar ki entries par)</span>}</h3>
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead><tr className="bg-slate-50/70 border-b border-slate-200">
          {['Wallet', 'Opening', 'Cash aaya', 'Cash gaya', 'Transfer aaya', 'Transfer gaya', 'Closing'].map((h, i) => (
            <th key={h} className={`py-2 px-3 text-[10px] font-extrabold uppercase tracking-wider text-slate-600 ${i ? 'text-right' : 'text-left'}`}>{h}</th>
          ))}
        </tr></thead>
        <tbody>
          {live.map((w, i) => <WalletRow key={w.wallet_id} w={w} i={i} />)}
          {off.length > 0 && <tr className="border-b border-slate-200 bg-slate-100" data-testid="cash-book-disabled-heading">
            <td colSpan={7} className="py-1.5 px-3 text-[10px] font-extrabold uppercase tracking-wider text-slate-600">Disabled wallets (not in total)</td></tr>}
          {off.map((w, i) => <WalletRow key={w.wallet_id} w={w} i={live.length + i} />)}
        </tbody>
      </table>
    </div>
  </section>
); };

export const CashBookTransfers = ({ transfers }) => (
  <section className="rounded-2xl border border-amber-200 bg-amber-50/40 shadow-sm overflow-hidden" data-testid="cash-book-transfers">
    <h3 className="px-4 py-3 font-bold text-slate-900 border-b border-amber-100">Wallet se wallet transfer <span className="text-xs font-normal text-amber-800">(kharch nahi, sirf haath badla)</span></h3>
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <tbody>
          {transfers.map((t, i) => (
            <tr key={t.transfer_id} className="border-b border-amber-100/70" data-testid={`cash-book-transfer-${i}`}>
              <td className="py-2 px-3 whitespace-nowrap text-slate-600 bg-amber-50">{t.date}</td>
              <td className="py-2 px-3 min-w-[220px]"><span className="inline-flex items-center gap-1.5 font-medium text-slate-800">{t.from_wallet}<ArrowRight size={13} className="text-amber-700" />{t.to_wallet}</span></td>
              <td className="py-2 px-3 text-slate-600">{t.site}</td>
              <td className="py-2 px-3 text-slate-500 min-w-[160px]">{t.narration}</td>
              <td className="py-2 px-3 text-right tabular-nums font-semibold text-amber-800 whitespace-nowrap">{formatCurrency(t.amount)}</td>
              <td className="py-2 px-3 text-xs text-slate-500 whitespace-nowrap">{t.entry_no}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  </section>
);
