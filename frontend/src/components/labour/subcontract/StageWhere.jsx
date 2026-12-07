import React, { useEffect, useState } from 'react';
import { fieldClass } from '../lrKit';
import { scApi } from './scKit';

export const NEW_DEAL = 'new';
export const NEW_WORK = 'new-work';
const WP = 'wp:';
const Field = ({ label, children }) => <label className="block text-xs font-bold text-slate-600">{label}{children}</label>;

// Where a new stage goes (C2). From a deal: pick the Work (each work once per deal). From a Work: pick the contractor and his deal
// (or a new deal with a name). One contractor may have many deals on the same work.
// C3: a stage is an existing Work, a new Work typed by hand, or a Work Programme stage (copied into Site Works once, linked).
const DealStage = ({ deal, siteId, head, setHead, works, thekas }) => {
  const [wp, setWp] = useState([]);
  useEffect(() => {
    let live = true;
    scApi.wpPlan(siteId).then(d => live && setWp((d.from_wp || []).filter(r => r.action === 'create' || r.action === 'link'))).catch(() => live && setWp([]));
    return () => { live = false; };
  }, [siteId]);
  const inDeal = new Set(thekas.filter(t => t.deal_id === deal.id).map(t => t.work_id));
  const free = works.filter(w => w.status === 'active' && !inDeal.has(w.id));
  const value = head.wp_stage_id ? `${WP}${head.wp_stage_id}` : head.work_id;
  const pick = v => setHead({ ...head, work_id: v.startsWith(WP) ? '' : v, wp_stage_id: v.startsWith(WP) ? v.slice(WP.length) : '' });
  return (
    <div className="space-y-2">
      <Field label={`Stage (Work) · deal "${deal.name}" · ${deal.party_name}`}>
        <select className={fieldClass} value={value} onChange={e => pick(e.target.value)} data-testid="sc-stage-work">
          <option value="">Stage chuniye</option>
          {free.length > 0 && <optgroup label="Site ke Works">{free.map(w => <option key={w.id} value={w.id}>{w.name}</option>)}</optgroup>}
          {wp.length > 0 && <optgroup label="Work Programme se">{wp.map(r => <option key={r.id} value={`${WP}${r.id}`}>{r.name}</option>)}</optgroup>}
          <option value={NEW_WORK}>+ Naya stage (naam likhiye)</option>
        </select></Field>
      {head.work_id === NEW_WORK && <Field label="Naye stage ka naam (Site Works me bhi jud jayega)"><input className={fieldClass} maxLength={120} value={head.new_work}
        placeholder="Plinth, 1st floor slab, Aadhi chhat..." onChange={e => setHead({ ...head, new_work: e.target.value })} data-testid="sc-stage-new-work" /></Field>}
      {head.wp_stage_id && <p className="rounded-lg bg-sky-50 px-3 py-2 text-xs text-sky-900" data-testid="sc-stage-wp-note">Work Programme ka stage Site Works me ek baar judega (ya same naam ke Work se link hoga). Uski progress is stage par dikhegi; bill aap khud banayenge.</p>}
    </div>
  );
};

export const StageWhere = ({ deal, work, siteId, head, setHead, contractors, works, deals, thekas }) => {
  if (deal) return <DealStage deal={deal} siteId={siteId} head={head} setHead={setHead} works={works} thekas={thekas} />;
  const theirs = deals.filter(d => d.party_id === head.party_id && d.status === 'active' && !thekas.some(t => t.deal_id === d.id && t.work_id === work?.id));
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      <Field label="Subcontractor"><select className={fieldClass} value={head.party_id} onChange={e => setHead({ ...head, party_id: e.target.value, deal_id: '' })} data-testid="sc-theka-party">
        <option value="">Subcontractor chuniye</option>{contractors.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></Field>
      {head.party_id && <Field label="Deal"><select className={fieldClass} value={head.deal_id} onChange={e => setHead({ ...head, deal_id: e.target.value })} data-testid="sc-theka-deal">
        <option value="">Deal chuniye</option>{theirs.map(d => <option key={d.id} value={d.id}>{d.name}</option>)}<option value={NEW_DEAL}>+ Naya deal</option></select></Field>}
      {head.deal_id === NEW_DEAL && <Field label="Naye deal ka naam"><input className={fieldClass} maxLength={60} value={head.new_deal} placeholder="Painting, Furnishing..." onChange={e => setHead({ ...head, new_deal: e.target.value })} data-testid="sc-theka-new-deal" /></Field>}
    </div>
  );
};

export const whereBody = head => (head.wp_stage_id ? { wp_stage_id: head.wp_stage_id } : head.work_id === NEW_WORK ? { new_work_name: head.new_work.trim() } : { work_id: head.work_id });
export const whereProblem = (deal, head) => (deal ? (!head.work_id && !head.wp_stage_id ? 'Stage chuniye' : head.work_id === NEW_WORK && head.new_work.trim().length < 2 ? 'Naye stage ka naam likhiye' : '')
  : !head.party_id ? 'Subcontractor chuniye' : !head.deal_id ? 'Deal chuniye (ya naya deal)' : head.deal_id === NEW_DEAL && head.new_deal.trim().length < 2 ? 'Naye deal ka naam likhiye' : '');
