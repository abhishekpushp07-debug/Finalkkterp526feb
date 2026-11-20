import React, { useState } from 'react';
import { ArrowRightCircle, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { challanAPI, formatCurrency } from '../services/api';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from './ui/dialog';

const localToday = () => {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
};

export const ChallanConversionDialog = ({ challan, onClose, onConverted }) => {
  const [billDate, setBillDate] = useState(localToday);
  const [dueDate, setDueDate] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [partial, setPartial] = useState(false);
  const remaining = (challan.line_items || []).map((line, index) => Math.max(0, Number(line.quantity) - Number(challan.invoiced_quantities?.[index] || 0)));
  const [quantities, setQuantities] = useState(() => remaining.map(String));
  const submit = async (event) => {
    event.preventDefault();
    if (busy) return;
    if (!billDate || (dueDate && dueDate < billDate)) {
      setError('Enter a bill date and a due date on or after it.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const { data } = await challanAPI.convertToBill(challan.id, {
        bill_date: billDate, due_date: dueDate || null,
        ...(partial ? { quantities: quantities.map((quantity, line_index) => ({ line_index, quantity: Number(quantity) })).filter(line => line.quantity > 0) } : {}),
      });
      toast.success('Challan converted to bill');
      onConverted(data.bill);
      onClose();
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'Conversion failed. Check the dates and try again.');
    } finally { setBusy(false); }
  };
  return <Dialog open onOpenChange={(open) => { if (!open && !busy) onClose(); }}>
    <DialogContent data-testid="challan-conversion-dialog" className="w-[calc(100%-2rem)] sm:max-w-md">
      <DialogHeader>
        <DialogTitle data-testid="conversion-title">Convert to bill</DialogTitle>
        <DialogDescription data-testid="conversion-source">{challan.challan_no} · {formatCurrency(challan.grand_total ?? challan.total_amount)}</DialogDescription>
      </DialogHeader>
      <dl className="grid grid-cols-3 gap-2 rounded-lg bg-slate-50 p-3 text-xs" data-testid="conversion-challan-numbers">
        <div><dt className="text-slate-500">Company Challan No</dt><dd className="break-all font-semibold text-slate-800" data-testid="conversion-company-no">{challan.company_challan_no || '—'}</dd></div>
        <div><dt className="text-slate-500">System Challan No</dt><dd className="font-mono font-semibold text-slate-800" data-testid="conversion-system-no">{challan.challan_no}</dd></div>
        <div><dt className="text-slate-500">Vehicle No</dt><dd className="break-all font-semibold text-slate-800" data-testid="conversion-vehicle-no">{challan.vehicle_no || '—'}</dd></div>
      </dl>
      <form onSubmit={submit} className="space-y-5" data-testid="challan-conversion-form">
        <div>
          <label htmlFor="conversion-quantity-mode" className="mb-2 block text-sm font-medium">Invoice quantity</label>
          <select id="conversion-quantity-mode" data-testid="conversion-quantity-mode" value={partial ? 'partial' : 'remaining'} disabled={busy} onChange={event => setPartial(event.target.value === 'partial')} className="w-full rounded-md border border-slate-200 bg-white p-2 text-sm">
            <option value="remaining">All remaining quantities</option>
            <option value="partial">Selected quantities</option>
          </select>
        </div>
        {partial && <div className="max-h-52 space-y-3 overflow-y-auto" data-testid="conversion-quantity-lines">
          {(challan.line_items || []).map((line, index) => remaining[index] > 0 && <div key={index} className="grid min-w-0 grid-cols-[minmax(0,1fr)_100px] items-center gap-3">
            <label htmlFor={`invoice-qty-${index}`} className="break-words text-sm" data-testid={`conversion-line-label-${index}`}>{line.item_name}<span className="block text-xs text-slate-500">Remaining: {remaining[index]} {line.unit}</span></label>
            <Input id={`invoice-qty-${index}`} data-testid={`conversion-line-quantity-${index}`} type="number" min="0" max={remaining[index]} step="0.0001" value={quantities[index]} disabled={busy} onChange={event => setQuantities(values => values.map((value, i) => i === index ? event.target.value : value))} />
          </div>)}
        </div>}
        <div>
          <label htmlFor="conversion-bill-date" className="mb-2 block text-sm font-medium">Bill date</label>
          <Input id="conversion-bill-date" data-testid="conversion-bill-date" type="date" required value={billDate} onChange={(e) => { setBillDate(e.target.value); setError(''); }} onInvalid={() => setError('Enter a valid bill date.')} disabled={busy} />
        </div>
        <div>
          <label htmlFor="conversion-due-date" className="mb-2 block text-sm font-medium">Due date (optional)</label>
          <Input id="conversion-due-date" data-testid="conversion-due-date" type="date" min={billDate} value={dueDate} onChange={(e) => { setDueDate(e.target.value); setError(''); }} onInvalid={() => setError('Due date must be on or after the bill date.')} disabled={busy} />
        </div>
        {error && <p role="alert" data-testid="conversion-error" className="text-sm text-red-700">{error}</p>}
        <DialogFooter className="gap-2">
          <Button type="button" variant="outline" disabled={busy} onClick={onClose} data-testid="conversion-cancel-button">Cancel</Button>
          <Button type="submit" disabled={busy} data-testid="conversion-submit-button">
            {busy ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <ArrowRightCircle className="mr-2 h-4 w-4" />}Convert to bill
          </Button>
        </DialogFooter>
      </form>
    </DialogContent>
  </Dialog>;
};