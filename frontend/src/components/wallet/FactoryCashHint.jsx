import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Wallet, AlertTriangle } from 'lucide-react';
import { formatLedgerMoney as formatCurrency } from '../ledger/ledgerFormat';
import { walletApi } from './factoryCashApi';

export const FactoryCashHint = ({ amount, testId = 'factory-cash-hint' }) => {
  const [info, setInfo] = useState(null);
  useEffect(() => {
    walletApi.get('/api/roznamcha/factory-cash').then(r => setInfo(r.data)).catch(() => setInfo(null));
  }, []);
  if (!info) return null;
  if (!info.wallet) {
    return (
      <div className="p-3 rounded-lg mb-4 flex items-start gap-2 text-sm bg-red-50 text-red-700 border border-red-200" data-testid={`${testId}-missing`}>
        <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
        <span>No Factory Cash Wallet is set. Choose one in <Link to="/roznamcha/wallets" className="underline font-medium">Wallet Setup</Link> before saving a cash payment.</span>
      </div>
    );
  }
  const short = info.balance != null && Number(amount || 0) > info.balance;
  return (
    <div className={`p-3 rounded-lg mb-4 flex items-start gap-2 text-sm border ${short ? 'bg-red-50 text-red-700 border-red-200' : 'bg-teal-50 text-teal-800 border-teal-200'}`} data-testid={testId}>
      <Wallet className="w-4 h-4 mt-0.5 shrink-0" />
      <span>
        Cash is paid from <span className="font-semibold" data-testid={`${testId}-name`}>{info.wallet.name}</span>
        {info.balance != null && <> · balance <span className="font-semibold" data-testid={`${testId}-balance`}>{formatCurrency(info.balance)}</span></>}
        {short && <span className="block text-xs mt-0.5" data-testid={`${testId}-short`}>Not enough cash in the wallet for this amount; the save will be refused.</span>}
      </span>
    </div>
  );
};
