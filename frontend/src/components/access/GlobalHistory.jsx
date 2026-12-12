import React, { useContext, createContext, useEffect, useMemo, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { History, ListChecks } from 'lucide-react';
import api from '../../services/managedAxios';
import { useAuth } from '../../context/AuthContext';
import { canVisitPage } from '../../services/pagePolicies';
import { actionWord, isDelete, listPlace, moduleName, recordName, withHighlight } from '../../services/historyPlaces';
import { Button } from '../ui/button';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';
import { ChangeRow } from './ChangeRow';
import { RecordEffects } from './RecordEffects';
import { RecordHighlighter } from './RecordHighlighter';

const when = time => new Date(time).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' });
const TECH = [['record_id', 'Record ID'], ['ip_address', 'IP address'], ['user_id', 'Person ID'], ['request_id', 'Request ID'], ['command_id', 'Command ID'], ['actor_type', 'Done as'], ['collection', 'Stored in']];
const valuesOf = e => e?.new_values || e?.old_values;

// Ids and network details stay in a small click box; the event line says who, what and when.
const TechBox = ({ e }) => <details className="text-xs" data-testid={`audit-tech-${e.id}`}>
  <summary className="cursor-pointer select-none text-slate-500 hover:text-slate-700" data-testid={`audit-tech-toggle-${e.id}`}>Technical details</summary>
  <dl className="mt-1 grid grid-cols-[auto,1fr] gap-x-3 gap-y-0.5 rounded-md bg-slate-50 p-2 text-slate-600 break-all" data-testid={`audit-identity-${e.id}`}>
    {TECH.map(([key, label]) => <React.Fragment key={key}><dt className="font-semibold">{label}</dt><dd>{e[key] || (key === 'ip_address' ? 'Peer IP unavailable' : '—')}</dd></React.Fragment>)}
  </dl>
</details>;

// A handler that opens the list this record lives in and lights the record up, or null when there is no list this person may open.
const useGoToList = () => {
  const navigate = useNavigate(); const location = useLocation(); const { user } = useAuth();
  return (module, recordId, { gone = false, values } = {}) => {
    const place = listPlace(module, location, values);
    if (!place || !canVisitPage(user, place.split('?')[0])) return null;
    return () => navigate(withHighlight(place, recordId, gone));
  };
};

const deletedRecords = events => {
  const latest = new Map();
  events.forEach(e => { if (e.record_id && !latest.has(e.record_id)) latest.set(e.record_id, e.action); });
  return new Set([...latest].filter(([, action]) => isDelete(action)).map(([id]) => id));
};

export const AuditTimeline = ({ events, names = {}, single = false, canJump = true, onLeave }) => {
  const goTo = useGoToList();
  const gone = useMemo(() => deletedRecords(events), [events]);
  return <div className="divide-y">{events.map(e => {
    const name = single ? '' : recordName(valuesOf(e));
    const jump = canJump && !single && e.record_id ? goTo(e.module_name, e.record_id, { gone: gone.has(e.record_id), values: valuesOf(e) }) : null;
    return <article key={e.id} className="py-4 space-y-3" data-testid={`audit-event-${e.id}`}>
      <header className="space-y-1">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <p className="text-sm font-semibold break-words" data-testid={`audit-line-${e.id}`}>{e.user_name || 'System'} · {actionWord(e.action)} · {moduleName(e.module_name)}{name && ` · ${name}`}
            {e.via === 'app' && <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 text-[11px] font-semibold text-amber-800" data-testid={`audit-via-app-${e.id}`}>App se{e.via_phone ? ` · ${e.via_phone}` : ''}</span>}</p>
          {jump && <Button type="button" size="sm" variant="ghost" className="h-7 px-2 text-xs text-teal-700" data-testid={`audit-show-in-list-${e.id}`} onClick={() => { jump(); onLeave?.(); }}><ListChecks size={13} className="mr-1" />Show in list</Button>}
        </div>
        <p className="text-xs text-slate-500" data-testid={`audit-when-${e.id}`}>{when(e.created_at)}</p>
        <TechBox e={e} />
      </header>
      <details><summary className="text-xs text-teal-700 cursor-pointer" data-testid={`audit-expand-${e.id}`}>{Object.keys(e.changed_fields || {}).length} changed fields</summary><div className="space-y-3 mt-2">{Object.entries(e.changed_fields || {}).map(([field, change]) => <ChangeRow key={field} eventId={e.id} field={field} change={change} names={names} />)}</div></details>
    </article>;
  })}</div>;
};

const HistoryOverlayContext = createContext(null);

export const HistoryOverlayProvider = ({ children }) => {
  const [target, setTarget] = useState(null);
  const { pathname } = useLocation();
  const { user } = useAuth();
  const scope = JSON.stringify([user?.company_id, user?.permission_keys, user?.assigned_site_ids]);
  useEffect(() => { setTarget(null); }, [pathname, scope]);
  return <HistoryOverlayContext.Provider value={setTarget}>
    {children}
    <RecordHighlighter />
    {target && <GlobalHistoryButton key={`${target.module}:${target.recordId}`} {...target} standalone onDismiss={() => setTarget(null)} />}
  </HistoryOverlayContext.Provider>;
};

export const GlobalHistoryButton = ({ module, recordId, testId = 'global-record-history', standalone = false, inPopup = false, compact = false, onDismiss }) => {
  const { user, hasPermission } = useAuth();
  const overlay = useContext(HistoryOverlayContext);
  const goTo = useGoToList();
  const [open, setOpen] = useState(standalone); const [events, setEvents] = useState([]); const [names, setNames] = useState({}); const [cursor, setCursor] = useState(null);
  const [error, setError] = useState(''); const [loading, setLoading] = useState(false); const [loaded, setLoaded] = useState(false);
  const [tab, setTab] = useState(recordId ? 'effects' : 'history');
  const admin = user?.is_owner || user?.is_super_admin;
  const allowed = admin || (recordId && hasPermission('audit.history.view'));
  const load = async (next = null) => {
    setLoading(true); setError('');
    try { const r = await api.get(recordId ? '/api/global-audit/record' : '/api/global-audit', { params: { module, record_id: recordId, ...(next || {}) } }); setEvents(p => next ? [...p, ...r.data.events] : r.data.events); setNames(p => ({ ...(next ? p : {}), ...(r.data.names || {}) })); setCursor(r.data.next_cursor); }
    catch (e) { setError(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'History could not be loaded'); } finally { setLoading(false); setLoaded(true); }
  };
  // Read once when the window opens, so the title can name the record and "Go to list" knows if it was deleted.
  useEffect(() => { if (open) load(); }, [open, module, recordId]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!allowed || !module) return null;
  const words = recordId ? 'Effects & history' : 'History / Log';
  const trigger = <Button type="button" size={compact ? 'icon' : 'sm'} variant="outline" className={compact ? 'h-8 w-8 shrink-0' : undefined} aria-label={compact ? words : undefined} title={compact ? words : undefined} data-testid={testId} onClick={e => { const fromPopup = Boolean(e.currentTarget.closest('[role="dialog"]')); if (overlay && !standalone) overlay({ module, recordId, inPopup: fromPopup }); else { setTab(recordId ? 'effects' : 'history'); setOpen(true); } }}><History size={14} className={compact ? undefined : 'mr-1'} />{!compact && words}</Button>;
  if (overlay && !standalone) return trigger;
  const close = () => { setOpen(false); onDismiss?.(); };
  const latest = recordId ? events[0] : null;
  const name = recordName(valuesOf(latest));
  const jump = recordId && !inPopup && loaded ? goTo(module, recordId, { gone: isDelete(latest?.action), values: valuesOf(latest) }) : null;
  return <>{!standalone && trigger}<Dialog open={open} onOpenChange={value => { setOpen(value); if (!value) onDismiss?.(); }}><DialogContent overlayStyle={inPopup ? { zIndex: 10050 } : undefined} className={`max-w-4xl max-h-[90dvh] overflow-y-auto ${inPopup ? 'z-[10051]' : ''}`} data-testid="global-history-dialog">
    <DialogHeader><div className="flex flex-wrap items-center justify-between gap-3 pr-8">
      <DialogTitle className="break-words" data-testid="global-history-title">{moduleName(module)}{recordId ? (name && <span className="font-medium text-slate-500"> · {name}</span>) : <span className="font-medium text-slate-500"> · History</span>}</DialogTitle>
      {jump && <Button type="button" size="sm" variant="outline" className="border-teal-200 text-teal-800 hover:bg-teal-50" data-testid="history-go-to-list" onClick={() => { jump(); close(); }}><ListChecks size={14} className="mr-1" />Go to list</Button>}
    </div></DialogHeader>
    {recordId && <div className="flex gap-2 border-b pb-3" role="tablist" aria-label="Record details"><Button role="tab" aria-selected={tab === 'effects'} variant={tab === 'effects' ? 'default' : 'outline'} data-testid="record-effects-tab" onClick={() => setTab('effects')}>Linked effects</Button><Button role="tab" aria-selected={tab === 'history'} variant={tab === 'history' ? 'default' : 'outline'} data-testid="record-history-tab" onClick={() => setTab('history')}>History</Button></div>}
    {recordId && tab === 'effects' ? <RecordEffects module={module} recordId={recordId} /> : <>{error && <p role="alert" className="text-red-700 text-sm" data-testid="history-error">{error}</p>}{loading && <p data-testid="history-loading">Loading…</p>}<AuditTimeline events={events} names={names} single={Boolean(recordId)} canJump={!inPopup} onLeave={close} />{!events.length && !loading && <p className="text-sm text-slate-500" data-testid="history-empty">No tracked changes since global history was enabled.</p>}{cursor && <Button variant="outline" disabled={loading} onClick={() => load(cursor)} data-testid="history-more">Earlier changes</Button>}</>}
  </DialogContent></Dialog></>;
};
