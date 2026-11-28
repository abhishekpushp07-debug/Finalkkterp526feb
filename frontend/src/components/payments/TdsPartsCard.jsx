import React from 'react';
import { Landmark } from 'lucide-react';
import { TdsChip, kindOf, rupees } from './TdsChip';

// Payment page: the two parts of a Payment + TDS, or the TDS of an Only TDS, with the challan no.
export const TdsPartsCard = ({ payment }) => {
  const kind = kindOf(payment);
  if (kind === 'payment') return null;
  const cells = [
    ...(kind === 'payment_tds' ? [['Paid to party', payment.party_amount, 'payment-part-party']] : []),
    ['Individual TDS to Govt', payment.tds_amount, 'payment-part-tds'],
    ...(kind === 'payment_tds' ? [['Total credited to party', payment.amount, 'payment-part-total']] : []),
  ];
  return (
    <div className="glass-card p-5 border-l-4 border-cyan-500" data-testid="payment-tds-parts">
      <div className="flex flex-wrap items-center gap-2 mb-3">
        <Landmark className="w-5 h-5 text-cyan-700" />
        <h3 className="font-semibold text-slate-800">Individual TDS</h3>
        <TdsChip kind={kind} testId="payment-detail-tds-chip" />
        <span className="text-sm text-slate-600 break-all" data-testid="payment-tds-challan">Challan no. {payment.tds_challan_no || '-'}</span>
      </div>
      <div className={`grid grid-cols-1 gap-3 ${cells.length > 1 ? 'sm:grid-cols-3' : ''}`}>
        {cells.map(([label, value, testId]) => (
          <div key={testId} className="rounded-lg bg-white/70 p-3 min-w-0">
            <p className="text-xs text-slate-500">{label}</p>
            <p className={`text-lg tabular-nums ${testId === 'payment-part-total' ? 'font-black text-emerald-800' : 'font-semibold text-slate-800'}`} data-testid={testId}>{rupees(value)}</p>
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-slate-500">{kind === 'tds_only' ? 'Yeh Individual TDS bank se Govt ko gaya; party ke khate me payment ki tarah judta hai.' : 'Dono hisse usi din, usi bank se gaye; party ke khate me Kul rakam judti hai.'}</p>
    </div>
  );
};
