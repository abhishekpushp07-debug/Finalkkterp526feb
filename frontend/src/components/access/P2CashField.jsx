import React, { useEffect, useState } from 'react';
import api from '../../services/managedAxios';

export const P2CashField = ({ value, onChange, disabled }) => {
  const [wallets, setWallets] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    let active = true;
    api.get('/api/p2/collection-options').then(({ data }) => { if (active) setWallets(data.wallets || []); })
      .catch(() => { if (active) setError('Cash custody options are unavailable.'); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);
  return <div className="min-w-0">
    <label className="block text-sm" htmlFor="p2-cash-wallet">Cash received into *</label>
    <select id="p2-cash-wallet" required value={value || ''} disabled={disabled || loading}
      onChange={e => onChange(e.target.value)} className="block w-full min-w-0 max-w-full border rounded p-2 bg-white mt-1"
      data-testid="p2-receipt-cash-wallet">
      <option value="" data-testid="p2-cash-wallet-placeholder">{loading ? 'Loading…' : 'Select actual cash custody'}</option>
      {wallets.map(row => <option key={row.id} value={row.id} data-testid={`p2-cash-wallet-${row.id}`}>{row.name} · {row.wallet_type}</option>)}
    </select>
    {(error || (!loading && !wallets.length)) && <p role="status" className="text-xs text-amber-900 mt-2" data-testid="p2-cash-custody-error">{error || 'No active cash custody is available for your access.'}</p>}
  </div>;
};