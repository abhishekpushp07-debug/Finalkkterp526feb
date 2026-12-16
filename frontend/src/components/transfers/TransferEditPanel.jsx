import React, { useState } from 'react';
import { Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { ScopedControl } from '../access/ScopedControl';
import { Button } from '../ui/button';
import { Input } from '../ui/input';

// Edit of a site transfer: same sites and materials; quantity per line, date, remarks, vehicle. Before dispatch it needs approval
// again; a dispatched transfer (nothing received yet) is dispatched again at the new quantity.
export const TransferEditPanel = ({ transfer, onClose, onSaved }) => {
  const [form, setForm] = useState({ transfer_date: transfer.transfer_date, remarks: transfer.remarks || '', vehicle_no: transfer.vehicle_no || '',
    correction_reason: '', lines: transfer.line_items.map(l => ({ quantity: l.quantity })) });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const setQty = (index, value) => setForm(f => ({ ...f, lines: f.lines.map((l, i) => (i === index ? { quantity: value } : l)) }));
  const submit = async e => {
    e.preventDefault(); setBusy(true); setError('');
    try {
      const { data } = await api.put(`/api/site-transfers/${transfer.id}`, { ...form, lines: form.lines.map(l => ({ quantity: Number(l.quantity) })) });
      toast.success(data.message); onSaved();
    } catch (err) { setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Transfer was not saved'); }
    finally { setBusy(false); }
  };
  return <ScopedControl as="form" policy={{ permission: 'operations.site_transfer.edit' }} onSubmit={submit} className="space-y-4 rounded-2xl border border-teal-200 bg-teal-50/40 p-5" data-testid="transfer-edit-form">
    <h2 className="text-base font-semibold">Edit transfer</h2>
    {transfer.line_items.map((line, i) => <label key={i} className="grid grid-cols-[minmax(0,1fr)_120px] items-center gap-3 text-sm">
      <span className="min-w-0 break-words">{line.item_name} <span className="text-xs text-slate-500">({line.unit}) · was {line.quantity}</span></span>
      <ScopedControl as={Input} policy={{ action: 'local' }} type="number" min="0.0001" step="0.0001" required value={form.lines[i].quantity} onChange={e => setQty(i, e.target.value)} data-testid={`transfer-edit-qty-${i}`} />
    </label>)}
    <div className="grid gap-3 sm:grid-cols-2">
      <label className="text-sm">Date<ScopedControl as={Input} policy={{ action: 'local' }} type="date" entry required value={form.transfer_date} onChange={e => setForm(f => ({ ...f, transfer_date: e.target.value }))} data-testid="transfer-edit-date" /></label>
      <label className="text-sm">Vehicle no<ScopedControl as={Input} policy={{ action: 'local' }} value={form.vehicle_no} onChange={e => setForm(f => ({ ...f, vehicle_no: e.target.value }))} data-testid="transfer-edit-vehicle" /></label>
    </div>
    <label className="block text-sm">Remarks<ScopedControl as={Input} policy={{ action: 'local' }} value={form.remarks} onChange={e => setForm(f => ({ ...f, remarks: e.target.value }))} data-testid="transfer-edit-remarks" /></label>
    <label className="block text-sm">Correction reason<ScopedControl as={Input} policy={{ action: 'local' }} value={form.correction_reason} onChange={e => setForm(f => ({ ...f, correction_reason: e.target.value }))} placeholder="Kya badla aur kyon" data-testid="transfer-edit-reason" /></label>
    <p className="text-xs text-slate-500" data-testid="transfer-edit-note">{transfer.checked_status === 'rejected' ? 'Rejected transfer: badlav ke baad yeh nayi request banega; dobara Approve, Dispatch aur Receive karna hoga.' : transfer.status === 'dispatched' ? 'Bheja hua maal nayi quantity se dobara dispatch hoga (source stock aur transit challan saath badlenge).' : 'Badlav ke baad transfer ko dobara Approve karna hoga.'}</p>
    {error && <p role="alert" className="text-sm text-red-700" data-testid="transfer-edit-error">{error}</p>}
    <div className="flex justify-end gap-2">
      <ScopedControl as={Button} policy={{ action: 'local' }} type="button" variant="outline" disabled={busy} onClick={onClose} data-testid="transfer-edit-cancel">Cancel</ScopedControl>
      <ScopedControl as={Button} policy={{ permission: 'operations.site_transfer.edit' }} type="submit" disabled={busy} data-testid="transfer-edit-save">{busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Save changes</ScopedControl>
    </div>
  </ScopedControl>;
};
