import React, { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Loader2, Plus, Receipt } from 'lucide-react';
import { toast } from 'sonner';
import { useSite } from '../context/SiteContext';
import { formatCurrency, formatDate } from '../services/api';
import { Button } from '../components/ui/button';
import { BudgetPeriod } from '../components/budget/budgetKit';
import { RANGE_PRESETS, presetRange } from '../components/reports/rangeExportKit';
import { RejectedBadges } from '../components/RejectedBadge';
import { errText, fieldClass, LrShell, StateChips } from '../components/labour/lrKit';
import { linesText, routeText, TR, tripApi } from '../components/trips/tripKit';
import { TripForm } from '../components/trips/TripForm';
import { TripBillDialog } from '../components/trips/TripBillDialog';

const monthRange = () => presetRange(RANGE_PRESETS.find(p => p.key === 'month') || RANGE_PRESETS[0]);
const STATUS = [['active', 'Chalu'], ['cancelled', 'Cancel'], ['', 'Sab']];
const BILLED = [['', 'Bill: sab'], ['false', 'Bill baaki'], ['true', 'Bill bana']];
const HEAD = ['Date', 'TR No', 'Site', 'Transporter', 'Gaadi', 'Kahan se → kahan', 'Bhaada', 'Katauti', 'Rakam', 'Haal'];

const Tiles = ({ totals }) => (
  <div className="grid grid-cols-2 gap-3 sm:grid-cols-5" data-testid="trip-tiles">
    {[['trips', 'Trips', totals.trips || 0], ['amount', 'Rakam', formatCurrency(totals.amount)], ['unbilled', 'Bill baaki', formatCurrency(totals.unbilled)],
      ['billed', 'Bill bana', formatCurrency(totals.billed)], ['cuts', 'Katauti', formatCurrency(totals.cuts)]].map(([k, label, value]) => (
      <div key={k} className="rounded-2xl border border-slate-200 bg-white p-4" data-testid={`trip-tile-${k}`}>
        <p className="text-[11px] font-bold uppercase tracking-wider text-slate-500">{label}</p>
        <p className="mt-1 text-xl font-black tabular-nums text-slate-900">{value}</p>
      </div>
    ))}
  </div>
);

const Row = ({ trip, onOpen }) => {
  const off = trip.status === 'cancelled' || trip.checked_status === 'rejected';
  return (
    <tr onClick={() => onOpen(trip)} data-testid={`trip-row-${trip.id}`}
      className={`cursor-pointer border-b border-slate-100 transition-colors last:border-0 hover:bg-sky-50/60 ${trip.status === 'cancelled' ? 'opacity-60' : ''}`}>
      <td className="whitespace-nowrap px-4 py-3 tabular-nums text-slate-700">{formatDate(trip.entry_date)}</td>
      <td className="whitespace-nowrap px-4 py-3 font-bold text-slate-900">{trip.entry_no}</td>
      <td className="px-4 py-3 text-slate-700">{trip.site_name}</td>
      <td className="px-4 py-3 font-semibold text-slate-900">{trip.party_name}</td>
      <td className="whitespace-nowrap px-4 py-3 font-mono text-xs text-slate-700">{trip.vehicle_no}</td>
      <td className="px-4 py-3 text-slate-700">{routeText(trip)}{trip.material && <p className="text-[11px] text-slate-500">Maal: {trip.material}</p>}</td>
      <td className="px-4 py-3 text-slate-700">{linesText(trip.lines)}</td>
      <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums text-rose-700">{trip.cut_amount > 0 ? formatCurrency(trip.cut_amount) : '—'}</td>
      <td className={`whitespace-nowrap px-4 py-3 text-right font-black tabular-nums ${off ? 'line-through text-slate-400' : ''}`} data-testid={`trip-row-amount-${trip.id}`}>{formatCurrency(trip.total_amount)}</td>
      <td className="px-4 py-3"><StateChips entry={trip} testId={`trip-row-state-${trip.id}`} /></td>
    </tr>
  );
};

