import React, { useCallback, useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { formatCurrency, formatDate, formatRate } from '../../../services/api';
import { ReportModal } from '../../ReportModal';
import { Button } from '../../ui/button';
import { errText, fieldClass } from '../lrKit';
import { billApi } from './scKit';

const Change = ({ l }) => <span className="block text-[11px] text-slate-600">{l.item_name}{l.unit ? ` (${l.unit})` : ''}: {formatRate(l.old_rate)} → <b>{formatRate(l.new_rate)}</b> · {formatCurrency(l.old_amount)} → {formatCurrency(l.new_amount)}</span>;

// Owner / Super Admin: un-billed entries of this theka priced again on its rates (by each entry's date). Preview first; only ticked ones change.
export const RepriceDialog = ({ theka, onClose, onDone }) => {
  const [from, setFrom] = useState('');
  const [plan, setPlan] = useState(null);
  const [picked, setPicked] = useState(new Set());
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const load = useCallback(() => {
    setPlan(null);
    billApi.repricePreview(theka.id, from).then(p => { setPlan(p); setPicked(new Set(p.rows.map(r => r.id))); }).catch(e => toast.error(errText(e, 'Hisaab nahi bana')));
  }, [theka, from]);
  useEffect(() => { load(); }, [load]);
  const toggle = id => setPicked(p => { const n = new Set(p); if (n.has(id)) n.delete(id); else n.add(id); return n; });
  const apply = async () => {
    setBusy(true);
    try { const res = await billApi.reprice(theka.id, { entry_ids: [...picked], reason: reason.trim(), from_date: from || null }); toast.success(res.message); onDone(); }
    catch (e) { toast.error(errText(e, 'Rate nahi lage')); } finally { setBusy(false); }
  };
  const rows = plan?.rows || [];
  const delta = rows.filter(r => picked.has(r.id)).reduce((s, r) => s + r.new_total - r.old_total, 0);
  return (
    <ReportModal open onClose={onClose} title="Rate dobara lagao" subtitle={`${theka.party_name} · ${theka.work_name}`} size="lg" testId="sc-reprice-modal">
      <div className="space-y-3 overflow-y-auto p-5">
        <p className="text-xs text-slate-600">Sirf bina bill wali entries. Har entry apni tareekh ka subcontract ka rate leti hai. Badli entries dobara Checking me jaati hain.</p>
        <label className="block max-w-xs text-xs font-bold text-slate-600">Is tareekh se (optional)<input type="date" className={fieldClass} value={from} onChange={e => setFrom(e.target.value)} data-testid="sc-reprice-from" /></label>
        {!plan ? <Loader2 className="mx-auto h-5 w-5 animate-spin" /> : !rows.length ? <p className="rounded-lg bg-emerald-50 px-3 py-3 text-sm text-emerald-900" data-testid="sc-reprice-none">Sab entries pehle se subcontract ke rate par hain; kuch nahi badlega.</p> : <>
          <div className="max-h-72 divide-y divide-slate-100 overflow-y-auto rounded-lg border border-slate-200" data-testid="sc-reprice-rows">
            {rows.map(r => (
              <label key={r.id} className="flex cursor-pointer items-start gap-2 px-3 py-2 text-xs hover:bg-amber-50/60" data-testid={`sc-reprice-row-${r.id}`}>
                <input type="checkbox" className="mt-0.5 h-4 w-4 accent-amber-600" checked={picked.has(r.id)} onChange={() => toggle(r.id)} data-testid={`sc-reprice-check-${r.id}`} />
                <span className="min-w-0 flex-1"><b>{r.entry_no}</b> · {formatDate(r.entry_date)}{r.checked_status === 'checked' ? ' · checked' : ''}{r.lines.map((l, i) => <Change key={i} l={l} />)}</span>
                <span className="whitespace-nowrap text-right tabular-nums">{formatCurrency(r.old_total)}<br /><b>{formatCurrency(r.new_total)}</b></span>
              </label>
            ))}
          </div>
          <p className="text-sm font-semibold text-slate-800" data-testid="sc-reprice-delta">{picked.size} entries · farak {delta >= 0 ? '+' : ''}{formatCurrency(delta)}</p>
          <label className="block text-xs font-bold text-slate-600">Wajah (zaroori; har entry ki history me)<input className={fieldClass} maxLength={300} value={reason} onChange={e => setReason(e.target.value)} data-testid="sc-reprice-reason" /></label>
        </>}
        <div className="flex justify-end gap-2 border-t border-slate-200 pt-3">
          <Button type="button" variant="outline" onClick={onClose} data-testid="sc-reprice-close">Wapas</Button>
          {rows.length > 0 && <Button type="button" disabled={busy || !picked.size || reason.trim().length < 3} onClick={apply} className="bg-amber-600 text-white hover:bg-amber-700" data-testid="sc-reprice-apply">
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : `${picked.size} entries par lagao`}</Button>}
        </div>
      </div>
    </ReportModal>
  );
};
