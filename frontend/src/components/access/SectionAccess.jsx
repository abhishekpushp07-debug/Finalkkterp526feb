import React, { useEffect, useMemo, useState } from 'react';
import { Download } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { useSite } from '../../context/SiteContext';
import { Button } from '../ui/button';
import { ScopedControl } from './ScopedControl';
import { SectionGrid } from './SectionGrid';

const LOCAL = { action: 'local' };

// Section access: one line per main section, ticks for View / Add / Edit / Check / Export, then sites.
export const SectionAccess = ({ target, direct, inherited, onChange, disabled, onSitesSaved }) => {
  const { sites } = useSite();
  const [layout, setLayout] = useState([]);
  const [siteIds, setSiteIds] = useState(target.user.assigned_site_ids || []);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.get('/api/access-control/sections').then(r => setLayout(r.data.sections)).catch(() => toast.error('Section list load nahi hui')); }, []);
  useEffect(() => { setSiteIds(target.user.assigned_site_ids || []); }, [target.user.id, target.user.assigned_site_ids]);
  const have = useMemo(() => new Set([...direct, ...inherited]), [direct, inherited]);
  const fromRole = useMemo(() => new Set(inherited), [inherited]);
  const saveSites = async () => {
    setBusy(true);
    try {
      await api.put(`/api/users/${target.user.id}`, siteIds);
      toast.success(siteIds.length ? `${siteIds.length} site ki had lag gayi` : 'Sab sites khuli hain'); onSitesSaved?.();
    } catch (e) { toast.error(typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Sites save nahi hui'); }
    finally { setBusy(false); }
  };
  return (
    <div className="space-y-4" data-testid="section-access">
      <SectionGrid layout={layout} have={have} locked={fromRole} selected={direct} onChange={onChange} disabled={disabled} />
      <p className="text-xs text-slate-500">Section par tick lagate hi uske saare hisse saath mil jate hain. Section kholkar (teer dabakar) koi bhi hissa hataya ja sakta hai. Add ya Edit ke saath us hisse ka View aur form ki zaroori lists (party, item, unit, site) khud mil jati hain. Jiske paas Bills ka Add aur Challans ka View (ya Add) hai, use "Challan → Bill convert" apne aap mil jata hai. Tick ke baad neeche "Save access" dabaiye.</p>
      <div className="rounded-xl border border-slate-200 p-3" data-testid="section-sites">
        <p className="text-sm font-semibold text-slate-900">Sites <span className="font-normal text-slate-500">· kuch na chuno to sab sites</span></p>
        <div className="mt-2 flex flex-wrap gap-2">
          {(sites || []).map(s => {
            const on = siteIds.includes(s.id);
            return <ScopedControl as="button" policy={LOCAL} type="button" key={s.id} aria-pressed={on} disabled={disabled} onClick={() => setSiteIds(on ? siteIds.filter(i => i !== s.id) : [...siteIds, s.id])} data-testid={`section-site-${s.id}`}
              className={`rounded-full border px-3 py-1 text-xs font-semibold transition-colors duration-150 ${on ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-300 bg-white text-slate-700 hover:border-slate-500'}`}>{s.name}</ScopedControl>;
          })}
        </div>
        <ScopedControl as={Button} policy={{ permission: 'admin.user.edit' }} type="button" size="sm" variant="outline" className="mt-3" disabled={disabled || busy} onClick={saveSites} data-testid="section-sites-save">Sites save karo</ScopedControl>
      </div>
    </div>
  );
};

// Kiske paas kya hai: employees x sections from the access that is really in force, with CSV export.
export const AccessMatrix = () => {
  const [data, setData] = useState(null);
  useEffect(() => { api.get('/api/access-control/matrix').then(r => setData(r.data)).catch(() => toast.error('Table load nahi hui')); }, []);
  if (!data) return <p className="text-sm text-slate-500">Load ho raha hai...</p>;
  const sections = Object.keys(data.employees.find(e => e.sections)?.sections || {});
  const cell = (e, s) => (e.all_access ? 'Sab' : data.columns.filter(c => e.sections[s][c] !== 'none').map(c => `${c === 'export' ? 'X' : c[0].toUpperCase()}${e.sections[s][c] === 'part' ? '~' : ''}`).join(' '));
  const download = () => {
    const quote = v => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const lines = [['Employee', 'Phone', 'Roles', 'Sites', ...sections], ...data.employees.map(e => [e.name, e.phone, e.roles.join(' / '), e.sites, ...sections.map(s => cell(e, s))])];
    const url = URL.createObjectURL(new Blob([`\uFEFF${lines.map(l => l.map(quote).join(',')).join('\n')}`], { type: 'text/csv' }));
    const a = document.createElement('a'); a.href = url; a.download = 'kiske-paas-kya-hai.csv'; a.click(); URL.revokeObjectURL(url);
  };
  return (
    <div className="space-y-3" data-testid="access-matrix">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-slate-600">V = View, A = Add, E = Edit, C = Check, X = Export; "~" = us section ka sirf kuch hissa.</p>
        <ScopedControl as={Button} policy={{ permission: 'admin.access_control.view' }} type="button" size="sm" variant="outline" onClick={download} data-testid="access-matrix-export"><Download className="mr-1 h-4 w-4" />Excel (CSV)</ScopedControl>
      </div>
      <div className="overflow-x-auto rounded-xl border border-slate-200">
        <table className="w-full text-xs">
          <thead><tr className="bg-slate-100 text-left"><th className="sticky left-0 bg-slate-100 px-3 py-2">Employee</th><th className="px-2 py-2">Sites</th>{sections.map(s => <th key={s} className="whitespace-nowrap px-2 py-2">{s}</th>)}</tr></thead>
          <tbody>{data.employees.map(e => (
            <tr key={e.user_id} className="border-t border-slate-100" data-testid={`matrix-row-${e.user_id}`}>
              <td className="sticky left-0 bg-white px-3 py-2 font-semibold text-slate-900">{e.name}<span className="block text-[10px] font-normal text-slate-500">{e.roles.join(', ') || (e.legacy_access ? 'purani permissions' : 'koi role nahi')}</span></td>
              <td className="px-2 py-2 text-slate-700">{e.sites}</td>
              {sections.map(s => <td key={s} className="whitespace-nowrap px-2 py-2 text-slate-800">{cell(e, s) || <span className="text-slate-300">—</span>}</td>)}
            </tr>
          ))}</tbody>
        </table>
      </div>
    </div>
  );
};
