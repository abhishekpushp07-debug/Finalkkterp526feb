import React, { useState } from 'react';
import { Loader2, Pencil } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { ScopedControl } from '../access/ScopedControl';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { todayIST } from '../../utils/istDate';

// Edit of a stock count = recount of the same site (date, physical quantities, remarks); back to pending approval and Checking.
export const StockCountEditPanel = ({ session, onClose, onDone }) => {
  const [date, setDate] = useState(session.count_date);
  const [remarks, setRemarks] = useState(session.remarks || '');
  const [reason, setReason] = useState('');
  const [lines, setLines] = useState(session.items.map(i => ({ item_id: i.item_id, item_name: i.item_name, unit: i.unit, physical_qty: i.physical_qty, remarks: i.remarks || '' })));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const setLine = (idx, key, value) => setLines(prev => prev.map((l, i) => (i === idx ? { ...l, [key]: value } : l)));
  const save = async () => {
    setBusy(true); setError('');
    try {
      const items = lines.map(l => ({ ...l, physical_qty: parseFloat(l.physical_qty) || 0 }));
      const { data } = await api.put(`/api/stock-count/sessions/${session.id}`, { count_date: date, items, remarks, correction_reason: reason });
      toast.success(data.message); onDone();
    } catch (err) { setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Stock count save nahi hua'); }
    finally { setBusy(false); }
  };
  return (
    <section className="space-y-3 rounded-xl border border-teal-200 bg-white p-4" data-testid="stock-count-edit-panel">
      <h2 className="flex items-center gap-2 text-sm font-bold text-slate-800"><Pencil className="h-4 w-4 text-teal-700" />Edit (dobara ginti) {session.count_no}</h2>
      <div className="grid gap-3 sm:grid-cols-3">
        <label className="text-sm">Count date<ScopedControl as={Input} policy={{ action: 'local' }} type="date" entry max={todayIST()} value={date} onChange={e => setDate(e.target.value)} data-testid="stock-count-edit-date" /></label>
        <label className="text-sm">Remarks<ScopedControl as={Input} policy={{ action: 'local' }} value={remarks} onChange={e => setRemarks(e.target.value)} data-testid="stock-count-edit-remarks" /></label>
        <label className="text-sm">Correction reason{session.checked_status === 'checked' ? ' *' : ''}<ScopedControl as={Input} policy={{ action: 'local' }} value={reason} onChange={e => setReason(e.target.value)} placeholder="Kya badla aur kyon" data-testid="stock-count-edit-reason" /></label>
      </div>
      <table className="w-full text-sm" data-testid="stock-count-edit-table">
        <thead><tr className="border-b bg-slate-50 text-xs text-slate-500"><th className="px-2 py-1.5 text-left">Item</th><th className="px-2 py-1.5 text-right">Physical Qty</th><th className="px-2 py-1.5 text-left">Remarks</th></tr></thead>
        <tbody>{lines.map((l, i) => (
          <tr key={`${l.item_id}-${l.unit}`} className="border-b">
            <td className="px-2 py-1.5">{l.item_name} <span className="text-xs text-slate-400">({l.unit})</span></td>
            <td className="px-2 py-1.5 text-right"><ScopedControl as={Input} policy={{ action: 'local' }} type="number" min="0" step="0.0001" className="ml-auto h-8 w-28 text-right" value={l.physical_qty} onChange={e => setLine(i, 'physical_qty', e.target.value)} data-testid={`stock-count-edit-qty-${i}`} /></td>
            <td className="px-2 py-1.5"><ScopedControl as={Input} policy={{ action: 'local' }} className="h-8" value={l.remarks} onChange={e => setLine(i, 'remarks', e.target.value)} data-testid={`stock-count-edit-line-remarks-${i}`} /></td>
          </tr>))}</tbody>
      </table>
      <p className="text-xs text-slate-500">System qty aur farq abhi ke stock se dobara bante hain. Save ke baad count Approval aur Checking ke liye dobara jayega.</p>
      {error && <p role="alert" className="text-sm text-red-700" data-testid="stock-count-edit-error">{error}</p>}
      <div className="flex justify-end gap-2">
        <ScopedControl as={Button} policy={{ action: 'local' }} type="button" variant="outline" disabled={busy} onClick={onClose} data-testid="stock-count-edit-cancel">Cancel</ScopedControl>
        <ScopedControl as={Button} policy={{ permission: 'operations.stock_count.create' }} type="button" disabled={busy} onClick={save} data-testid="stock-count-edit-save">{busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Save recount</ScopedControl>
      </div>
    </section>
  );
};
