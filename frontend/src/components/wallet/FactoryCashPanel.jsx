import React, { useEffect, useState, useCallback } from 'react';
import { Factory, Link2, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { formatDate } from '../../services/api';
import { formatLedgerMoney as formatCurrency } from '../ledger/ledgerFormat';
import { walletApi, errorText } from './factoryCashApi';

const UnlinkedList = ({ rows }) => (
  <ul className="mt-2 space-y-1" data-testid="factory-cash-unlinked-list">
    {rows.map(r => (
      <li key={r.id} className="text-xs flex flex-wrap gap-x-2" data-testid={`factory-cash-unlinked-${r.id}`}>
        <span className="font-mono">{r.no}</span><span>{formatDate(r.date)}</span><span className="font-semibold">{formatCurrency(r.amount)}</span>
      </li>
    ))}
  </ul>
);

export const FactoryCashPanel = ({ refreshKey, onChanged }) => {
  const [info, setInfo] = useState(null);
  const [linking, setLinking] = useState(false);
  const load = useCallback(() => walletApi.get('/api/roznamcha/factory-cash').then(r => setInfo(r.data)).catch(() => setInfo(null)), []);
  useEffect(() => { load(); }, [load, refreshKey]);

  const linkAll = async () => {
    setLinking(true);
    try {
      const r = await walletApi.post('/api/roznamcha/factory-cash/link-existing');
      toast.success(r.data.message);
      load(); onChanged?.();
    } catch (err) { toast.error(errorText(err, 'Could not link earlier cash payments')); load(); }
    finally { setLinking(false); }
  };

  if (!info) return null;
  const pending = info.unlinked || [];
  return (
    <div className="mt-5 rounded-xl border border-amber-200 bg-amber-50/70 p-4" data-testid="factory-cash-panel">
      <div className="flex items-start gap-3">
        <div className="p-2 rounded-lg bg-amber-500 text-white"><Factory className="w-5 h-5" /></div>
        <div className="flex-1 min-w-0">
          {info.wallet ? (
            <p className="text-sm text-amber-900" data-testid="factory-cash-current">
              <span className="font-semibold">{info.wallet.name}</span> pays every cash payment in the app
              {info.balance != null && <> · balance <span className="font-semibold" data-testid="factory-cash-balance">{formatCurrency(info.balance)}</span></>}
            </p>
          ) : (
            <p className="text-sm text-amber-900" data-testid="factory-cash-none">No Factory Cash Wallet yet. Pick an office wallet below with “Use for cash payments”. Cash payments are refused until then.</p>
          )}
          <p className="text-xs text-amber-700 mt-1">Cash coming in (staff refunds, other income) is not added to any wallet.</p>
          {info.wallet && pending.length > 0 && (
            <div className="mt-3">
              <p className="text-xs font-medium text-amber-900">{pending.length} earlier cash {pending.length === 1 ? 'entry is' : 'entries are'} not yet taken from this wallet:</p>
              <UnlinkedList rows={pending} />
              <Button size="sm" className="mt-2 h-8 bg-amber-600 hover:bg-amber-700" data-access-permission="finance.roznamcha.edit" disabled={linking} onClick={linkAll} data-testid="factory-cash-link-btn">
                {linking ? <Loader2 className="w-3.5 h-3.5 mr-1 animate-spin" /> : <Link2 className="w-3.5 h-3.5 mr-1" />}Take them from {info.wallet.name}
              </Button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
