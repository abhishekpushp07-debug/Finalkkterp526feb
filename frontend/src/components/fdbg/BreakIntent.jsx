import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { formatCurrency, formatDate } from '../../services/api';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';
import { ScopedControl } from '../access/ScopedControl';
import { HaalStrip } from './Haal';

const LOCAL = { action: 'local' };
const EDIT = { permission: 'finance.fd_bg.edit' };
const BUTTONS = [
  ['ongoing_fd', 'Ongoing FD', 'fd', 'ongoing'], ['fd_to_be_broken', 'FD to be broken', 'fd', 'to_be_broken'],
  ['ongoing_bg', 'Ongoing BG', 'bg', 'ongoing'], ['bg_to_be_broken', 'BG to be broken', 'bg', 'to_be_broken'],
];
const ROUTES = { fd: '/fd', bg: '/bg' };
export const isMarked = (r) => r.break_intent === 'to_be_broken';
export const matchesIntent = (r, intent) => !intent || (r.status === 'ACTIVE' && isMarked(r) === (intent === 'to_be_broken'));

// The four buttons above FD / BG lists and reports: running records split into Ongoing and To be broken.
export const IntentBar = ({ page, intent, onPick, refreshKey = 0, haalPick, onHaal }) => {
  const navigate = useNavigate();
  const [sum, setSum] = useState(null);
  useEffect(() => { axios.get('/api/fd-bg/intent-summary').then(r => setSum(r.data)).catch(() => setSum(null)); }, [refreshKey]);
  if (!sum) return null;
  return (
    <>
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-4" data-testid="fdbg-intent-bar">
      {BUTTONS.map(([key, label, kind, value]) => {
        const on = page === kind && intent === value;
        const amber = value === 'to_be_broken';
        return (
          <ScopedControl as="button" policy={LOCAL} type="button" key={key} aria-pressed={on} data-testid={`intent-${key}`}
            onClick={() => (page === kind && onPick ? onPick(on ? '' : value) : navigate(`${ROUTES[kind]}?intent=${value}`))}
            className={`flex flex-col justify-start rounded-xl border px-4 py-3 text-left transition-colors duration-150 ${on ? (amber ? 'border-amber-500 bg-amber-100' : 'border-emerald-600 bg-emerald-100') : (amber ? 'border-amber-200 bg-amber-50 hover:border-amber-400' : 'border-emerald-200 bg-emerald-50 hover:border-emerald-400')}`}>
            <span className={`block text-[11px] font-bold uppercase tracking-wide ${amber ? 'text-amber-800' : 'text-emerald-800'}`}>{label}</span>
            <span className="mt-0.5 block text-lg font-black text-slate-900" data-testid={`intent-${key}-count`}>{sum[key].count}</span>
            <span className="block text-xs font-semibold text-slate-600" data-testid={`intent-${key}-amount`}>{formatCurrency(sum[key].amount)}</span>
            {sum[key].record_only > 0 && <span className="block text-[10px] text-slate-500" data-testid={`intent-${key}-record-only`}>{sum[key].record_only} record-only FD · amount not added</span>}
          </ScopedControl>
        );
      })}
    </div>
    {onHaal && <HaalStrip page={page} watch={sum.watch} pick={haalPick} onPick={onHaal} />}
    </>
  );
};

