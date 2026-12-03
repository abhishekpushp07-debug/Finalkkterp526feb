// Data Masters > Site Works (Subcontract S1): each site's own list of works (Foundation, Plinth, 1st Floor...).
// It grows any time; only the name is needed. Labour Register's Subcontract tab picks its works from here.
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { ArrowDown, ArrowLeftRight, ArrowUp, Edit, Layers, Loader2, Plus, Unlink } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { MasterRowActions } from './MasterRowActions';
import { SiteWorkForm, OVER_PLAN } from './SiteWorkForm';
import { WpSyncDialog } from './WpSyncDialog';
import { useInUse } from './useInUse';
import { ReasonBox } from '../labour/subcontract/scKit';
import { useAuth } from '../../context/AuthContext';
import axios from '../../services/managedAxios';

const API = '/api/masters/site-works';
const qty = n => Number(n).toLocaleString('en-IN', { maximumFractionDigits: 4 });

const SitePicker = ({ sites, value, onChange }) => (
  <select className="h-10 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm font-semibold text-slate-800 sm:w-80" value={value} onChange={e => onChange(e.target.value)} aria-label="Site" data-testid="site-works-site">
    <option value="">Site chuniye</option>
    {sites.map(s => <option key={s.id} value={s.id}>{s.name}{s.code ? ` · ${s.code}` : ''} ({s.works} work{s.works === 1 ? '' : 's'}){s.status && s.status !== 'active' ? ` · ${s.status}` : ''}</option>)}
  </select>
);

const WP_WORD = { linked: 'Linked', renamed: 'Linked · name differs', missing: 'Stage deleted in WP' };
// onUnlink only for Owner / Super Admin: the Work and its stage stop being one, both stay.
const WpCell = ({ work, onUnlink }) => (
  <td className="text-xs" data-testid={`site-work-wp-${work.id}`}>
    {!work.wp_state ? <span className="text-slate-400">—</span>
      : <span className="inline-flex flex-wrap items-center gap-1.5"><span className={work.wp_state === 'linked' ? 'text-emerald-700' : 'text-amber-700'} title={work.wp_stage_name || ''}>{WP_WORD[work.wp_state]}{work.wp_state === 'renamed' ? `: ${work.wp_stage_name}` : ''}</span>
        {onUnlink && <button type="button" onClick={() => onUnlink(work)} className="inline-flex items-center gap-0.5 rounded border border-slate-300 px-1.5 py-0.5 text-[10px] font-bold text-slate-600 transition-colors duration-150 hover:border-rose-300 hover:text-rose-700" data-testid={`site-work-unlink-${work.id}`}><Unlink className="h-3 w-3" />Disconnect</button>}</span>}
  </td>
);

const WorkRow = ({ work, index, total, can, inUse, onEdit, onMove, onDeleted, onUnlink }) => (
  <tr data-testid={`site-work-row-${work.id}`} className={work.status === 'inactive' ? 'opacity-60' : ''}>
    <td className="text-slate-500">{index + 1}</td>
    <td className="font-medium text-slate-800 [overflow-wrap:anywhere]"><Layers className="mr-1.5 inline h-3.5 w-3.5 text-teal-600" />{work.name}
      {work.status === 'inactive' && <span className="ml-2 rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-bold text-slate-600">BAND</span>}</td>
    <td className="whitespace-nowrap text-slate-700" data-testid={`site-work-plan-${work.id}`}>{work.planned_qty ? `${qty(work.planned_qty)} ${work.unit_symbol || ''}` : '—'}</td>
    <td className="whitespace-nowrap text-xs text-slate-600">{OVER_PLAN[work.over_plan || 'warn']}</td>
    <td className="max-w-[16rem] text-xs text-slate-500 [overflow-wrap:anywhere]">{work.note || '—'}</td>
    <WpCell work={work} onUnlink={onUnlink} />
    <td className="whitespace-nowrap">
      {can.edit && <>
        <Button size="icon" variant="ghost" disabled={index === 0} aria-label={`Move ${work.name} up`} data-access-permission="masters.site_work.edit" data-testid={`site-work-up-${work.id}`} onClick={() => onMove(index, -1)}><ArrowUp className="h-4 w-4" /></Button>
        <Button size="icon" variant="ghost" disabled={index === total - 1} aria-label={`Move ${work.name} down`} data-access-permission="masters.site_work.edit" data-testid={`site-work-down-${work.id}`} onClick={() => onMove(index, 1)}><ArrowDown className="h-4 w-4" /></Button>
        <Button size="icon" variant="ghost" aria-label={`Edit ${work.name}`} data-access-permission="masters.site_work.edit" data-testid={`site-work-edit-${work.id}`} onClick={() => onEdit(work)}><Edit className="h-4 w-4" /></Button>
      </>}
      <MasterRowActions module="site_works" record={work} name={`work ${work.name}`} permission="masters.site_work.delete" canDelete={can.delete}
        deletePath={`${API}/${work.id}`} inUse={inUse} onDeleted={onDeleted} testId={`site-work-${work.id}`} />
    </td>
  </tr>
);