const Trips = ({ sites, transporters, onOpen, version }) => {
  const [[from, to], setRange] = useState(monthRange);
  const [f, setF] = useState({ site: '', party: '', status: 'active', billed: '' });
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const load = useCallback(async () => {
    if (from > to) return;
    setLoading(true);
    try {
      setData(await tripApi.entries({ date_from: from, date_to: to, ...(f.site ? { site_ids: f.site } : {}), ...(f.party ? { party_id: f.party } : {}),
        ...(f.status ? { status: f.status } : {}), ...(f.billed ? { billed: f.billed } : {}) }));
    } catch (e) { toast.error(errText(e, 'Trips load nahi hui')); } finally { setLoading(false); }
  }, [from, to, f]);
  useEffect(() => { load(); }, [load, version]);
  const rows = data?.entries || [];
  const pick = (key, list, all) => (
    <select className={fieldClass} value={f[key]} onChange={e => setF({ ...f, [key]: e.target.value })} data-testid={`trip-filter-${key}`}>
      {all && <option value="">{all}</option>}{list.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
  );
  return (
    <div className="space-y-4">
      <Tiles totals={data?.totals || {}} />
      <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-4" data-testid="trip-filters">
        <BudgetPeriod from={from} to={to} onChange={(a, b) => setRange([a, b])} testId="trip-period" />
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          {pick('site', sites.map(s => [s.id, s.name]), 'Sab sites')}{pick('party', transporters.map(t => [t.id, t.name]), 'Sab transporter')}
          {pick('status', STATUS)}{pick('billed', BILLED)}
        </div>
      </div>
      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
        {loading ? <div className="flex justify-center py-14"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : (
          <table className="w-full min-w-[1150px] text-sm" data-testid="trip-table">
            <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
              <tr>{HEAD.map((h, i) => <th key={h} className={`px-4 py-3 ${i === 7 || i === 8 ? 'text-right' : ''}`}>{h}</th>)}</tr>
            </thead>
            <tbody>
              {rows.map(t => <Row key={t.id} trip={t} onOpen={onOpen} />)}
              {!rows.length && <tr><td colSpan={HEAD.length} className="px-4 py-12 text-center text-slate-500" data-testid="trip-empty">Is period me koi trip nahi.</td></tr>}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};

export default function TripRegisterPage() {
  const { sites } = useSite();
  const [params, setParams] = useSearchParams();
  const [transporters, setTransporters] = useState([]);
  const [ready, setReady] = useState(false);
  const [rights, setRights] = useState({});
  const [form, setForm] = useState(null);
  const [billing, setBilling] = useState(false);
  const [version, setVersion] = useState(0);
  const siteList = (sites || []).filter(s => s.id);
  useEffect(() => { tripApi.transporters().then(d => { setTransporters(d.transporters || []); setRights(d.rights || {}); setReady(true); }).catch(e => toast.error(errText(e, 'Transporter list load nahi hui'))); }, []);
  const wanted = params.get('open');
  useEffect(() => { if (wanted) tripApi.entry(wanted).then(d => setForm({ entry: d.entry })).catch(e => toast.error(errText(e, 'Trip nahi mili'))); }, [wanted]);
  const close = () => { setForm(null); if (wanted) setParams({}, { replace: true }); };
  const saved = () => { close(); setVersion(v => v + 1); };
  return (
    <LrShell testId="trip-register-page" eyebrow="Transporter · Gaadi bhaada" title={<>Trip Register<RejectedBadges modules={['trip_register']} /></>}
      subtitle="Har trip: tareekh, site, gaadi, kahan se → kahan, maal, transporter ki rate list se bhaada aur katauti (diesel ya maal humne diya). Trip Checking me jaati hai; transporter ka baaki 'Trip se bill' se banta hai, kharcha payment par."
      actions={<>
        {rights.bill && <Button variant="outline" onClick={() => setBilling(true)} data-access-permission="finance.bill.create" className="rounded-full border-emerald-300 text-emerald-800 hover:bg-emerald-50" data-testid="trip-bill-btn"><Receipt className="mr-2 h-4 w-4" />Trip se bill</Button>}
        {rights.create && <Button onClick={() => setForm({})} data-access-permission={TR.create} className="rounded-full bg-sky-700 text-white hover:bg-sky-800" data-testid="trip-new-btn"><Plus className="mr-2 h-4 w-4" />Nayi trip</Button>}
      </>}>
      {ready && !transporters.length && <p className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900" data-testid="trip-no-transporter">Abhi koi transporter nahi. Parties me party type banaiye jiska hisaab 'Trip' ho (Parties → Hisaab ka tareeka), phir us type ki party aur uski bhaada service jodiye.</p>}
      <Trips sites={siteList} transporters={transporters} onOpen={t => setForm({ entry: t })} version={version} />
      <TripBillDialog open={billing} transporters={transporters} onClose={() => setBilling(false)} onDone={() => setVersion(v => v + 1)} />
      <TripForm open={Boolean(form)} entry={form?.entry} transporters={transporters} sites={siteList} rights={rights} onClose={close} onSaved={saved} />
    </LrShell>
  );
}
