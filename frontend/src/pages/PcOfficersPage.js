import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Loader2, Pencil, Search, UserPlus } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../components/ui/button';
import { Switch } from '../components/ui/switch';
import { OfficerDialog } from '../components/pc/OfficerQuickAdd';
import { errText, NoPcRight, PC, pcApi, PcShell } from '../components/pc/pcKit';

const OfficerRow = ({ officer, canEdit, onEdit, onToggle }) => (
  <tr className="border-b border-slate-100 last:border-0" data-testid={`pc-officer-row-${officer.id}`}>
    <td className="px-4 py-3 font-bold text-slate-900">{officer.name}</td>
    <td className="px-4 py-3 text-slate-700">{officer.department || '—'}</td>
    <td className="px-4 py-3 text-slate-700">{officer.designation || '—'}</td>
    <td className="px-4 py-3 text-slate-500">{officer.created_by_name || '—'}</td>
    <td className="px-4 py-3">
      <div className="flex items-center gap-2">
        {canEdit && <Switch checked={officer.status === 'active'} onCheckedChange={v => onToggle(officer, v)} data-access-permission={PC.edit} data-testid={`pc-officer-active-${officer.id}`} aria-label="Chalu / band" />}
        <span className={`text-xs font-bold ${officer.status === 'active' ? 'text-emerald-700' : 'text-slate-500'}`} data-testid={`pc-officer-status-${officer.id}`}>{officer.status === 'active' ? 'Chalu' : 'Band'}</span>
      </div>
    </td>
    <td className="px-4 py-3 text-right">
      {canEdit && <button type="button" onClick={() => onEdit(officer)} data-access-permission={PC.edit} data-testid={`pc-officer-edit-${officer.id}`} aria-label="Badlo"
        className="rounded-full p-2 text-slate-600 hover:bg-slate-100"><Pencil className="h-4 w-4" /></button>}
    </td>
  </tr>
);

export default function PcOfficersPage() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [denied, setDenied] = useState(false);
  const [q, setQ] = useState('');
  const [dialog, setDialog] = useState(null); // null | {} (new) | officer

  const load = useCallback(async () => {
    setLoading(true);
    try { setData(await pcApi.officers({ include_inactive: true })); }
    catch (e) { if (e.response?.status === 403) setDenied(true); else toast.error(errText(e, 'Govt Officers ki list load nahi hui')); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const toggle = async (officer, on) => {
    try {
      await pcApi.saveOfficer({ name: officer.name, department: officer.department, designation: officer.designation, status: on ? 'active' : 'inactive' }, officer.id);
      toast.success(on ? `${officer.name} chalu ho gaya` : `${officer.name} band ho gaya; naye PC form me nahi aayega`);
      load();
    } catch (e) { toast.error(errText(e, 'Status nahi badla')); }
  };
  const rights = data?.rights || {};
  const rows = useMemo(() => {
    const word = q.trim().toLowerCase();
    const list = data?.officers || [];
    return word ? list.filter(o => `${o.name} ${o.department || ''} ${o.designation || ''}`.toLowerCase().includes(word)) : list;
  }, [data, q]);

  return (
    <PcShell testId="pc-officers-page" title="Govt Officers" subtitle="Yeh naam sirf PC form aur PC reports me aate hain; bill, challan, payment ya wallet ki list me nahi."
      actions={<>
        <Button variant="outline" onClick={() => navigate('/pc')} data-testid="pc-officers-back"><ArrowLeft className="mr-2 h-4 w-4" />PC list</Button>
        <Button onClick={() => setDialog({})} data-access-permission={PC.create} className="rounded-full bg-teal-700 text-white hover:bg-teal-800" data-testid="pc-officer-new-btn"><UserPlus className="mr-2 h-4 w-4" />Naya officer jodo</Button>
      </>}>
      {denied ? <NoPcRight /> : <>
        <div className="relative max-w-md">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input value={q} onChange={e => setQ(e.target.value)} placeholder="Naam, vibhag ya pad se khojiye..." data-testid="pc-officers-search"
            className="h-10 w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 text-sm outline-none focus:border-teal-500" />
        </div>
        <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
          {loading ? <div className="flex justify-center py-14"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div> : (
            <table className="w-full min-w-[720px] text-sm" data-testid="pc-officers-table">
              <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wider text-slate-500">
                <tr><th className="px-4 py-3">Naam</th><th className="px-4 py-3">Vibhag</th><th className="px-4 py-3">Pad</th><th className="px-4 py-3">Kisne joda</th><th className="px-4 py-3">Status</th><th className="px-4 py-3" /></tr>
              </thead>
              <tbody>
                {rows.map(o => <OfficerRow key={o.id} officer={o} canEdit={Boolean(rights.edit)} onEdit={setDialog} onToggle={toggle} />)}
                {!rows.length && <tr><td colSpan={6} className="px-4 py-12 text-center text-slate-500" data-testid="pc-officers-empty">Abhi koi officer nahi juda.{rights.create ? ' "Naya officer jodo" se shuru kijiye.' : ''}</td></tr>}
              </tbody>
            </table>
          )}
        </div>
      </>}
      <OfficerDialog open={dialog !== null} officer={dialog?.id ? dialog : null} onClose={() => setDialog(null)} onSaved={() => { setDialog(null); load(); }} />
    </PcShell>
  );
}
