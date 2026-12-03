import React, { useCallback, useEffect, useState } from 'react';
import { History, Loader2, Pencil, Plus, Receipt } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { formatCurrency, formatDate, formatRate } from '../../services/api';
import { errText, fieldClass, lrApi, METHOD_LABEL } from './lrKit';
import { DealDialog } from './DealDialog';

const WORDS = { name: 'Naam', method: 'Tareeka', fixed_amount: 'Fixed rakam', rates: 'Rate', parts: 'Hisse' };
const show = (key, v) => (Array.isArray(v) ? v.map(r => (r?.item_name ? `${r.item_name} ${r.rate}` : r)).join(', ') || '—'
  : v == null || v === '' ? '—' : key === 'method' ? METHOD_LABEL[v] || v : key === 'fixed_amount' ? formatCurrency(v) : String(v));
const changeText = changes => Object.entries(changes || {}).map(([k, v]) => (v && typeof v === 'object' && !Array.isArray(v) && 'from' in v
  ? `${WORDS[k] || k}: ${show(k, v.from)} → ${show(k, v.to)}` : `${WORDS[k] || k}: ${show(k, v)}`)).join(' · ');
const ratesText = p => (p.rates || []).map(r => `${r.item_name} ${formatRate(r.rate)}/${r.unit}`).join(', ');

const StatusBox = ({ deal, part, onDone, onClose }) => {
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const closing = part.status === 'open';
  const run = async () => {
    setBusy(true);
    try { const res = await lrApi.partStatus(deal.id, part.id, { status: closing ? 'closed' : 'open', reason }); toast.success(res.message); onDone(); }
    catch (e) { toast.error(errText(e, 'Hissa nahi badla')); } finally { setBusy(false); }
  };
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3" data-testid="deal-status-box">
      <p className="w-full text-xs text-amber-900">{closing ? `"${part.name}" band karne par isme nayi entry aur nayi kist nahi banegi; iski baaki rakam dikhti rahegi.` : `"${part.name}" dobara chalu hoga: nayi entry aur kist ban sakegi.`}</p>
      <input className={`${fieldClass} min-w-[200px] flex-1`} placeholder="Wajah (zaroori)" value={reason} onChange={e => setReason(e.target.value)} data-testid="deal-status-reason" />
      <Button type="button" disabled={busy || reason.trim().length < 3} onClick={run} className="bg-amber-600 text-white hover:bg-amber-700" data-testid="deal-status-confirm">{busy ? <Loader2 className="h-4 w-4 animate-spin" /> : closing ? 'Haan, band karo' : 'Haan, chalu karo'}</Button>
      <Button type="button" variant="outline" onClick={onClose} data-testid="deal-status-cancel">Rehne do</Button>
    </div>
  );
};

const WIDE = '(min-width: 768px)';
const useWide = () => {
  const [wide, setWide] = useState(() => window.matchMedia(WIDE).matches);
  useEffect(() => {
    const media = window.matchMedia(WIDE), changed = e => setWide(e.matches);
    media.addEventListener('change', changed);
    return () => media.removeEventListener('change', changed);
  }, []);
  return wide;
};

