// Plan 10 Dec pocket 4: the jama's expected return date — shown, changed with a note, and its history. Sirf jaankari:
// the change never touches kharcha / baaki and does not reopen Checking.
import React, { useState } from 'react';
import { toast } from 'sonner';
import { CalendarClock, Loader2 } from 'lucide-react';
import { Input } from '../ui/input';
import { walletApi, errorText } from '../wallet/factoryCashApi';
import { todayIST } from '../../utils/istDate';
import { useAuth } from '../../context/AuthContext';

const when = at => { const d = new Date(at); return Number.isNaN(d.getTime()) ? String(at || '') : d.toLocaleString('en-IN', { timeZone: 'Asia/Kolkata', dateStyle: 'medium', timeStyle: 'short' }); };

// R-BUG-182: every change, newest first, with the day and the time it was made.
const History = ({ rows }) => rows.length > 0 && (
  <ul className="mt-2 max-h-40 space-y-0.5 overflow-auto text-[11px] text-slate-500" data-testid="deposit-return-history">
    {[...rows].reverse().map((h, i) => (
      <li key={`${h.at}-${i}`} data-testid={`deposit-return-history-${i}`}>{when(h.at)} · {h.by_name || '—'}: {h.from || 'pata nahi'} → {h.to || 'pata nahi'}{h.note ? ` · ${h.note}` : ''}</li>
    ))}
  </ul>
);

export const DepositReturnDate = ({ payment, pos, onSaved }) => {
  const [edit, setEdit] = useState(false);
  const [day, setDay] = useState(pos.expected_return_date || '');
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const canEdit = useAuth().hasPermission('payment_edit');   // R-BUG-206: only someone who may change a payment sees the date change
  const due = pos.expected_return_date;
  const late = due && pos.left > 0 && due < todayIST();
  const save = async () => {
    setBusy(true);
    try {
      await walletApi.put(`/api/payments/${payment.id}/return-date`, { expected_return_date: day || null, note: note.trim() });
      toast.success('Wapsi ki tareekh save hui (sirf jaankari, kharcha nahi badla)');
      setEdit(false); onSaved();
    } catch (err) { toast.error(errorText(err, 'Tareekh save nahi hui')); } finally { setBusy(false); }
  };
  return (
    <div className={`rounded-xl border px-3 py-2 text-xs ${late ? 'border-rose-200 bg-rose-50' : 'border-slate-200 bg-white'}`} data-testid="deposit-return-date">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="inline-flex items-center gap-1.5 font-semibold text-slate-700"><CalendarClock className="h-3.5 w-3.5" />Wapsi ki ummeed:
          <span className={late ? 'text-rose-800' : 'text-slate-900'} data-testid="deposit-return-date-value">{due || 'Tareekh pata nahi'}</span>
          {late && <span className="font-bold text-rose-800" data-testid="deposit-return-overdue">· overdue</span>}
        </span>
        {!edit && canEdit && <button type="button" onClick={() => setEdit(true)} data-access-permission="finance.payment.edit" data-testid="deposit-return-date-edit"
          className="rounded-full border border-slate-300 px-2.5 py-0.5 font-bold text-slate-700 transition-colors hover:bg-slate-50">{due ? 'Badlein' : 'Tareekh bharein'}</button>}
      </div>
      {edit && canEdit && (
        <div className="mt-2 grid grid-cols-2 gap-2">
          <Input type="date" min={payment.payment_date} value={day} onChange={e => setDay(e.target.value)} data-testid="deposit-return-date-input" />
          <Input value={note} maxLength={200} placeholder="Kyun badli (optional)" onChange={e => setNote(e.target.value)} data-testid="deposit-return-date-note" />
          <button type="button" onClick={() => setEdit(false)} disabled={busy} data-testid="deposit-return-date-cancel" className="rounded-lg border border-slate-300 py-1 font-semibold text-slate-700">Rehne dein</button>
          <button type="button" onClick={save} disabled={busy} data-access-permission="finance.payment.edit" data-testid="deposit-return-date-save"
            className="inline-flex items-center justify-center gap-1 rounded-lg bg-slate-900 py-1 font-semibold text-white disabled:opacity-60">{busy && <Loader2 className="h-3 w-3 animate-spin" />}Save</button>
        </div>
      )}
      <History rows={pos.return_date_history || []} />
    </div>
  );
};