export const SiteWorksTab = ({ hasPermission }) => {
  const [params, setParams] = useSearchParams();
  const [sites, setSites] = useState([]);
  const [works, setWorks] = useState([]);
  const [loading, setLoading] = useState(false);
  const [form, setForm] = useState(null);
  const [syncing, setSyncing] = useState(false);
  const [unlinking, setUnlinking] = useState(null);
  const unlinkBox = useRef(null);
  const { user } = useAuth();
  const boss = Boolean(user?.is_owner || user?.is_super_admin);
  const siteId = params.get('site') || '';
  useEffect(() => {   // the box sits above the table: bring it to the eye from a row far down
    if (!unlinking || !unlinkBox.current) return;
    unlinkBox.current.scrollIntoView({ behavior: 'smooth', block: 'center' });
    unlinkBox.current.querySelector('input')?.focus({ preventScroll: true });
  }, [unlinking]);
  const sync = { in: can => can.create && hasPermission('operations.work_programme.view'), out: can => can.edit && hasPermission('operations.work_programme.create') };
  const can = { create: hasPermission('masters.site_work.create'), edit: hasPermission('masters.site_work.edit'), delete: hasPermission('masters.site_work.delete') };
  const inUse = useInUse(`${API}/in-use?site_id=${encodeURIComponent(siteId)}`, Boolean(siteId) && can.delete, works);
  const pickSite = id => setParams(p => { const next = new URLSearchParams(p); if (id) next.set('site', id); else next.delete('site'); return next; }, { replace: true });

  const loadSites = useCallback(() => axios.get(`${API}/sites`).then(r => setSites(r.data.sites || [])).catch(() => toast.error('Sites could not be loaded')), []);
  const load = useCallback(async () => {
    if (!siteId) { setWorks([]); return; }
    setLoading(true);
    try { setWorks((await axios.get(API, { params: { site_id: siteId } })).data.works || []); } catch (e) { toast.error(e.response?.data?.detail || 'Works could not be loaded'); setWorks([]); }
    finally { setLoading(false); }
  }, [siteId]);
  useEffect(() => { loadSites(); }, [loadSites]);
  useEffect(() => { load(); }, [load]);
  const changed = () => { load(); loadSites(); };

  const move = async (index, step) => {
    const ids = works.map(w => w.id);
    [ids[index], ids[index + step]] = [ids[index + step], ids[index]];
    try { await axios.post(`${API}/reorder`, { site_id: siteId, ids }); load(); } catch (e) { toast.error(e.response?.data?.detail || 'Order could not be saved'); load(); }
  };

  return (
    <div className="space-y-4" data-testid="site-works-tab">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0 space-y-1.5">
          <SitePicker sites={sites} value={siteId} onChange={pickSite} />
          <p className="text-xs text-slate-500">Har site ke Works: Foundation, Plinth, 1st Floor... Kabhi bhi jodiye; sirf naam zaroori hai.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {siteId && (sync.in(can) || sync.out(can)) && <Button onClick={() => setSyncing(true)} size="sm" variant="outline" data-access-permission="masters.site_work.view" data-testid="site-works-wp-sync-btn"><ArrowLeftRight className="mr-1 h-4 w-4" />Work Programme sync</Button>}
          {can.create && siteId && <Button onClick={() => setForm({})} size="sm" className="btn-glossy-primary" data-access-permission="masters.site_work.create" data-testid="new-site-work-btn"><Plus className="mr-1 h-4 w-4" />Add work</Button>}
        </div>
      </div>
      {!siteId ? <p className="rounded-xl border border-dashed border-slate-300 p-6 text-center text-sm text-slate-500" data-testid="site-works-pick-site">Pehle site chuniye.</p>
        : loading ? <div className="flex h-32 items-center justify-center"><Loader2 className="h-8 w-8 animate-spin text-sky-500" /></div>
        : !works.length ? <p className="rounded-xl border border-dashed border-slate-300 p-6 text-center text-sm text-slate-500" data-testid="site-works-empty">Is site par abhi koi Work nahi. "Add work" se jodiye, pehle din poori list zaroori nahi.</p>
        : <div className="space-y-3 overflow-x-auto">
          {unlinking && <div ref={unlinkBox}><ReasonBox testId="site-work-unlink-box" confirm="Disconnect karo" onClose={() => setUnlinking(null)} onDone={() => { setUnlinking(null); changed(); }}
            text={`'${unlinking.name}' ko Work Programme stage${unlinking.wp_stage_name ? ` '${unlinking.wp_stage_name}'` : ''} se todna hai? Dono delete nahi honge: Work, uske Subcontract aur entries yahin rahenge, stage aur uska plan Work Programme me. Naam same raha to agli 'Work Programme sync' inhe dobara jod degi.`}
            run={reason => axios.post(`${API}/${unlinking.id}/unlink-wp`, { reason }).then(r => r.data)} /></div>}
          <table className="w-full table-glossy" data-testid="site-works-table">
            <thead><tr><th>#</th><th>Work</th><th>Plan</th><th>Above plan</th><th>Note</th><th>Work Programme</th><th>Actions</th></tr></thead>
            <tbody>{works.map((w, i) => <WorkRow key={w.id} work={w} index={i} total={works.length} can={can} inUse={inUse[w.id]} onEdit={setForm} onMove={move} onDeleted={changed} onUnlink={boss ? setUnlinking : null} />)}</tbody>
          </table>
        </div>}
      {syncing && <WpSyncDialog siteId={siteId} canImport={sync.in(can)} canExport={sync.out(can)} onClose={() => setSyncing(false)} onDone={changed} />}
      {form && <SiteWorkForm siteId={siteId} work={form.id ? form : null} onClose={() => setForm(null)} onSaved={() => { setForm(null); changed(); }} />}
    </div>
  );
};
