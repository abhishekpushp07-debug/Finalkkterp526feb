import React, { useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { billAPI, formatCurrency, formatDate, formatRate } from '../../services/api';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '../ui/dialog';
import { ChallanRefsTable } from './ChallanNumbers';

// Read-only challan of a converted bill: opens for anyone who can see the bill, with or without the Challans right.
export const SourceChallanDialog = ({ billId, onClose }) => {
  const [challan, setChallan] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => {
    billAPI.getSourceChallan(billId).then(res => setChallan(res.data.challan))
      .catch(e => setError(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Challan nahi khul paya'));
  }, [billId]);
  const facts = challan ? [['Date', formatDate(challan.challan_date)], ['Status', challan.status], ['Site', challan.site_name], ['Party', challan.party_name],
    ['Total', formatCurrency(challan.grand_total ?? challan.total_amount)], ['Photos', challan.attachment_count]] : [];
  return (
    <Dialog open onOpenChange={open => { if (!open) onClose(); }}>
      <DialogContent data-testid="source-challan-dialog" className="w-[calc(100%-2rem)] sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle data-testid="source-challan-title">Challan {challan?.challan_no || ''}</DialogTitle>
          <DialogDescription>Is bill ka challan: sirf dekhne ke liye.</DialogDescription>
        </DialogHeader>
        {error && <p role="alert" data-testid="source-challan-error" className="text-sm text-red-700">{error}</p>}
        {!challan && !error && <div className="flex justify-center py-8"><Loader2 className="h-6 w-6 animate-spin text-sky-600" /></div>}
        {challan && (
          <div className="max-h-[70vh] space-y-4 overflow-y-auto">
            <ChallanRefsTable testId="source-challan-numbers" refs={[{ company_challan_no: challan.company_challan_no, system_challan_no: challan.challan_no, vehicle_no: challan.vehicle_no }]} />
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3" data-testid="source-challan-facts">
              {facts.map(([label, value]) => (
                <div key={label} className="rounded-lg bg-slate-50 p-3">
                  <p className="text-[11px] uppercase tracking-wide text-slate-500">{label}</p>
                  <p className="break-words text-sm font-semibold text-slate-800">{value ?? '—'}</p>
                </div>
              ))}
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm" data-testid="source-challan-lines">
                <thead><tr className="text-left text-[11px] uppercase tracking-wide text-slate-500">
                  <th className="py-2 pr-3 font-semibold">Item</th><th className="py-2 pr-3 text-right font-semibold">Qty</th>
                  <th className="py-2 pr-3 text-right font-semibold">Rate</th><th className="py-2 text-right font-semibold">Amount</th>
                </tr></thead>
                <tbody>
                  {(challan.line_items || []).map((line, i) => (
                    <tr key={i} className="border-t border-slate-100">
                      <td className="break-words py-2 pr-3 text-slate-800">{line.item_name || '—'}</td>
                      <td className="whitespace-nowrap py-2 pr-3 text-right">{line.quantity} {line.unit}</td>
                      <td className="whitespace-nowrap py-2 pr-3 text-right">{formatRate(line.rate)}</td>
                      <td className="whitespace-nowrap py-2 text-right font-semibold">{formatCurrency(line.amount)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {challan.remarks && <p className="text-sm text-slate-600" data-testid="source-challan-remarks">{challan.remarks}</p>}
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};
