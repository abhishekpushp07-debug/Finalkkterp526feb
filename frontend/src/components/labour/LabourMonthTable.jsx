import React, { useCallback, useEffect, useState } from 'react';
import { Loader2, Plus } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { formatCurrency } from '../../services/api';
import { attendanceText, errText, fieldClass, lrApi, StateChips, workText } from './lrKit';
import { todayIST } from '../../utils/istDate';
import { recentOrder, useRecentFirst } from '../../hooks/useRecentFirst';
import { RecentFirstButton } from '../RecentFirstButton';

const thisMonth = () => todayIST().slice(0, 7);

// Har din ki ek line; jis din entry nahi hui wahan 0 × 0, us din par tap karke baad me bhar sakte hain.
export const LabourMonthTable = ({ sites, contractors, canCreate, onFill, onOpen, version }) => {
  const [siteId, setSiteId] = useState('');
  const [partyId, setPartyId] = useState('');
  const [month, setMonth] = useState(thisMonth);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [newest, toggleNewest] = useRecentFirst('labour_month');   // latest day on top; a day's own entries keep their order
  useEffect(() => { if (!siteId && sites.length) setSiteId(sites[0].id); }, [sites, siteId]);
  const load = useCallback(async () => {
    if (!siteId || !month) return;
    setLoading(true);
    try { setData(await lrApi.month({ site_id: siteId, month, ...(partyId ? { party_id: partyId } : {}) })); }
    catch (e) { toast.error(errText(e, 'Mahine ki table load nahi hui')); }
    finally { setLoading(false); }
  }, [siteId, month, partyId]);
  useEffect(() => { load(); }, [load, version]);
  return (
    <div className="space-y-3" data-testid="lr-month">
      <div className="flex flex-wrap items-end gap-2 rounded-2xl border border-slate-200 bg-white p-4">
        <label className="w-full text-xs font-bold text-slate-600 sm:w-56">Site<select className={fieldClass} value={siteId} onChange={e => setSiteId(e.target.value)} data-testid="lr-month-site">
          {sites.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
        <label className="w-full text-xs font-bold text-slate-600 sm:w-56">Contractor<select className={fieldClass} value={partyId} onChange={e => setPartyId(e.target.value)} data-testid="lr-month-party">
          <option value="">Sab contractor</option>{contractors.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
        <label className="text-xs font-bold text-slate-600">Mahina<input type="month" className={fieldClass} value={month} onChange={e => setMonth(e.target.value)} data-testid="lr-month-month" /></label>
        {data && <p className="ml-auto text-sm font-bold text-slate-700" data-testid="lr-month-total">{data.totals.entries} entries · {formatCurrency(data.totals.amount)}</p>}
        <RecentFirstButton on={newest} onToggle={toggleNewest} testId="lr-month-recent-first" />
      </div>
      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
        {loading || !data ? <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : (
          <table className="w-full min-w-[900px] text-sm" data-testid="lr-month-table">
            <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
              <tr>{['Din', 'Contractor', 'Haazri', 'Kaam', 'Rakam', 'Haal', ''].map(h => <th key={h} className={`px-4 py-3 ${h === 'Rakam' ? 'text-right' : ''}`}>{h}</th>)}</tr>
            </thead>
            <tbody>
              {recentOrder(data.days, newest, 'date').map(day => day.entries.length ? day.entries.map((e, i) => (
                <tr key={e.id} onClick={() => onOpen(e)} className="cursor-pointer border-b border-slate-100 transition-colors hover:bg-amber-50/60" data-testid={`lr-month-row-${day.date}-${i}`}>
                  <td className="whitespace-nowrap px-4 py-2.5 font-semibold tabular-nums text-slate-800">{i === 0 ? day.date.slice(8) : ''}</td>
                  <td className="px-4 py-2.5 font-semibold text-slate-900">{e.party_name}</td>
                  <td className="px-4 py-2.5 text-slate-700">{attendanceText(e.attendance)}</td>
                  <td className="px-4 py-2.5 text-slate-700">{workText(e.work)}</td>
                  <td className="whitespace-nowrap px-4 py-2.5 text-right font-black tabular-nums">{formatCurrency(e.total_amount)}</td>
                  <td className="px-4 py-2.5"><StateChips entry={e} /></td>
                  <td className="px-4 py-2.5 text-right" onClick={ev => ev.stopPropagation()}>{canCreate && i === day.entries.length - 1 && <Button size="sm" variant="ghost" aria-label="Is din aur entry" onClick={() => onFill({ entry_date: day.date, site_id: siteId, party_id: partyId })} data-testid={`lr-month-add-${day.date}`}><Plus className="h-3 w-3" /></Button>}</td>
                </tr>
              )) : (
                <tr key={day.date} className="border-b border-slate-100 text-slate-400" data-testid={`lr-month-empty-${day.date}`}>
                  <td className="whitespace-nowrap px-4 py-2.5 tabular-nums">{day.date.slice(8)}</td>
                  <td className="px-4 py-2.5" colSpan={3}>0 × 0</td>
                  <td className="px-4 py-2.5 text-right tabular-nums">{formatCurrency(0)}</td><td />
                  <td className="px-4 py-2.5 text-right">{canCreate && !day.future && <Button size="sm" variant="outline" onClick={() => onFill({ entry_date: day.date, site_id: siteId, party_id: partyId })} data-testid={`lr-month-fill-${day.date}`}><Plus className="mr-1 h-3 w-3" />Bharo</Button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};
