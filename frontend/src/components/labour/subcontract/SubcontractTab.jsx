import React, { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { BarChart3, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { errText, fieldClass } from '../lrKit';
import { LineDialog } from './LineDialog';
import { scApi } from './scKit';
import { ThekaCard } from './ThekaCard';
import { ThekaDialog } from './ThekaDialog';
import { ScBillDialog } from './ScBillDialog';
import { WorkBlock } from './WorkBlock';

const Empty = ({ children, testId }) => <div className="rounded-2xl border border-dashed border-slate-300 bg-white/60 px-4 py-10 text-center text-sm text-slate-500" data-testid={testId}>{children}</div>;

// Labour Register > Subcontract (S3): site chuno -> kaam -> har kaam ke theke. Contractor chuno to uske saare theke (sab sites).
export const SubcontractTab = ({ sites, contractors, version, canBill }) => {
  const [params, setParams] = useSearchParams();
  const [siteId, setSiteId] = useState(() => params.get('site') || '');
  const [partyId, setPartyId] = useState('');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [dialog, setDialog] = useState(null);
  const [bill, setBill] = useState(null);
  const closeBill = useCallback(() => setBill(null), []);
  const load = useCallback(() => {
    if (!siteId && !partyId) { setData(null); return; }
    setLoading(true);
    (siteId ? scApi.site(siteId) : scApi.party(partyId)).then(setData).catch(e => { setData(null); toast.error(errText(e, 'Subcontract load nahi hua')); }).finally(() => setLoading(false));
  }, [siteId, partyId, version]);     // version: a register entry was saved, so "Ab tak" reads again
  useEffect(() => { load(); }, [load]);
  const pickSite = id => { setSiteId(id); const next = new URLSearchParams(params); if (id) next.set('site', id); else next.delete('site'); setParams(next, { replace: true }); };
  const saved = () => { setDialog(null); load(); };
  const thekas = (data?.thekas || []).filter(t => !partyId || t.party_id === partyId);
  const openBill = (t, billId) => setBill({ thekaId: t.id, siteId: t.site_id, partyId: t.party_id, partyName: t.party_name, siteName: sites.find(s => s.id === t.site_id)?.name || t.site_name || '', billId });
  const cardProps = { canBill, onBill: openBill, onEdit: t => setDialog({ kind: 'theka', mode: 'edit', theka: t }), onAddLine: t => setDialog({ kind: 'line', mode: 'add', theka: t }),
    onRate: (t, line) => setDialog({ kind: 'line', mode: 'rate', theka: t, line }), onChanged: load };
  const works = siteId ? (data?.works || []).filter(w => w.status === 'active' || thekas.some(t => t.work_id === w.id)) : [];
  return (
    <div className="space-y-4" data-testid="sc-tab">
      <div className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 sm:grid-cols-[1fr_1fr_2fr]">
        <label className="text-xs font-bold text-slate-600">Site<select className={fieldClass} value={siteId} onChange={e => pickSite(e.target.value)} data-testid="sc-filter-site">
          <option value="">{partyId ? 'Sab sites' : 'Site chuniye'}</option>{sites.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
        <label className="text-xs font-bold text-slate-600">Subcontractor<select className={fieldClass} value={partyId} onChange={e => setPartyId(e.target.value)} data-testid="sc-filter-party">
          <option value="">Sab subcontractor</option>{contractors.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
        <div className="flex items-center justify-between gap-3 self-center">
          <p className="text-xs text-slate-500">Subcontract = ek Work par ek Subcontractor ki shart: Fixed (milestones ke saath ya bina), Kaam rate (sq ft, rft, nos...), Haazri rate. Sab optional, koi bhi mix. Works Data Masters → Site Works me bante hain.</p>
          {canBill && <Link to={`/labour-register/subcontract-report?from=lr${siteId ? `&site=${encodeURIComponent(siteId)}` : ''}${partyId ? `&party=${encodeURIComponent(partyId)}` : ''}`}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-emerald-600 bg-emerald-50 px-3 py-2 text-xs font-bold text-emerald-800 transition-colors duration-150 hover:bg-emerald-100" data-testid="sc-open-report"><BarChart3 className="h-4 w-4" />Report</Link>}
        </div>
      </div>
      {loading ? <Empty testId="sc-loading"><Loader2 className="mx-auto h-5 w-5 animate-spin" /></Empty>
        : !data ? <Empty testId="sc-pick">Site chuniye (ya subcontractor chuniye: uske saare subcontracts sab sites par dikhenge).</Empty>
        : siteId ? (works.length ? works.map(w => <WorkBlock key={w.id} work={w} thekas={thekas.filter(t => t.work_id === w.id)} money={data.sees_money} manage={data.can_manage}
            onNew={work => setDialog({ kind: 'theka', mode: 'new', work })} cardProps={cardProps} />)
          : <Empty testId="sc-no-works">Is site par abhi koi Work nahi. <Link className="font-bold text-amber-700 underline" to={`/settings/masters?tab=site-works&site=${encodeURIComponent(siteId)}`} data-testid="sc-go-site-works">Data Masters → Site Works</Link> me Work jodiye (ya Work Programme ke stages se laaiye).</Empty>)
        : thekas.length ? <div className="grid gap-3 xl:grid-cols-2">{thekas.map(t => <ThekaCard key={t.id} theka={t} money={data.sees_money} manage={data.can_manage} showWork {...cardProps} />)}</div>
        : <Empty testId="sc-party-empty">Is subcontractor ka abhi koi subcontract nahi.</Empty>}
      <ThekaDialog mode={dialog?.kind === 'theka' ? dialog.mode : null} work={dialog?.work} theka={dialog?.theka} siteId={siteId} contractors={contractors}
        taken={dialog?.work ? (data?.thekas || []).filter(t => t.work_id === dialog.work.id).map(t => t.party_id) : []} onClose={() => setDialog(null)} onSaved={saved} />
      <ScBillDialog target={bill} onClose={closeBill} onSaved={() => { setBill(null); load(); }} />
      <LineDialog mode={dialog?.kind === 'line' ? dialog.mode : null} theka={dialog?.theka} line={dialog?.line} contractors={contractors} onClose={() => setDialog(null)} onSaved={saved} />
    </div>
  );
};