// Two-position switch on a running FD / BG. It is only a plan mark: no money moves; breaking is still done with Close.
export const IntentSwitch = ({ kind, record, onChanged }) => {
  const [asking, setAsking] = useState(false);
  const [form, setForm] = useState({ break_date: '', note: '' });
  const [busy, setBusy] = useState(false);
  if (record.status !== 'ACTIVE') return <span className="text-xs text-slate-400">-</span>;
  const marked = isMarked(record);
  const save = async (intent) => {
    setBusy(true);
    try {
      await axios.post(`/api/fd-bg/${kind}/${record.id}/intent`, { intent, break_date: form.break_date || null, note: form.note || null });
      toast.success(intent === 'to_be_broken' ? 'To be broken mark lag gaya' : 'Ongoing mark lag gaya');
      setAsking(false); onChanged();
    } catch (err) { toast.error(typeof err.response?.data?.detail === 'string' ? err.response.data.detail : 'Save nahi hua'); }
    finally { setBusy(false); }
  };
  const side = (on, tone) => `px-2.5 py-1 text-[11px] font-bold transition-colors duration-150 ${on ? tone : 'bg-white text-slate-500 hover:bg-slate-50'}`;
  return (
    <div className="min-w-0" onClick={e => e.stopPropagation()} data-testid={`${kind}-intent-${record.id}`}>
      <div className="inline-flex overflow-hidden rounded-full border border-slate-300" role="group" aria-label="Ongoing or to be broken">
        <ScopedControl as="button" policy={EDIT} type="button" disabled={busy || !marked} aria-pressed={!marked} data-testid={`${kind}-intent-ongoing-${record.id}`}
          onClick={() => save('ongoing')} className={side(!marked, 'bg-emerald-600 text-white')}>Ongoing</ScopedControl>
        <ScopedControl as="button" policy={EDIT} type="button" disabled={busy} aria-pressed={marked} data-testid={`${kind}-intent-break-${record.id}`}
          onClick={() => { setForm({ break_date: record.break_date || '', note: record.break_note || '' }); setAsking(true); }} className={side(marked, 'bg-amber-500 text-white')}>To be broken</ScopedControl>
      </div>
      {marked && (record.break_date || record.break_note) && <p className="mt-1 max-w-[220px] break-words text-[11px] text-amber-800" data-testid={`${kind}-intent-note-${record.id}`}>{record.break_date ? formatDate(record.break_date) : ''}{record.break_date && record.break_note ? ' · ' : ''}{record.break_note || ''}</p>}
      <Dialog open={asking} onOpenChange={setAsking}>
        <DialogContent className="max-w-sm" data-testid="intent-dialog">
          <DialogHeader><DialogTitle>To be broken: {record.fd_number || record.bg_number}</DialogTitle></DialogHeader>
          <p className="text-xs text-slate-600">Yeh sirf nishaan hai, isse koi paisa nahi hilta. Asli todna Close se hi hoga.</p>
          <div className="space-y-3">
            <div><label className="mb-1 block text-xs text-slate-500">Tay tareekh (optional)</label><ScopedControl as={Input} policy={LOCAL} type="date" value={form.break_date} onChange={e => setForm(f => ({ ...f, break_date: e.target.value }))} data-testid="intent-date" /></div>
            <div><label className="mb-1 block text-xs text-slate-500">Note (optional)</label><ScopedControl as={Input} policy={LOCAL} value={form.note} maxLength={500} onChange={e => setForm(f => ({ ...f, note: e.target.value }))} placeholder="Kyun todni hai" data-testid="intent-note" /></div>
          </div>
          <div className="flex justify-end gap-2 pt-1">
            <ScopedControl as={Button} policy={LOCAL} type="button" variant="outline" onClick={() => setAsking(false)} data-testid="intent-cancel">Wapas</ScopedControl>
            <ScopedControl as={Button} policy={EDIT} type="button" disabled={busy} onClick={() => save('to_be_broken')} className="bg-amber-500 text-white hover:bg-amber-600" data-testid="intent-save">To be broken mark karo</ScopedControl>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export const FdBreakWarning = ({ bg }) => (bg.linked_fd_to_be_broken ? (
  <span className="mt-0.5 flex items-start gap-1 text-[11px] font-semibold text-amber-800" data-testid={`bg-fd-warning-${bg.id}`}>
    <AlertTriangle className="mt-0.5 h-3 w-3 shrink-0" />Iski FD {bg.linked_fd_number || ''} todni tay hai
  </span>
) : null);
