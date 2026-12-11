import React from 'react';
import { Landmark } from 'lucide-react';

// Checking (plan 11 Dec): the party's account the money went to, in full, beside the company bank it left from.
export const PayeeBank = ({ bank }) => (bank ? (
  <div className="rounded-xl border border-emerald-100 bg-emerald-50/40 p-3" data-testid="checking-payee-bank">
    <p className="mb-1 flex items-center gap-1.5 text-[10px] font-bold uppercase text-slate-400"><Landmark className="h-3.5 w-3.5" />Kis account me gaya</p>
    <p className="break-words text-sm font-bold text-slate-900" data-testid="checking-payee-name">{bank.banking_name || '-'}</p>
    <p className="break-all text-xs text-slate-700" data-testid="checking-payee-account">{bank.bank_name} · A/c {bank.account_no}{bank.ifsc ? ` · IFSC ${bank.ifsc}` : ''}</p>
    {bank.fallback && <p className="mt-1 text-[11px] font-semibold text-amber-700" data-testid="checking-payee-fallback">{bank.fallback}</p>}
  </div>
) : null);
