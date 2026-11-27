import React from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2 } from 'lucide-react';
import { Button } from '../ui/button';
import { formatCurrency } from '../../services/api';

// After saving: the bills of the invoice, one per challan (each in its own site's account).
export const InvoiceGroupDone = ({ made, onClose }) => (
  <div className="space-y-4 p-6" data-testid="si-done">
    <div className="text-center">
      <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-600" />
      <p className="mt-2 text-lg font-black text-slate-900">Invoice {made.group.supplier_invoice_no} · {formatCurrency(made.group.grand_total)}</p>
      <p className="text-sm text-slate-600">{made.group.bills} bill bane ({made.group.sites} site). Har challan ka bill apni site ke hisaab me gaya; kharcha challan wala hi raha.</p>
    </div>
    <div className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white">
      {made.bills.map(b => (
        <Link key={b.id} to={`/bills/${b.id}`} className="flex items-center justify-between gap-3 px-3 py-2 text-sm hover:bg-slate-50" data-testid={`si-done-bill-${b.id}`}>
          <span className="font-mono font-bold text-sky-800">{b.bill_no}</span>
          <span className="min-w-0 flex-1 truncate text-slate-600">{b.site_name}</span>
          <span className="font-bold tabular-nums">{formatCurrency(b.grand_total)}</span>
        </Link>
      ))}
    </div>
    <div className="flex justify-center"><Button variant="outline" onClick={onClose} data-testid="si-close">Band karo</Button></div>
  </div>
);
