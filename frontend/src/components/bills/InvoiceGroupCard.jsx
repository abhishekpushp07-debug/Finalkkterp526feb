import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Layers } from 'lucide-react';
import { formatCurrency, invoiceGroupAPI } from '../../services/api';

// On a bill that came from a many-challan supplier invoice: every bill of that invoice.
export const InvoiceGroupCard = ({ groupId, billId }) => {
  const [data, setData] = useState(null);
  useEffect(() => { invoiceGroupAPI.get(groupId).then(r => setData(r.data)).catch(() => setData(null)); }, [groupId]);
  if (!data) return null;
  const { group, parts } = data;
  return (
    <div className="glass-card border-l-4 border-sky-500 bg-sky-50/40 p-4" data-testid="bill-invoice-group">
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <Layers className="h-5 w-5 text-sky-700" />
        <h2 className="text-base font-semibold text-slate-800">Supplier invoice {group.supplier_invoice_no}</h2>
        <span className="rounded-full bg-sky-100 px-2 py-0.5 text-xs font-bold text-sky-800" data-testid="bill-invoice-group-total">{group.bills} bill · {group.sites} site · {formatCurrency(group.grand_total)}</span>
      </div>
      <div className="divide-y divide-sky-100 rounded-lg bg-white">
        {parts.map(p => (
          <div key={p.id} className={`flex items-center justify-between gap-3 px-3 py-2 text-sm ${p.id === billId ? 'bg-sky-50' : ''}`}>
            <Link to={`/bills/${p.id}`} className="font-mono font-semibold text-sky-800 hover:underline" data-testid={`bill-invoice-part-${p.id}`}>{p.bill_no}</Link>
            <span className="min-w-0 flex-1 truncate text-slate-600">{p.site_name}{p.challan ? ` · ${p.challan.company_challan_no || p.challan.challan_no}` : ''}</span>
            <span className="font-bold tabular-nums">{formatCurrency(p.grand_total)}</span>
          </div>
        ))}
      </div>
      {group.hidden_bills > 0 && <p className="mt-2 text-xs text-slate-500" data-testid="bill-invoice-group-hidden">{group.hidden_bills} aur bill doosri site ke hain (aapki permission me nahi).</p>}
    </div>
  );
};
