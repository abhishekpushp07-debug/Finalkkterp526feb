import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Fuel, Plus, RotateCcw } from 'lucide-react';
import api from '../services/managedAxios';
import { useSite, siteLabel } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { ServerSelect } from '../components/ServerSelect';

export default function VehicleFuelPage() {
  const { sites } = useSite(); const { hasPermission } = useAuth();
  const [filters, setFilters] = useState({ vehicle_id: '', site_id: '', from_date: '', to_date: '' });
  const [stack, setStack] = useState([{}]);
  const [data, setData] = useState(null); const [error, setError] = useState(''); const [loading, setLoading] = useState(false);
  const seq = useRef(0);
  const set = (key, value) => { setFilters(p => ({ ...p, [key]: value })); setStack([{}]); };
  useEffect(() => {
    const current = ++seq.current; setLoading(true); setError('');
    api.get('/api/inventory/vehicle-fuel', { params: Object.fromEntries(Object.entries({ ...filters, ...stack[stack.length - 1] }).filter(([, v]) => v)) })
      .then(r => { if (current === seq.current) setData(r.data); }).catch(e => { if (current === seq.current) { setData(null); setError(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Fuel history could not be loaded'); } })
      .finally(() => { if (current === seq.current) setLoading(false); });
  }, [filters, stack]);
  return <div className="max-w-6xl mx-auto space-y-6 min-w-0" data-testid="vehicle-fuel-page">
    <header className="flex flex-wrap gap-3 justify-between"><h1 className="text-2xl font-bold flex items-center gap-2"><Fuel size={22} />Vehicle fuel</h1>{hasPermission('challan_create') && <Button asChild><Link data-testid="vehicle-fuel-new" to="/inventory/consumption/new?usage=vehicle_fuel"><Plus size={15} className="mr-1" />Issue fuel</Link></Button>}</header>
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3"><label className="text-sm">Vehicle<ServerSelect endpoint="/api/inventory/vehicle-options" params={{ include_inactive: true }} responseKey="vehicles" labelKey="vehicle_no" testId="fuel-filter-vehicle" value={filters.vehicle_id} onValueChange={v => set('vehicle_id', v)} /></label><label className="text-sm">Site<select className="w-full block p-2 border rounded bg-white" data-testid="fuel-filter-site" value={filters.site_id} onChange={e => set('site_id', e.target.value)}><option value="">All permitted sites</option>{sites.map(s => <option value={s.id} key={s.id}>{siteLabel(s)}</option>)}</select></label><label className="text-sm">From<Input data-testid="fuel-filter-from" type="date" value={filters.from_date} onChange={e => set('from_date', e.target.value)} /></label><label className="text-sm">To<Input data-testid="fuel-filter-to" type="date" value={filters.to_date} onChange={e => set('to_date', e.target.value)} /></label></div>
    {error && <p className="text-sm text-red-700" role="alert" data-testid="fuel-error">{error}</p>}
    {loading && <p data-testid="fuel-loading">Loading…</p>}
    {data && <><div className="grid grid-cols-2 lg:grid-cols-4 gap-4 border-y py-5">{[['issued_litres', 'Issued litres'], ['returned_litres', 'Returned litres'], ['net_litres', 'Net used litres'], ['net_allocated_cost', 'Allocated fuel value (₹)']].map(([key, title]) => <div key={key} className="min-w-0"><p className="text-xs text-slate-500">{title}</p><p className="font-bold text-lg break-words" data-testid={`fuel-total-${key}`}>{Number(data.totals[key]).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 4 })}</p></div>)}</div>
      <div className="divide-y">{data.entries.map(row => <div key={row.id} className="py-4 flex flex-wrap gap-3 justify-between" data-testid={`fuel-entry-${row.id}`}><div className="min-w-0 flex-1"><p className="font-semibold break-words">{row.vehicle_no} · {row.txn_date}</p><p className="text-sm text-slate-500 break-words">{row.fuel_reference} · {row.txn_type === 'return_in' ? 'Unused fuel returned' : 'Fuel issued'}</p>{row.meter_reading != null && <p className="text-xs" data-testid={`fuel-meter-${row.id}`}>{row.meter_reading} {row.meter_unit}</p>}</div><div className="text-right"><p className="font-semibold" data-testid={`fuel-value-${row.id}`}>₹{Number(row.total_amount).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</p><Link className="text-sm text-teal-700 inline-flex gap-1 items-center" data-testid={`fuel-source-${row.id}`} to={`/inventory/consumptions/${row.source_consumption_id || row.id}/return`}><RotateCcw size={13} />Issue / returns</Link></div></div>)}</div>
      {!data.entries.length && <p data-testid="fuel-empty" className="text-sm text-slate-500">No fuel movements in this period</p>}
      <div className="flex gap-3 items-center"><Button data-testid="fuel-previous" variant="outline" disabled={loading || stack.length === 1} onClick={() => setStack(s => s.slice(0, -1))}>Previous</Button><span className="text-xs" data-testid="fuel-page-number">Page {stack.length}</span><Button data-testid="fuel-next" variant="outline" disabled={loading || !data.has_more} onClick={() => setStack(s => [...s, data.next_cursor])}>Next</Button></div>
    </>}
  </div>;
}