// One part of a deal: a table row on a wide screen, a stacked block on a phone (same words, same buttons).
const PartRow = ({ deal, p, money, manage, canBill, frozen, wide, onEdit, onStatus, onKist }) => {
  const fixed = p.method === 'fixed';
  const rupees = key => (fixed ? formatCurrency(p[key]) : '—');
  const notes = <>
    {ratesText(p) && <p className="text-[11px] text-slate-500">Rate: {ratesText(p)}</p>}
    {money && fixed && <p className="text-[11px] text-slate-500" data-testid={`deal-part-compare-${p.id}`}>Tulna (sirf jaankari): haazri ke hisaab se {formatCurrency(p.compare_attendance)} · kaam ke hisaab se {formatCurrency(p.compare_work)}</p>}
  </>;
  const live = p.status === 'open' && !frozen;     // frozen deals: an open part reads "Ruka hua" (nothing new goes in)
  const chip = <span className={`whitespace-nowrap rounded-full px-2 py-0.5 text-[11px] font-bold ${live ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-600'}`} data-testid={`deal-part-status-${p.id}`}>{live ? 'Chalu' : p.status === 'open' ? 'Ruka hua' : 'Band'}</span>;
  const actions = <>
    {canBill && fixed && p.status === 'open' && p.balance > 0 && <Button size="sm" variant="outline" className="border-emerald-300 text-emerald-800" data-access-permission="finance.bill.create" onClick={() => onKist({ site_id: deal.site_id, party_id: deal.party_id, part_id: p.id })} data-testid={`deal-part-kist-${p.id}`}><Receipt className="mr-1 h-3.5 w-3.5" />Kist ka bill</Button>}
    {manage && <Button size="sm" variant="outline" onClick={() => onEdit(p)} data-testid={`deal-part-edit-${p.id}`}><Pencil className="mr-1 h-3.5 w-3.5" />Badlo</Button>}
    {manage && <Button size="sm" variant="outline" onClick={() => onStatus(p)} data-testid={`deal-part-toggle-${p.id}`}>{p.status === 'open' ? 'Band' : 'Chalu'}</Button>}
  </>;
  if (!wide) return (
    <div className="space-y-2 border-b border-slate-100 p-3 last:border-0" data-testid={`deal-part-${p.id}`}>
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0"><p className="break-words font-bold text-slate-900">{p.name}</p><p className="text-xs text-slate-600">{p.method_label} · Entries: {p.entries}</p></div>
        {chip}
      </div>
      {notes}
      {money && fixed && (
        <dl className="flex gap-2 rounded-lg bg-slate-50 p-2 text-xs">
          <div className="min-w-0 flex-1"><dt className="text-slate-500">Fixed rakam</dt><dd className="font-bold tabular-nums text-slate-900" data-testid={`deal-part-fixed-${p.id}`}>{rupees('fixed_amount')}</dd></div>
          <div className="min-w-0 flex-1"><dt className="text-slate-500">Bill bana</dt><dd className="font-bold tabular-nums text-emerald-700" data-testid={`deal-part-billed-${p.id}`}>{rupees('billed')}</dd></div>
          <div className="min-w-0 flex-1"><dt className="text-slate-500">Baaki</dt><dd className="font-black tabular-nums text-rose-700" data-testid={`deal-part-balance-${p.id}`}>{rupees('balance')}</dd></div>
        </dl>
      )}
      <div className="flex flex-wrap gap-1.5">{actions}</div>
    </div>
  );
  return (
    <tr className="border-b border-slate-100 align-top last:border-0" data-testid={`deal-part-${p.id}`}>
      <td className="px-4 py-3"><span className="font-bold text-slate-900">{p.name}</span>{notes}</td>
      <td className="whitespace-nowrap px-4 py-3 text-slate-700">{p.method_label}</td>
      {money && <>
        <td className="whitespace-nowrap px-4 py-3 text-right font-bold tabular-nums" data-testid={`deal-part-fixed-${p.id}`}>{rupees('fixed_amount')}</td>
        <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums text-emerald-700" data-testid={`deal-part-billed-${p.id}`}>{rupees('billed')}</td>
        <td className="whitespace-nowrap px-4 py-3 text-right font-black tabular-nums text-rose-700" data-testid={`deal-part-balance-${p.id}`}>{rupees('balance')}</td>
      </>}
      <td className="px-4 py-3 text-right tabular-nums">{p.entries}</td>
      <td className="px-4 py-3">{chip}</td>
      <td className="px-4 py-3"><div className="flex flex-wrap justify-end gap-1.5">{actions}</div></td>
    </tr>
  );
};

const DealCard = ({ deal, money, manage, canBill, frozen, onAdd, onEdit, onKist, onChanged }) => {
  const [toggling, setToggling] = useState(null);
  const [history, setHistory] = useState(false);
  const wide = useWide();
  const rows = deal.parts.map(p => <PartRow key={p.id} deal={deal} p={p} money={money} manage={manage} canBill={canBill} frozen={frozen} wide={wide} onEdit={part => onEdit(deal, part)} onStatus={setToggling} onKist={onKist} />);
  const head = ['Hissa', 'Tareeka', ...(money ? ['Fixed rakam', 'Bill bana', 'Baaki'] : []), 'Entries', 'Haal', ''];
  return (
    <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4" data-testid={`deal-card-${deal.id}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div><p className="text-lg font-black text-slate-900">{deal.party_name}</p><p className="text-sm text-slate-600">{deal.site_name} · {deal.parts.length} hisse</p></div>
        <div className="flex flex-wrap gap-2">
          {money && <Button size="sm" variant="ghost" onClick={() => setHistory(h => !h)} data-testid={`deal-history-btn-${deal.id}`}><History className="mr-1 h-3.5 w-3.5" />History ({deal.history?.length || 0})</Button>}
          {manage && <Button size="sm" variant="outline" onClick={() => onAdd(deal)} data-testid={`deal-add-part-${deal.id}`}><Plus className="mr-1 h-3.5 w-3.5" />Hissa jodo</Button>}
        </div>
      </div>
      {wide ? (
        <div className="overflow-x-auto rounded-xl border border-slate-100">
          <table className="w-full min-w-[760px] text-sm">
            <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
              <tr>{head.map((h, i) => <th key={h || 'act'} className={`px-4 py-2.5 ${money && i >= 2 && i <= 5 ? 'text-right' : !money && i === 2 ? 'text-right' : ''}`}>{h}</th>)}</tr>
            </thead>
            <tbody>{rows}</tbody>
          </table>
        </div>
      ) : <div className="rounded-xl border border-slate-100" data-testid={`deal-parts-phone-${deal.id}`}>{rows}</div>}
      {toggling && <StatusBox deal={deal} part={toggling} onClose={() => setToggling(null)} onDone={() => { setToggling(null); onChanged(); }} />}
      {history && (
        <ol className="space-y-1.5 rounded-xl bg-slate-50 p-3 text-xs text-slate-700" data-testid={`deal-history-${deal.id}`}>
          {(deal.history || []).map((h, i) => (
            <li key={i}><b>{formatDate(h.at)}</b> · {h.by_name} · <b>{h.action}</b>{h.part_name ? ` · ${h.part_name}` : ''}{changeText(h.changes) ? ` · ${changeText(h.changes)}` : ''}{h.reason ? ` · Wajah: ${h.reason}` : ''}</li>
          ))}
        </ol>
      )}
    </div>
  );
};

