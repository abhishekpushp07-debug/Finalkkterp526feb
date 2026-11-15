import React from 'react';
import { Link } from 'react-router-dom';
import { Wallet } from 'lucide-react';

export const CashWalletCard = ({ source, testId }) => (
  <div className="glass-card p-4" data-testid={testId}>
    <div className="flex items-center gap-2 text-slate-500 text-sm mb-1"><Wallet className="w-4 h-4" />{Number(source.amount) < 0 ? 'Cash returned to' : 'Paid from'}</div>
    {source.cash_wallet_id ? (
      <Link to={`/roznamcha/ledger/${source.cash_wallet_id}`} className="font-semibold text-teal-700 underline break-words" data-testid={`${testId}-link`}>
        {source.cash_wallet_name || 'Cash wallet'}
      </Link>
    ) : (
      <p className="font-semibold text-slate-500" data-testid={`${testId}-none`}>Not in any wallet</p>
    )}
  </div>
);
