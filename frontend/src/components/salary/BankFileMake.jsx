// Salary Phase 2 (B2): make one bank file: month, Axis / SBI, the company account, then tick the checked unpaid slips.
import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Download, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { formatLedgerMoney } from '../ledger/ledgerFormat';
import { LeftList, ReadyRow, downloadPart, words } from './BankFileParts';
import { todayIST } from '../../utils/istDate';

const BANKS = [{ key: 'axis', label: 'Axis Bank', ifsc: 'UTIB' }, { key: 'sbi', label: 'SBI', ifsc: 'SBIN' }];
const lastMonth = () => { const d = new Date(`${todayIST().slice(0, 7)}-01T00:00:00`); d.setMonth(d.getMonth() - 1); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`; };

const Field = ({ label, children }) => <div className="min-w-0"><label className="mb-1 block text-[10px] font-semibold uppercase tracking-wide text-slate-500">{label}</label>{children}</div>;

const BankChoice = ({ bank, setBank }) => (
  <div className="flex gap-1.5" role="radiogroup" aria-label="Bank">
    {BANKS.map(b => (
      <button key={b.key} type="button" role="radio" aria-checked={bank === b.key} onClick={() => setBank(b.key)} data-testid={`bank-choice-${b.key}`}
        className={`h-9 rounded-full border px-4 text-xs font-semibold transition-colors duration-150 ${bank === b.key ? 'border-amber-600 bg-amber-600 text-white' : 'border-slate-300 bg-white text-slate-700 hover:bg-amber-50'}`}>{b.label}</button>
    ))}
  </div>
);

const useCandidates = (api, month, bank) => {
  const [cand, setCand] = useState(null);
  const [error, setError] = useState('');
  const load = useCallback(() => {
    setError('');
    api.get('/api/salary-v2/bank-files/slips', { params: { month, bank } }).then(r => setCand(r.data))
      .catch(e => { setCand(null); setError(words(e, 'Slips nahi khuli')); });
  }, [api, month, bank]);
  useEffect(() => { load(); }, [load]);
  return [cand, error, load];
};

export const BankFileMake = ({ api, onMade }) => {
  const [month, setMonth] = useState(lastMonth());
  const [bank, setBank] = useState('axis');
  const [banks, setBanks] = useState([]);
  const [bankId, setBankId] = useState('');
  const [valueDate, setValueDate] = useState(todayIST());
  const [picked, setPicked] = useState(new Set());
  const [saving, setSaving] = useState(false);
  const [cand, error, reload] = useCandidates(api, month, bank);
  useEffect(() => { api.get('/api/bank-accounts', { params: { limit: 100 } }).then(r => setBanks(r.data.accounts || [])).catch(() => setBanks([])); }, [api]);
  const mine = useMemo(() => banks.filter(b => (b.status || 'active') === 'active' && (b.ifsc_code || '').toUpperCase().startsWith(BANKS.find(x => x.key === bank).ifsc)), [banks, bank]);
  useEffect(() => { setBankId(mine[0]?.id || ''); }, [mine]);
  useEffect(() => { setPicked(new Set((cand?.ready || []).map(r => r.slip_id))); }, [cand]);
  const ready = cand?.ready || [];
  const total = ready.filter(r => picked.has(r.slip_id)).reduce((t, r) => t + r.amount, 0);
  const toggle = id => setPicked(p => { const n = new Set(p); if (n.has(id)) n.delete(id); else n.add(id); return n; });

  const make = async () => {
    setSaving(true);
    try {
      const r = await api.post('/api/salary-v2/bank-files', { month, bank, bank_account_id: bankId, value_date: valueDate, slip_ids: [...picked] });
      toast.success(r.data.message);
      for (const part of r.data.file.parts) await downloadPart(api, r.data.file, part);
      reload(); onMade();
    } catch (e) { toast.error(words(e, 'File nahi bani')); } finally { setSaving(false); }
  };

  return (
    <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-4 sm:p-5" data-testid="bank-file-make">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Field label="Mahina"><Input type="month" value={month} onChange={e => e.target.value && setMonth(e.target.value)} className="h-9" data-testid="bank-month" /></Field>
        <Field label="Bank"><BankChoice bank={bank} setBank={setBank} /></Field>
        <Field label="Company ka account (paisa yahan se)">
          <select value={bankId} onChange={e => setBankId(e.target.value)} className="h-9 w-full rounded-md border border-slate-300 bg-white px-2 text-sm" data-testid="bank-company-account">
            {!mine.length && <option value="">{BANKS.find(x => x.key === bank).label} ka account nahi</option>}
            {mine.map(b => <option key={b.id} value={b.id}>{b.bank_name} · ••{String(b.account_no || '').slice(-4)}</option>)}
          </select>
        </Field>
        <Field label="Value date"><Input type="date" value={valueDate} onChange={e => setValueDate(e.target.value)} className="h-9" data-testid="bank-value-date" /></Field>
      </div>
      {!mine.length && <p className="text-xs text-amber-800" data-testid="bank-no-account">Banks page par company ka {BANKS.find(x => x.key === bank).label} account jodiye (IFSC {BANKS.find(x => x.key === bank).ifsc}… se shuru).</p>}
      {error && <p role="alert" className="text-sm text-rose-700" data-testid="bank-slips-error">{error}</p>}
      {cand && (
        <div className="overflow-hidden rounded-xl border border-slate-200">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 bg-slate-50 px-3 py-2 text-xs">
            <label className="flex items-center gap-2 font-semibold text-slate-700"><input type="checkbox" className="h-4 w-4 accent-amber-600" checked={ready.length > 0 && picked.size === ready.length}
              onChange={() => setPicked(picked.size === ready.length ? new Set() : new Set(ready.map(r => r.slip_id)))} data-testid="bank-pick-all" />Sab chuniye</label>
            <span className="text-slate-500">Checked, unpaid slips · staff ka main account</span>
          </div>
          <div className="max-h-[420px] divide-y divide-slate-100 overflow-y-auto" data-testid="bank-ready-list">
            {ready.map(row => <ReadyRow key={row.slip_id} row={row} on={picked.has(row.slip_id)} onToggle={toggle} />)}
            {!ready.length && <p className="px-3 py-6 text-center text-sm text-slate-500" data-testid="bank-ready-empty">Is mahine ki koi slip file ke liye taiyar nahi.</p>}
          </div>
        </div>
      )}
      {cand && <LeftList rows={cand.left} />}
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3">
        <p className="text-sm text-slate-700"><span className="font-bold text-slate-900" data-testid="bank-picked-total">{formatLedgerMoney(total)}</span> · {picked.size} slips</p>
        <Button onClick={make} disabled={saving || !picked.size || !bankId || picked.size > 100} className="bg-amber-600 hover:bg-amber-700" data-access-permission="finance.salary.create" data-testid="bank-make-file">
          {saving ? <Loader2 className="mr-1 h-4 w-4 animate-spin" /> : <Download className="mr-1 h-4 w-4" />}File banaiye aur download
        </Button>
      </div>
      <p className="text-[11px] text-slate-500">Bank ka standard format. Pehli baar chhoti amount ki file se bank par check kijiye. File se paisa apne aap nahi jaata: bank pay kare tab niche &quot;Bank ne pay kiya&quot; dabaiye.</p>
    </section>
  );
};
