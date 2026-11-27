import React, { useEffect, useState } from 'react';
import { formatLedgerMoney as formatCurrency } from '../ledger/ledgerFormat';
import { walletApi } from './factoryCashApi';
import { FactoryCashHint } from './FactoryCashHint';

// Cash salary / advance / loan kisht: Factory Cash by default, or any wallet this person may use.
export const CashWalletPicker = ({ value, onChange, amount, testId = 'cash-wallet' }) => {
  const [wallets, setWallets] = useState([]);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    walletApi.get('/api/daily-kharch/options').then(r => setWallets(r.data.wallets || [])).catch(() => setFailed(true));
  }, []);
  const chosen = wallets.find(w => w.id === value);
  const short = chosen && chosen.balance != null && Number(amount || 0) > chosen.balance;
  return (
    <div className="space-y-2 mb-4 min-w-0" data-testid={testId}>
      <label htmlFor={`${testId}-select`} className="text-xs font-medium text-slate-600 block">Cash kis wallet se diya</label>
      <select id={`${testId}-select`} data-testid={`${testId}-select`} className="w-full h-10 rounded-md border bg-white px-2 min-w-0 text-sm"
        value={value || ''} onChange={e => onChange(e.target.value)}>
        <option value="">Factory Cash wallet</option>
        {wallets.map(w => <option key={w.id} value={w.id}>{w.name}{w.balance != null ? ` · ${formatCurrency(w.balance)}` : ''}</option>)}
      </select>
      {failed && <p className="text-xs text-amber-700" data-testid={`${testId}-load-error`}>Baaki wallets load nahi hue; abhi sirf Factory Cash chun sakte hain.</p>}
      {!value && <FactoryCashHint amount={amount} testId={`${testId}-factory`} />}
      {chosen && (
        <p className={`text-xs ${short ? 'text-red-700' : 'text-teal-800'}`} data-testid={`${testId}-chosen`}>
          {short ? `${chosen.name} me itna paisa nahi hai; save nahi hoga.` : `Cash ${chosen.name} se jayega.`}
        </p>
      )}
    </div>
  );
};
