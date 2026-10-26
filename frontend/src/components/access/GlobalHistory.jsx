import React, { useEffect, useState } from 'react';
import { History } from 'lucide-react';
import api from '../../services/managedAxios';
import { useAuth } from '../../context/AuthContext';
import { Button } from '../ui/button';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';

const valueText = value => value == null ? '—' : typeof value === 'object' ? JSON.stringify(value, null, 2) : String(value);
export const AuditTimeline = ({ events }) => <div className="divide-y">{events.map(e => <article key={e.id} className="py-4 space-y-3" data-testid={`audit-event-${e.id}`}><header><p className="text-sm font-semibold break-words">{e.user_name || e.user_id} · {e.action} · {e.module_name}</p><p className="text-xs text-slate-500 break-all" data-testid={`audit-identity-${e.id}`}>{new Date(e.created_at).toLocaleString()} · {e.record_id} · {e.ip_address || 'Peer IP unavailable'}</p></header><details><summary className="text-xs text-teal-700 cursor-pointer" data-testid={`audit-expand-${e.id}`}>{Object.keys(e.changed_fields || {}).length} changed fields</summary><div className="space-y-2 mt-2">{Object.entries(e.changed_fields || {}).map(([field, change]) => <div key={field} className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs border-l-2 pl-3"><p className="sm:col-span-2 font-semibold break-all">{field}</p><pre className="whitespace-pre-wrap break-all p-2 bg-red-50 text-red-800 max-h-44 overflow-y-auto" data-testid={`audit-old-${e.id}-${field}`}>{valueText(change.old)}</pre><pre className="whitespace-pre-wrap break-all p-2 bg-emerald-50 text-emerald-800 max-h-44 overflow-y-auto" data-testid={`audit-new-${e.id}-${field}`}>{valueText(change.new)}</pre></div>)}</div></details></article>)}</div>;

export const GlobalHistoryButton = ({ module, recordId, testId = 'global-record-history' }) => {
  const { user, hasPermission } = useAuth();
  const [open, setOpen] = useState(false); const [events, setEvents] = useState([]); const [cursor, setCursor] = useState(null);
  const [error, setError] = useState(''); const [loading, setLoading] = useState(false);
  const admin = user?.is_owner || user?.is_super_admin;
  const allowed = admin || (recordId && hasPermission('audit.history.view'));
  const load = async (next = null) => {
    setLoading(true); setError('');
    try { const r = await api.get(recordId ? '/api/global-audit/record' : '/api/global-audit', { params: { module, record_id: recordId, ...(next || {}) } }); setEvents(p => next ? [...p, ...r.data.events] : r.data.events); setCursor(r.data.next_cursor); }
    catch (e) { setError(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'History could not be loaded'); } finally { setLoading(false); }
  };
  useEffect(() => { if (open) load(); }, [open, module, recordId]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!allowed || !module) return null;
  return <><Button type="button" size="sm" variant="outline" data-testid={testId} onClick={() => setOpen(true)}><History size={14} className="mr-1" />History / Log</Button><Dialog open={open} onOpenChange={setOpen}><DialogContent className="max-w-4xl max-h-[90dvh] overflow-y-auto" data-testid="global-history-dialog"><DialogHeader><DialogTitle>History · {module.replaceAll('_', ' ')}</DialogTitle></DialogHeader>{error && <p role="alert" className="text-red-700 text-sm" data-testid="history-error">{error}</p>}{loading && <p data-testid="history-loading">Loading…</p>}<AuditTimeline events={events} />{!events.length && !loading && <p className="text-sm text-slate-500" data-testid="history-empty">No tracked changes since global history was enabled.</p>}{cursor && <Button variant="outline" disabled={loading} onClick={() => load(cursor)} data-testid="history-more">Earlier changes</Button>}</DialogContent></Dialog></>;
};