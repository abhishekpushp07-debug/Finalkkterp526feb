import React, { useEffect, useState } from 'react';
import axios from '../../../services/managedAxios';
import { Link } from 'react-router-dom';
import { formatCurrency, formatDate } from '../../../services/api';

const WHEN = { before_gst: 'GST se pehle', after_gst: 'GST ke baad' };
const Row = ({ label, value, testId, minus }) => (
  <div className="flex justify-between gap-3 text-sm" data-testid={testId}><span className="min-w-0 text-slate-600">{label}</span><span className="whitespace-nowrap font-semibold tabular-nums text-slate-900">{minus ? '-' : ''}{formatCurrency(value)}</span></div>
);

// A Subcontract bill's own facts (Bill page + Checking): works, Fixed parts, every katauti, retention terms. Edited only from Subcontract.
export const ScBillFacts = ({ bill, showLink = true }) => {
  const [pos, setPos] = useState(null);
  const withRetention = bill?.subcontract_bill && bill.retention_amount > 0;
  useEffect(() => {
    if (!withRetention) return;
    axios.get(`/api/supplier-settlements/bills/${bill.id}/position`).then(r => setPos(r.data.position)).catch(() => setPos(null));
  }, [withRetention, bill?.id, bill?.retention_amount]);
  if (!bill?.subcontract_bill) return null;
  const r = bill.sc_retention;
  return (
    <div className="glass-card space-y-2 border-l-4 border-emerald-400 bg-emerald-50/40 p-4" data-testid="sc-bill-facts">
      <h2 className="text-base font-semibold text-slate-800">Subcontract bill</h2>
      {(bill.sc_parts || []).map((p, i) => <Row key={i} label={`Fixed · ${p.work_name} · ${p.milestone_name || 'Kist'}`} value={p.amount} testId={`sc-bill-part-${i}`} />)}
      {(bill.sc_katauti || []).map((k, i) => (
        <Row key={k.id || i} minus testId={`sc-bill-katauti-${i}`} value={k.amount}
          label={`Katauti · ${k.label}${k.name && k.name !== k.label ? `: ${k.name}` : ''}${k.quantity != null ? ` (${k.quantity} ${k.unit || ''} × ${formatCurrency(k.rate)})` : ''} · ${WHEN[k.when]}${k.note ? ` · ${k.note}` : ''}`} />
      ))}
      {r && <Row testId="sc-bill-retention" value={bill.retention_amount}
        label={`Retention roka${r.percent ? ` · ${r.percent}% ${r.on === 'before_gst' ? 'GST se pehle ki rakam' : 'poore bill'} par` : ''}${r.amount ? ` · + ${formatCurrency(r.amount)}` : ''}${r.release_on ? ` · chhootne ki tareekh ${formatDate(r.release_on)}` : ''}`} />}
      {pos && pos.retention_released > 0 && <p className="text-xs text-violet-800" data-testid="sc-bill-retention-now">Abhi roka: {formatCurrency(pos.retention_held)} · chhoda: {formatCurrency(pos.retention_released)}</p>}
      {showLink && <p className="text-xs text-slate-600">Yeh bill Labour Register &gt; Subcontract se bana hai; badlaav wahin "Bill badlo" se (wajah ke saath). <Link to="/labour-register?tab=subcontract" className="font-semibold text-emerald-800 hover:underline" data-testid="sc-bill-open-subcontract">Subcontract kholo</Link></p>}
    </div>
  );
};