// Deals: one per site + contractor. Everyone who sees the register sees part names and methods; money only for the Owner / Super Admin / bill makers.
export const DealsTab = ({ sites, contractors, canBill, version, onKist }) => {
  const [f, setF] = useState({ site: '', party: '' });
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [dialog, setDialog] = useState(null);
  const load = useCallback(async () => {
    setLoading(true);
    try { setData(await lrApi.deals({ ...(f.site ? { site_id: f.site } : {}), ...(f.party ? { party_id: f.party } : {}) })); }
    catch (e) { toast.error(errText(e, 'Deals load nahi hue')); } finally { setLoading(false); }
  }, [f]);
  useEffect(() => { load(); }, [load, version]);
  const deals = data?.deals || [];
  return (
    <div className="space-y-4" data-testid="lr-deals">
      <div className="grid grid-cols-1 items-end gap-2 rounded-2xl border border-slate-200 bg-white p-4 sm:grid-cols-3" data-testid="lr-deals-filters">
        <label className="text-xs font-bold text-slate-600">Site<select className={fieldClass} value={f.site} onChange={e => setF({ ...f, site: e.target.value })} data-testid="lr-deals-site"><option value="">Sab sites</option>{sites.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
        <label className="text-xs font-bold text-slate-600">Contractor<select className={fieldClass} value={f.party} onChange={e => setF({ ...f, party: e.target.value })} data-testid="lr-deals-party"><option value="">Sab contractor</option>{contractors.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
        {data?.can_manage && !data.frozen && <Button onClick={() => setDialog({ mode: 'new' })} className="h-10 rounded-lg bg-slate-900 text-white hover:bg-slate-800" data-testid="lr-deal-new"><Plus className="mr-2 h-4 w-4" />Naya deal</Button>}
      </div>
      {data?.frozen ? <p className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900" data-testid="lr-deals-frozen">Deals ab band hain: purane deals, unki entries aur kist bills sirf dekhne ke liye hain. Naya deal, hissa, badlaav, Band / Chalu, kist ya deal me nayi entry nahi banti. Naya kaam <b>Subcontract</b> tab me Work par Subcontract bana kar kariye.</p>
        : <p className="text-xs text-slate-500" data-testid="lr-deals-note">Deal = ek site + ek contractor. Har hissa Fixed amount, Haazri par ya Kaam par. Deal banana zaroori nahi: bina deal ke register aaj jaisa chalta hai. Deal aur hisse sirf Owner / Super Admin banate aur badalte hain.</p>}
      {loading ? <div className="flex justify-center py-14"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div>
        : deals.length ? deals.map(d => <DealCard key={d.id} deal={d} money={data.sees_money} manage={data.can_manage && !data.frozen} canBill={canBill && !data.frozen} frozen={data.frozen} onKist={onKist} onChanged={load}
            onAdd={deal => setDialog({ mode: 'add', deal })} onEdit={(deal, part) => setDialog({ mode: 'edit', deal, part })} />)
        : <p className="rounded-2xl border border-slate-200 bg-white px-4 py-12 text-center text-slate-500" data-testid="lr-deals-empty">{data?.frozen ? 'Koi purana deal nahi.' : <>Abhi koi deal nahi. Sab entries &quot;Bina deal&quot; hain.</>}</p>}
      <DealDialog mode={dialog?.mode} deal={dialog?.deal} part={dialog?.part} sites={sites.filter(s => s.status !== 'inactive')} contractors={contractors}
        onClose={() => setDialog(null)} onSaved={() => { setDialog(null); load(); }} />
    </div>
  );
};
