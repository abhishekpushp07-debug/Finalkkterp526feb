import React, { useState } from 'react';
import { Loader2 } from 'lucide-react';
import api from '../services/managedAxios';
import { toast } from 'sonner';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { daysAgoIST, todayIST } from '../utils/istDate';
import { Textarea } from './ui/textarea';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from './ui/dialog';

export const TransferMovementDialog = ({ transfer, returning, onClose, onSaved }) => {
  const [date, setDate] = useState(() => (transfer.transfer_date >= daysAgoIST(3) ? transfer.transfer_date : todayIST()));   // an old transfer: today
  const [lines, setLines] = useState(() => transfer.line_items.map((line, line_index) => ({ line_index,
    quantity: returning ? 0 : line.pending_quantity, disputed_quantity: 0 })));
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const change = (index, key, value) => setLines(previous => previous.map((line, i) => i === index ? { ...line, [key]: value } : line));
  const submit = async (event) => {
    event.preventDefault();
    if (busy) return;
    const items = lines.map(line => ({ ...line, quantity: Number(line.quantity || 0), disputed_quantity: Number(line.disputed_quantity || 0) }))
      .filter(line => line.quantity > 0 || line.disputed_quantity > 0);
    if (!items.length) { setError('Enter at least one quantity.'); return; }
    setBusy(true); setError('');
    try {
      await api.post(`/api/site-transfers/${transfer.id}/${returning ? 'return' : 'receive'}`, { receipt_date: date, items, reason });
      toast.success(returning ? 'Cargo returned to source' : 'Receipt recorded');
      onSaved(); onClose();
    } catch (err) { setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Movement could not be saved.'); }
    finally { setBusy(false); }
  };
  return <Dialog open onOpenChange={open => { if (!open && !busy) onClose(); }}>
    <DialogContent data-testid="transfer-movement-dialog" className="max-h-[90vh] w-[calc(100%-2rem)] overflow-y-auto sm:max-w-lg">
      <DialogHeader>
        <DialogTitle data-testid="transfer-movement-title">{returning ? 'Return pending cargo to source' : 'Receive cargo'}</DialogTitle>
        <DialogDescription data-testid="transfer-movement-reference">{transfer.transfer_no}</DialogDescription>
      </DialogHeader>
      <form onSubmit={submit} className="space-y-5" data-testid="transfer-movement-form">
        <div><label htmlFor="cargo-date" className="mb-2 block text-sm">Movement date</label><Input id="cargo-date" data-testid="transfer-movement-date" type="date" entry min={transfer.transfer_date} value={date} onChange={e => setDate(e.target.value)} required disabled={busy} /></div>
        {transfer.line_items.map((line, index) => line.pending_quantity > 0 && <div key={index} className="space-y-3 border-y border-slate-200 py-3">
          <p className="break-words text-sm font-medium" data-testid={`cargo-line-${index}`}>{line.item_name} · Pending {line.pending_quantity} {line.unit}</p>
          <div className="grid grid-cols-2 gap-3">
            <div><label htmlFor={`cargo-qty-${index}`} className="mb-1 block text-xs">{returning ? 'Returned quantity' : 'Accepted quantity'}</label>
              <Input id={`cargo-qty-${index}`} data-testid={`cargo-quantity-${index}`} type="number" min="0" max={line.pending_quantity} step="0.0001" value={lines[index].quantity} onChange={e => change(index, 'quantity', e.target.value)} disabled={busy} /></div>
            {!returning && <div><label htmlFor={`cargo-disputed-${index}`} className="mb-1 block text-xs">Disputed quantity</label>
              <Input id={`cargo-disputed-${index}`} data-testid={`cargo-disputed-${index}`} type="number" min="0" max={line.pending_quantity} step="0.0001" value={lines[index].disputed_quantity} onChange={e => change(index, 'disputed_quantity', e.target.value)} disabled={busy} /></div>}
          </div>
        </div>)}
        <div><label htmlFor="cargo-reason" className="mb-2 block text-sm">Condition / reason</label>
          <Textarea id="cargo-reason" data-testid="transfer-movement-reason" value={reason} onChange={e => setReason(e.target.value)} maxLength={500} required={returning || lines.some((line, i) => Number(line.disputed_quantity) > 0 || transfer.line_items[i].disputed_quantity > 0)} disabled={busy} /></div>
        {error && <p role="alert" data-testid="transfer-movement-error" className="text-sm text-red-700">{error}</p>}
        <DialogFooter className="gap-2"><Button type="button" variant="outline" onClick={onClose} disabled={busy} data-testid="transfer-movement-cancel">Cancel</Button>
          <Button type="submit" disabled={busy} data-testid="transfer-movement-save">{busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Save movement</Button></DialogFooter>
      </form>
    </DialogContent>
  </Dialog>;
};