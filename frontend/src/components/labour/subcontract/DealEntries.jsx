import React, { useEffect, useState } from 'react';
import { ArrowRightLeft, Loader2, Pencil } from 'lucide-react';
import { toast } from 'sonner';
import { formatCurrency, formatDate } from '../../../services/api';
import { Button } from '../../ui/button';
import { errText, fieldClass, lrApi } from '../lrKit';
import { scApi } from './scKit';

const movable = e => !e.subcontract_id && !e.bill_id;

const MoveBar = ({ deal, picked, siblings, onDone }) => {
  const [to, setTo] = useState('');
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const move = async () => {
    setBusy(true);
    try {
      const res = await scApi.moveEntries(deal.id, { entry_ids: picked, to_deal_id: to, reason: reason.trim() });
      toast.success(res.message);
      onDone();
    } catch (e) { toast.error(errText(e, 'Entries nahi gayi')); } finally { setBusy(false); }
  };
  return (
    <div className="grid gap-2 rounded-xl bg-amber-50 p-3 sm:grid-cols-[1fr_1fr_auto]" data-testid={`sc-move-bar-${deal.id}`}>
      <select className={fieldClass} value={to} onChange={e => setTo(e.target.value)} data-testid={`sc-move-to-${deal.id}`}>
        <option value="">{picked.length} entry kis deal me?</option>{siblings.map(d => <option key={d.id} value={d.id}>{d.name}</option>)}</select>
      <input className={fieldClass} value={reason} maxLength={300} placeholder="Wajah (zaroori)" onChange={e => setReason(e.target.value)} data-testid={`sc-move-reason-${deal.id}`} />
      <Button disabled={busy || !to || reason.trim().length < 3} onClick={move} className="bg-amber-600 text-white hover:bg-amber-700" data-testid={`sc-move-save-${deal.id}`}>
        {busy ? <Loader2 className="mr-1 h-4 w-4 animate-spin" /> : <ArrowRightLeft className="mr-1 h-4 w-4" />}Daalo</Button>
    </div>
  );
};

// C4 "Fix deals": a deal's entries. Rate-list ones (no stage, no bill) can go to another deal of the same contractor here;
// "Badlo" opens the entry itself (pick a stage there, prices then follow that stage).
export const DealEntries = ({ deal, siblings, money, manage, onOpenEntry, onChanged }) => {
  const [rows, setRows] = useState(null);
  const [picked, setPicked] = useState([]);
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let live = true;
    lrApi.entries({ deal_id: deal.id, status: 'active' }).then(d => live && setRows(d.entries || [])).catch(e => { if (live) { setRows([]); toast.error(errText(e, 'Entries load nahi hui')); } });
    return () => { live = false; };
  }, [deal.id, tick]);
  const toggle = id => setPicked(p => (p.includes(id) ? p.filter(x => x !== id) : [...p, id]));
  const done = () => { setPicked([]); setTick(t => t + 1); onChanged(); };
  if (!rows) return <p className="flex items-center gap-2 text-xs text-slate-500" data-testid={`sc-deal-entries-loading-${deal.id}`}><Loader2 className="h-3.5 w-3.5 animate-spin" />Entries aa rahi hain…</p>;
  return (
    <div className="space-y-2" data-testid={`sc-deal-entries-${deal.id}`}>
      {!rows.length && <p className="text-xs text-slate-500">Is deal me koi chalu entry nahi.</p>}
      {rows.map(e => (
        <div key={e.id} className="flex flex-wrap items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs" data-testid={`sc-deal-entry-${e.id}`}>
          {manage && <input type="checkbox" disabled={!movable(e)} checked={picked.includes(e.id)} onChange={() => toggle(e.id)} className="h-4 w-4 accent-amber-600" data-testid={`sc-deal-entry-pick-${e.id}`} />}
          <span className="font-bold text-slate-800">{e.entry_no}</span><span className="text-slate-500">{formatDate(e.entry_date)}</span>
          <span className={`rounded-full px-2 py-0.5 font-semibold ${e.subcontract_id ? 'bg-sky-50 text-sky-800' : 'bg-rose-50 text-rose-800'}`}>{e.subcontract_id ? `Stage: ${e.work_name}` : 'Rate list'}</span>
          {e.bill_id && <span className="rounded-full bg-emerald-50 px-2 py-0.5 font-semibold text-emerald-800">Bill bana</span>}
          {money && <span className="ml-auto tabular-nums font-bold text-slate-900">{formatCurrency(e.total_amount || 0)}</span>}
          {!e.bill_id && <Button size="sm" variant="outline" className="h-7 px-2" onClick={() => onOpenEntry(e)} data-testid={`sc-deal-entry-edit-${e.id}`}><Pencil className="mr-1 h-3 w-3" />Badlo</Button>}
        </div>
      ))}
      {manage && picked.length > 0 && (siblings.length ? <MoveBar deal={deal} picked={picked} siblings={siblings} onDone={done} />
        : <p className="text-xs text-amber-800" data-testid={`sc-move-none-${deal.id}`}>Is contractor ka is site par doosra chalu deal nahi. Pehle "Naya deal" banaiye.</p>)}
    </div>
  );
};
