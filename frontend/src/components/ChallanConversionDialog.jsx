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
  const [numbers, setNumbers] = useState({ company: challan.company_challan_no || '', system: challan.challan_no || '', vehicle: challan.vehicle_no || '' });
  const setNumber = (key, value) => { setNumbers(n => ({ ...n, [key]: value })); setError(''); };
  const submit = async (event) => {
    event.preventDefault();
    if (busy) return;
    if (!billDate || (dueDate && dueDate < billDate)) {
      setError('Enter a bill date and a due date on or after it.');
      return;
    }
    if (!numbers.company.trim() && challan.company_challan_no) { setError('Company Challan No likhiye.'); return; }
    setBusy(true);
    setError('');
    try {
      const { data } = await challanAPI.convertToBill(challan.id, {
        bill_date: billDate, due_date: dueDate || null,
        company_challan_no: numbers.company.trim(), system_challan_no: numbers.system.trim(), vehicle_no: numbers.vehicle.trim(),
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
      <form onSubmit={submit} className="space-y-5" data-testid="challan-conversion-form">
        <div className="space-y-2 rounded-lg bg-slate-50 p-3" data-testid="conversion-challan-numbers">
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
            <div><label htmlFor="conversion-company-no" className="mb-1 block text-xs text-slate-500">Company Challan No *</label>
              <Input id="conversion-company-no" data-testid="conversion-company-no" value={numbers.company} maxLength={60} autoComplete="off" disabled={busy} onChange={e => setNumber('company', e.target.value)} /></div>
            <div><label htmlFor="conversion-system-no" className="mb-1 block text-xs text-slate-500">System Challan No</label>
              <Input id="conversion-system-no" data-testid="conversion-system-no" value={numbers.system} maxLength={60} autoComplete="off" disabled={busy} className="font-mono" onChange={e => setNumber('system', e.target.value)} /></div>
            <div><label htmlFor="conversion-vehicle-no" className="mb-1 block text-xs text-slate-500">Vehicle No</label>
              <Input id="conversion-vehicle-no" data-testid="conversion-vehicle-no" value={numbers.vehicle} maxLength={60} autoComplete="off" disabled={busy} className="uppercase" onChange={e => setNumber('vehicle', e.target.value.toUpperCase())} /></div>
          </div>
          <p className="text-[11px] text-slate-500">Yeh number bill me jayenge. Yahan badalne se sirf bill ka number badlega; challan jyon-ka-tyon rahega.</p>
        </div>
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