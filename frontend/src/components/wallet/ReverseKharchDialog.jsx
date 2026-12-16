import React, { useState } from 'react';
import { Loader2, RotateCcw } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { Input } from '../ui/input';
import { Textarea } from '../ui/textarea';
import { ReportModal, ReportModalBtn } from '../ReportModal.jsx';
import { PALETTE } from '../Theme.jsx';
import { formatCurrency, formatDate } from '../../services/api';
import { todayIST } from '../../utils/istDate';

const PATHS = { daily: id => `/api/daily-kharch/${id}/reverse`, wallet: id => `/api/roznamcha/expenses/${id}/reverse` };

// Galti = Reverse + nayi entry: the whole amount goes back to the same wallet; the old entry stays in history.
export const ReverseKharchDialog = ({ kind, entry, onClose, onDone }) => {
  const [form, setForm] = useState({ date: todayIST(), reason: '' });
  const [busy, setBusy] = useState(false);
  if (!entry) return null;
  const submit = async () => {
    if (form.reason.trim().length < 3) { toast.error('Reverse ka kaaran likhiye (kam se kam 3 akshar)'); return; }
    setBusy(true);
    try {
      const res = await axios.post(PATHS[kind](entry.id), { date: form.date, reason: form.reason.trim() });
      toast.success(res.data?.message || 'Reverse ho gaya; paisa wallet me wapas');
      onDone?.();
    } catch (e) { toast.error(e.response?.data?.detail || 'Reverse nahi hua'); setBusy(false); }
  };
  const ref = entry.expense_no || entry.entry_no || '';
  return (
    <ReportModal open onClose={onClose} title={`Reverse ${kind === 'daily' ? 'Daily Kharch' : 'Wallet Spend'} ${ref}`.trim()}
      subtitle="Poori rakam usi wallet me wapas jaayegi. Purani entry history me jyon-ki-tyon rahegi." palette={PALETTE[4]} size="sm" testId="reverse-kharch-modal"
      footer={<>
        <ReportModalBtn label="Cancel" variant="secondary" onClick={onClose} disabled={busy} testId="reverse-kharch-cancel" />
        <ReportModalBtn label={busy ? 'Reverse ho raha hai…' : 'Reverse kijiye'} onClick={submit} disabled={busy} palette={PALETTE[4]} testId="reverse-kharch-confirm" />
      </>}>
      <div className="space-y-3">
        <div className="rounded-xl border border-red-100 bg-red-50/60 p-3 text-sm" data-testid="reverse-kharch-summary">
          <p className="font-semibold text-slate-800">{entry.paid_to || entry.paid_to_name || entry.description || '-'} · {entry.category}</p>
          <p className="text-slate-600">{formatCurrency(entry.amount)} · {formatDate(entry.expense_date)} · {entry.wallet_name || entry.cash_wallet_name || ''}</p>
        </div>
        <label className="block text-xs text-slate-500">Reverse ki tareekh
          <Input type="date" entry value={form.date} onChange={e => setForm(f => ({ ...f, date: e.target.value }))} className="mt-1" data-testid="reverse-kharch-date" />
        </label>
        <label className="block text-xs text-slate-500">Kaaran *
          <Textarea rows={2} value={form.reason} onChange={e => setForm(f => ({ ...f, reason: e.target.value }))} placeholder="Jaise: galat rakam likhi thi" className="mt-1" data-testid="reverse-kharch-reason" />
        </label>
        {busy && <p className="flex items-center gap-2 text-xs text-slate-500"><Loader2 className="h-3.5 w-3.5 animate-spin" />Wallet me paisa wapas ja raha hai…</p>}
      </div>
    </ReportModal>
  );
};

export const ReverseButton = ({ onClick, testId, compact }) => (
  <button type="button" onClick={onClick} data-testid={testId} title="Reverse kijiye"
    className={`inline-flex items-center gap-1 rounded-lg border border-red-200 bg-white font-semibold text-red-700 transition-colors hover:bg-red-50 ${compact ? 'h-7 px-2 text-[11px]' : 'h-9 px-3 text-sm'}`}>
    <RotateCcw className={compact ? 'h-3 w-3' : 'h-4 w-4'} />Reverse
  </button>
);
