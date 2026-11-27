import React, { useRef, useState } from 'react';
import { RotateCcw, Check, X } from 'lucide-react';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { useAuth } from '../../context/AuthContext';
import { canPermission } from '../../services/pagePolicies';
import api from '../../services/managedAxios';
import { toast } from 'sonner';
import { todayIST } from '../../utils/istDate';
const PermissionGate = ({ permission, children }) => {
  const { user } = useAuth();
  return canPermission(user, permission) ? children : null;
};

export const SourceCorrections = ({ module, recordId, actions = [] }) => {
  const [selected, setSelected] = useState(null), [busy, setBusy] = useState(false), [error, setError] = useState('');
  const [form, setForm] = useState({ date: todayIST(), reason: '', amount: '', interest: '0', principal_loss: '0', target_id: '' });
  const save = useRef(null);
  if (!actions.length) return null;
  const open = action => { setError(''); setSelected(action); setForm(f => ({ ...f, target_id: action.targets?.[0]?.id || '' })); };
  const submit = async event => {
    event.preventDefault(); if (busy) return; setBusy(true); setError('');
    const payload = { action: selected.key, date: form.date, reason: form.reason, target_id: selected.targets ? form.target_id : null,
      amount: selected.amount ? Number(form.amount) : null, interest: selected.interest ? Number(form.interest) : 0,
      principal_loss: selected.principal_loss ? Number(form.principal_loss) : 0 };
    const signature = JSON.stringify(payload);
    if (save.current?.signature !== signature) save.current = { signature, key: crypto.randomUUID() };
    try {
      await api.post(`/api/source-actions/${module}/${recordId}`, payload, { headers: { 'Idempotency-Key': save.current.key } });
      toast.success('Source correction recorded. Checking required again.');
      // Refresh the original register as well as its drilldown; never leave stale balances behind.
      window.location.reload();
    } catch (e) {
      // Only an explicitly confirmed rollback allows a NEW attempt. A lost
      // response/timeout must retain the same key to avoid duplicate effects.
      if (e.response?.headers?.['x-business-command-state'] === 'rolled_back') save.current = null;
      setError(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Correction could not be completed. Original sources are retained.'); setBusy(false);
    }
  };
  return <section className="border-t pt-4 space-y-3" data-testid="source-correction-actions">
    <div className="flex flex-wrap gap-2">{actions.map(action => <PermissionGate key={action.key} permission={action.permission}>
      <Button type="button" variant="outline" size="sm" disabled={busy} onClick={() => open(action)} data-testid={`source-action-${action.key}`}><RotateCcw size={14} className="mr-2 shrink-0" />{action.title}</Button>
    </PermissionGate>)}</div>
    {selected && <PermissionGate permission={selected.permission}><form onSubmit={submit} className="space-y-3 border-l-2 border-teal-600 pl-3" data-testid="source-correction-form">
      <h3 className="font-semibold text-sm" data-testid="source-correction-title">{selected.title}</h3>
      {selected.targets && <label className="block text-sm">Original movement<select className="block w-full min-w-0 border rounded p-2 mt-1 bg-white" value={form.target_id} onChange={e => setForm({ ...form, target_id: e.target.value })} required disabled={busy} data-testid="source-correction-target">{selected.targets.map(t => <option key={t.id} value={t.id} data-testid={`source-target-${t.id}`}>{t.label}</option>)}</select></label>}
      <label className="block text-sm">Effective date<Input type="date" value={form.date} onChange={e => setForm({ ...form, date: e.target.value })} required disabled={busy} data-testid="source-correction-date" /></label>
      {['amount', 'interest', 'principal_loss'].filter(key => selected[key]).map(key => <label key={key} className="block text-sm">{{ amount: 'Principal / collateral amount', interest: 'Actual interest received', principal_loss: 'Principal loss / penalty' }[key]}<Input type="number" min="0" step="0.01" value={form[key]} onChange={e => setForm({ ...form, [key]: e.target.value })} required disabled={busy} data-testid={`source-correction-${key.replaceAll('_', '-')}`} /></label>)}
      <label className="block text-sm">Correction reason<Input value={form.reason} onChange={e => setForm({ ...form, reason: e.target.value })} minLength={3} maxLength={500} required disabled={busy} data-testid="source-correction-reason" /></label>
      {error && <p role="alert" className="text-sm text-red-700 break-words" data-testid="source-correction-error">{error}</p>}
      <div className="flex gap-2"><Button type="submit" disabled={busy} data-testid="source-correction-save"><Check size={16} className="mr-2" />{busy ? 'Saving…' : 'Record correction'}</Button><Button type="button" variant="ghost" disabled={busy} onClick={() => setSelected(null)} data-testid="source-correction-cancel"><X size={16} className="mr-2" />Cancel</Button></div>
    </form></PermissionGate>}
  </section>;
};