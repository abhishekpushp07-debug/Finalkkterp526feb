import React, { useEffect, useState } from 'react';
import { History } from 'lucide-react';
import { useSearchParams } from 'react-router-dom';
import api from '../services/managedAxios';
import { Input } from '../components/ui/input';
import { Button } from '../components/ui/button';
import { ServerSelect } from '../components/ServerSelect';
import { AuditTimeline } from '../components/access/GlobalHistory';

export default function GlobalAuditPage() {
  const [query] = useSearchParams();
  const [filters, setFilters] = useState({ module: query.get('module') || '', record_id: query.get('record_id') || '', actor_id: '', from_date: '', to_date: '' });
  const [events, setEvents] = useState([]); const [cursor, setCursor] = useState(null); const [error, setError] = useState(''); const [loading, setLoading] = useState(false);
  const load = async (next = null) => { setLoading(true); setError(''); try { const r = await api.get('/api/global-audit', { params: Object.fromEntries(Object.entries({ ...filters, ...(next || {}) }).filter(([,v]) => v)) }); setEvents(p => next ? [...p, ...r.data.events] : r.data.events); setCursor(r.data.next_cursor); } catch(e) { setError(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'History could not be loaded'); } finally { setLoading(false); } };
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const set = (key, value) => setFilters(p => ({ ...p, [key]: value }));
  return <div className="max-w-6xl mx-auto space-y-6 min-w-0" data-testid="global-audit-page"><h1 className="text-2xl font-bold flex gap-2 items-center"><History size={24} />Global audit history</h1><form onSubmit={e => { e.preventDefault(); load(); }} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3"><label className="text-sm">Employee<ServerSelect endpoint="/api/access-control/users" responseKey="users" labelKey="name" value={filters.actor_id} onValueChange={v => set('actor_id', v)} testId="audit-filter-user" /></label>{[['module','Module'],['record_id','Record ID'],['from_date','From'],['to_date','To']].map(([key,label]) => <label className="text-sm" key={key}>{label}<Input data-testid={`audit-filter-${key}`} value={filters[key]} type={key.includes('date') ? 'date' : 'text'} onChange={e => set(key,e.target.value)} /></label>)}<Button type="submit" disabled={loading} data-testid="audit-apply-filters" className="self-end">Apply filters</Button></form>{error && <p role="alert" className="text-red-700 text-sm" data-testid="audit-error">{error}</p>}{loading && <p data-testid="audit-loading">Loading…</p>}<AuditTimeline events={events} />{!loading && !events.length && <p className="text-sm text-slate-500" data-testid="audit-empty">No tracked changes match these filters.</p>}{cursor && <Button variant="outline" data-testid="audit-load-more" onClick={() => load(cursor)} disabled={loading}>Earlier changes</Button>}</div>;
}