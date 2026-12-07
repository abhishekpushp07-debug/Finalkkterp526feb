import React, { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { BarChart3, BookOpen, Loader2, Plus } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../../ui/button';
import { errText, fieldClass } from '../lrKit';
import { LineDialog } from './LineDialog';
import { scApi } from './scKit';
import { ThekaCard } from './ThekaCard';
import { ThekaDialog } from './ThekaDialog';
import { ScBillDialog } from './ScBillDialog';
import { WorkBlock } from './WorkBlock';
import { DealCard } from './DealCard';
import { DealDialog } from './DealDialog';
import { FixDeals } from './FixDeals';
import { DealLedgerModal } from './DealLedgerModal';
import { OldDealsRetire } from './OldDealsRetire';

const Empty = ({ children, testId }) => <div className="rounded-2xl border border-dashed border-slate-300 bg-white/60 px-4 py-10 text-center text-sm text-slate-500" data-testid={testId}>{children}</div>;
const VIEWS = [['deal', 'Deal-wise'], ['work', 'Work-wise']];
const order = d => [d.kind !== 'auto', d.status !== 'active', (d.party_name || '').toLowerCase(), d.created_at || ''];
const byOrder = (a, b) => { const x = order(a), y = order(b); return x < y ? -1 : x > y ? 1 : 0; };

// Labour Register > Subcontract. Deal-wise (C2): site -> har contractor ke deals -> har deal ke stages. Work-wise (S3): site -> kaam -> stages.
// Contractor chuno to uske saare deals (sab sites).
export const SubcontractTab = ({ sites, contractors, version, canBill, canManage, onOpenEntry }) => {
  const [params, setParams] = useSearchParams();
  const [siteId, setSiteId] = useState(() => params.get('site') || '');
  const [partyId, setParty] = useState(() => params.get('party') || '');
  const [view, setView] = useState('deal');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [dialog, setDialog] = useState(null);
  const [bill, setBill] = useState(null);
  const closeBill = useCallback(() => setBill(null), []);
  const [ledger, setLedger] = useState(null);
  const closeLedger = useCallback(() => setLedger(null), []);
  const load = useCallback(() => {
    if (!siteId && !partyId) { setData(null); return; }
    setLoading(true);
    (siteId ? scApi.site(siteId) : scApi.party(partyId)).then(setData).catch(e => { setData(null); toast.error(errText(e, 'Subcontract load nahi hua')); }).finally(() => setLoading(false));
  }, [siteId, partyId, version]);     // version: a register entry was saved, so "Ab tak" reads again
  useEffect(() => { load(); }, [load]);
  const share = (key, id) => { const next = new URLSearchParams(params); if (id) next.set(key, id); else next.delete(key); setParams(next, { replace: true }); };     // C6: same filter as Entries
  const pickSite = id => { setSiteId(id); share('site', id); };
  const setPartyId = id => { setParty(id); share('party', id); };
  const saved = () => { setDialog(null); load(); };
  const dealOf = Object.fromEntries((data?.deals || []).map(d => [d.id, d]));
  const thekas = (data?.thekas || []).filter(t => !partyId || t.party_id === partyId).map(t => ({ ...t, deal_name: dealOf[t.deal_id]?.name }));
  const emptyAuto = d => d.kind === 'auto' && !d.entries?.count && !(data?.thekas || []).some(t => t.deal_id === d.id);     // nothing left to fix
  const deals = (data?.deals || []).filter(d => (!partyId || d.party_id === partyId) && !emptyAuto(d)).sort(byOrder);
  const siteName = id => sites.find(s => s.id === id)?.name || '';
  const openBill = (t, billId) => setBill({ thekaId: t.id, siteId: t.site_id, partyId: t.party_id, partyName: t.party_name, siteName: siteName(t.site_id) || t.site_name || '', dealId: t.deal_id, dealName: dealOf[t.deal_id]?.name, billId });
  const dealBill = d => setBill({ siteId: d.site_id, partyId: d.party_id, partyName: d.party_name, siteName: siteName(d.site_id) || d.site_name || '', dealId: d.id, dealName: d.name });
  const cardProps = { canBill, onBill: openBill, onEdit: t => setDialog({ kind: 'theka', mode: 'edit', theka: t }), onAddLine: t => setDialog({ kind: 'line', mode: 'add', theka: t }),
    onRate: (t, line) => setDialog({ kind: 'line', mode: 'rate', theka: t, line }), onChanged: load };
  const works = siteId ? (data?.works || []).filter(w => w.status === 'active' || thekas.some(t => t.work_id === w.id)) : [];
  const dealSaved = (deal, mode) => { load(); setDialog(mode === 'new' ? { kind: 'theka', mode: 'new', deal } : null); };
  const manage = Boolean(data?.can_manage);
  const siblingsOf = d => deals.filter(x => x.id !== d.id && x.site_id === d.site_id && x.party_id === d.party_id && x.status === 'active');
  const editDeal = deal => setDialog({ kind: 'deal', mode: 'edit', deal });
  const dealView = () => (deals.length ? <>
    <FixDeals deals={deals} money={data.sees_money} manage={manage} onName={editDeal} />
    {deals.map(d => <DealCard key={d.id} deal={siteId ? d : { ...d, party_name: `${d.party_name} · ${d.site_name || siteName(d.site_id)}` }}
      stages={thekas.filter(t => t.deal_id === d.id)} siblings={siblingsOf(d)} money={data.sees_money} manage={manage && Boolean(siteId)} canBill={canBill}
      onAddStage={deal => setDialog({ kind: 'theka', mode: 'new', deal })} onEditDeal={editDeal} onBill={dealBill} onOpenEntry={onOpenEntry} cardProps={cardProps}
      onLedger={x => setLedger({ partyId: x.party_id, partyName: d.party_name, siteId: x.site_id, siteName: siteName(x.site_id) || x.site_name, focus: x.id })} />)}</>
    : <Empty testId="sc-no-deals">{siteId ? 'Is site par abhi koi deal nahi. "Naya deal" se banaiye: contractor chuniye, naam rakhiye, phir stage jodiye.' : 'Is subcontractor ka abhi koi deal nahi.'}</Empty>);
  const workView = () => (siteId ? (works.length ? works.map(w => <WorkBlock key={w.id} work={w} thekas={thekas.filter(t => t.work_id === w.id)} money={data.sees_money} manage={manage}
      onNew={work => setDialog({ kind: 'theka', mode: 'new', work })} cardProps={cardProps} />)
    : <Empty testId="sc-no-works">Is site par abhi koi Work nahi. <Link className="font-bold text-amber-700 underline" to={`/settings/masters?tab=site-works&site=${encodeURIComponent(siteId)}`} data-testid="sc-go-site-works">Data Masters → Site Works</Link> me Work jodiye (ya Work Programme ke stages se laaiye).</Empty>)
    : thekas.length ? <div className="grid gap-3 xl:grid-cols-2">{thekas.map(t => <ThekaCard key={t.id} theka={t} money={data.sees_money} manage={manage} showWork {...cardProps} />)}</div>
      : <Empty testId="sc-party-empty">Is subcontractor ka abhi koi subcontract nahi.</Empty>);
  return (
    <div className="space-y-4" data-testid="sc-tab">
      {canManage && <OldDealsRetire onDone={load} />}
      <div className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 sm:grid-cols-[1fr_1fr_2fr]">
        <label className="text-xs font-bold text-slate-600">Site<select className={fieldClass} value={siteId} onChange={e => pickSite(e.target.value)} data-testid="sc-filter-site">
          <option value="">{partyId ? 'Sab sites' : 'Site chuniye'}</option>{sites.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
        <label className="text-xs font-bold text-slate-600">Subcontractor<select className={fieldClass} value={partyId} onChange={e => setPartyId(e.target.value)} data-testid="sc-filter-party">
          <option value="">Sab subcontractor</option>{contractors.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
        <div className="flex items-center justify-between gap-3 self-center">
          <p className="text-xs text-slate-500">Deal = ek contractor ki ek site par apne naam ki shart (Painting, Poori building...). Har deal me kai stage: har stage ek Work par, apna tareeka: Fixed (milestones), Kaam rate, Haazri rate, koi bhi mix.</p>
          {canBill && <Link to={`/labour-register/subcontract-report?from=lr${siteId ? `&site=${encodeURIComponent(siteId)}` : ''}${partyId ? `&party=${encodeURIComponent(partyId)}` : ''}`}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-emerald-600 bg-emerald-50 px-3 py-2 text-xs font-bold text-emerald-800 transition-colors duration-150 hover:bg-emerald-100" data-testid="sc-open-report"><BarChart3 className="h-4 w-4" />Report</Link>}
        </div>
      </div>
      {data && <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="inline-flex rounded-full border border-slate-200 bg-white p-1" data-testid="sc-view">{VIEWS.map(([k, label]) => (
          <button key={k} type="button" onClick={() => setView(k)} aria-pressed={view === k} data-testid={`sc-view-${k}`}
            className={`rounded-full px-4 py-1.5 text-xs font-bold transition-colors duration-150 ${view === k ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'}`}>{label}</button>))}</div>
        {partyId && data.sees_money && <Button variant="outline" className="rounded-full" onClick={() => setLedger({ partyId, partyName: contractors.find(c => c.id === partyId)?.name, siteId: siteId || null, siteName: siteName(siteId) })}
          data-testid="sc-party-ledger"><BookOpen className="mr-1 h-4 w-4" />Ledger (sab deal + Common)</Button>}
        {manage && siteId && view === 'deal' && <Button onClick={() => setDialog({ kind: 'deal', mode: 'new' })} className="rounded-full bg-amber-600 text-white hover:bg-amber-700" data-testid="sc-new-deal"><Plus className="mr-1 h-4 w-4" />Naya deal</Button>}
      </div>}
      {loading ? <Empty testId="sc-loading"><Loader2 className="mx-auto h-5 w-5 animate-spin" /></Empty>
        : !data ? <Empty testId="sc-pick">Site chuniye (ya subcontractor chuniye: uske saare deals sab sites par dikhenge).</Empty>
        : view === 'deal' ? dealView() : workView()}
      <DealDialog mode={dialog?.kind === 'deal' ? dialog.mode : null} deal={dialog?.deal} siteId={siteId} contractors={contractors} onClose={() => setDialog(null)} onSaved={dealSaved} />
      <ThekaDialog mode={dialog?.kind === 'theka' ? dialog.mode : null} work={dialog?.work} deal={dialog?.deal} theka={dialog?.theka} siteId={siteId} contractors={contractors}
        works={data?.works || []} deals={data?.deals || []} thekas={data?.thekas || []} onClose={() => setDialog(null)} onSaved={saved} />
      <DealLedgerModal target={ledger} onClose={closeLedger} />
      <ScBillDialog target={bill} onClose={closeBill} onSaved={() => { setBill(null); load(); }} />
      <LineDialog mode={dialog?.kind === 'line' ? dialog.mode : null} theka={dialog?.theka} line={dialog?.line} contractors={contractors} onClose={() => setDialog(null)} onSaved={saved} />
    </div>
  );
};
