import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Loader2, Save } from 'lucide-react';
import { toast } from 'sonner';
import api from '../services/managedAxios';
import { formatCurrency } from '../services/api';
import { ScopedControl } from '../components/access/ScopedControl';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';

const LABELS = { consumption: 'Material issue', issue: 'Material issue', adjustment_plus: 'Stock added (adjustment)', adjustment_minus: 'Stock reduced (adjustment)' };

// Edit of a Stock entry of its own: same materials; quantity (and rate of an addition), date, remarks. Goes back to Checking.
export default function StockEntryEditPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [txn, setTxn] = useState(null);
  const [form, setForm] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [lockedWhy, setLockedWhy] = useState('');
  useEffect(() => {
    api.get(`/api/inventory/transactions/${id}`).then(({ data }) => {
      const t = data.transaction;
      setTxn(t);
      setLockedWhy(data.edit_blocked || '');
      setForm({ txn_date: t.txn_date, remarks: t.remarks || '', correction_reason: '', lines: t.items.map(l => ({ quantity: l.quantity, rate: l.rate ?? '' })) });
    }).catch(err => setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Stock entry could not be loaded'));
  }, [id]);
  const adding = txn?.txn_type === 'adjustment_plus';
  const setLine = (index, key, value) => setForm(f => ({ ...f, lines: f.lines.map((l, i) => (i === index ? { ...l, [key]: value } : l)) }));
  const submit = async e => {
    e.preventDefault(); setBusy(true); setError('');
    try {
      await api.put(`/api/inventory/transactions/${id}`, { ...form, lines: form.lines.map(l => ({ quantity: Number(l.quantity), ...(adding ? { rate: Number(l.rate) } : {}) })) });
      toast.success('Stock entry updated · it goes back to Checking');
      navigate(txn.txn_type === 'consumption' ? `/inventory/consumptions/${id}/return` : '/inventory');
    } catch (err) { setError(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Stock entry was not saved'); }
    finally { setBusy(false); }
  };
  if (!txn || !form) return <p role={error ? 'alert' : 'status'} data-testid="stock-edit-status">{error || 'Loading stock entry…'}</p>;
  if (lockedWhy) return <div className="mx-auto max-w-3xl space-y-3" data-testid="stock-edit-locked">
    <Link to="/inventory" className="inline-flex items-center gap-1 text-sm text-teal-700 underline" data-testid="stock-edit-locked-back"><ArrowLeft className="h-4 w-4" />Inventory</Link>
    <p className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800" role="status" data-testid="stock-edit-locked-note">{txn.txn_no}: {lockedWhy}</p>
  </div>;
  return <div className="mx-auto max-w-3xl space-y-6" data-testid="stock-edit-page">
    <header className="flex items-start gap-3"><Link to="/inventory" aria-label="Back to inventory" data-testid="stock-edit-back"><ArrowLeft className="mt-1 h-5 w-5" /></Link>
      <div className="min-w-0"><h1 className="text-2xl font-bold" data-testid="stock-edit-title">Edit {LABELS[txn.txn_type] || 'stock entry'} {txn.txn_no}</h1>
        <p className="text-sm text-slate-500">Was {formatCurrency(txn.total_amount)} · {txn.txn_date} · status {txn.checked_status}</p></div></header>
    <ScopedControl as="form" policy={{ permission: 'operations.inventory.edit' }} onSubmit={submit} className="space-y-5" data-testid="stock-edit-form">
      {txn.items.map((line, index) => <div key={index} className="grid min-w-0 grid-cols-[minmax(0,1fr)_110px_110px] items-end gap-3 border-b border-slate-100 py-3">
        <div className="min-w-0"><p className="break-words font-medium" data-testid={`stock-edit-item-${index}`}>{line.item_name}</p><p className="text-xs text-slate-500">{line.unit} · was {line.quantity}</p></div>
        <label className="text-xs">Quantity<ScopedControl as={Input} policy={{ action: 'local' }} type="number" min="0.0001" step="0.0001" required value={form.lines[index].quantity} onChange={e => setLine(index, 'quantity', e.target.value)} data-testid={`stock-edit-qty-${index}`} /></label>
        {adding ? <label className="text-xs">Rate<ScopedControl as={Input} policy={{ action: 'local' }} type="number" min="0" step="0.01" required value={form.lines[index].rate} onChange={e => setLine(index, 'rate', e.target.value)} data-testid={`stock-edit-rate-${index}`} /></label>
          : <p className="text-xs text-slate-500">Cost: current stock value</p>}
      </div>)}
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="text-sm">Date<ScopedControl as={Input} policy={{ action: 'local' }} type="date" entry required value={form.txn_date} onChange={e => setForm(f => ({ ...f, txn_date: e.target.value }))} data-testid="stock-edit-date" /></label>
        <label className="text-sm">Remarks<ScopedControl as={Input} policy={{ action: 'local' }} value={form.remarks} onChange={e => setForm(f => ({ ...f, remarks: e.target.value }))} data-testid="stock-edit-remarks" /></label>
      </div>
      <label className="block text-sm">Correction reason<ScopedControl as={Input} policy={{ action: 'local' }} value={form.correction_reason} onChange={e => setForm(f => ({ ...f, correction_reason: e.target.value }))} placeholder="Kya badla aur kyon" data-testid="stock-edit-reason" /></label>
      <p className="text-xs text-slate-500" data-testid="stock-edit-note">Purani entry ka stock wapas hoga aur nayi quantity se dobara lagega. Maal badalna ho to is entry ko Reject karke nayi entry banaiye.</p>
      {error && <p role="alert" className="text-sm text-red-700" data-testid="stock-edit-error">{error}</p>}
      <ScopedControl as={Button} policy={{ permission: 'operations.inventory.edit' }} type="submit" disabled={busy} data-testid="stock-edit-save">{busy ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Save className="mr-2 h-4 w-4" />}Save changes</ScopedControl>
    </ScopedControl>
  </div>;
}
