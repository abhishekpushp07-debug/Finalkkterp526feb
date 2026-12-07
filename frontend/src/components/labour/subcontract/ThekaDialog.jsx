import React, { useEffect, useMemo, useState } from 'react';
import { Loader2, Plus, Save, Trash2 } from 'lucide-react';
import { toast } from 'sonner';
import { ReportModal } from '../../ReportModal';
import { Button } from '../../ui/button';
import { errText, fieldClass } from '../lrKit';
import { blankFixed, FixedFields, fixedBody, fixedProblem, fromFixed } from './FixedFields';
import { blankLine, lineBody, lineReady, RateLineFields } from './RateLineFields';
import { OVER_LABEL, scApi } from './scKit';
import { NEW_DEAL, StageWhere, whereBody, whereProblem } from './StageWhere';

const Field = ({ label, children }) => <label className="block text-xs font-bold text-slate-600">{label}{children}</label>;

// Owner / Super Admin. mode 'new': a stage (Subcontract on one Work) in a deal, any mix of Fixed, Kaam rate, Haazri rate:
// from a deal (pick the Work) or from a Work (pick contractor + deal). 'edit': head + Fixed, with a reason.
const BLANK = { party_id: '', start_date: '', over_plan: 'work', note: '', work_id: '', wp_stage_id: '', new_work: '', deal_id: '', new_deal: '' };
export const ThekaDialog = ({ mode, work, deal, theka, siteId, contractors, works = [], deals = [], thekas = [], onClose, onSaved }) => {
  const [head, setHead] = useState(BLANK);
  const [fixed, setFixed] = useState(blankFixed());
  const [lines, setLines] = useState([]);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!mode) return;
    setReason(''); setLines([]);
    setHead(mode === 'edit' ? { ...BLANK, party_id: theka.party_id, start_date: theka.start_date || '', over_plan: theka.over_plan || 'work', note: theka.note || '' } : { ...BLANK, party_id: deal?.party_id || '' });
    setFixed(mode === 'edit' ? fromFixed(theka.fixed) : blankFixed());
  }, [mode, theka, deal]);
  const services = useMemo(() => contractors.find(c => c.id === head.party_id)?.services || [], [contractors, head.party_id]);
  const problem = fixedProblem(fixed) || (lines.some(l => !lineReady(l)) ? 'Har rate line me service, unit aur rate (paise tak) bhariye' : '')
    || (mode === 'new' ? whereProblem(deal, head) : '') || (mode === 'edit' && reason.trim().length < 3 ? 'Badlaav ki wajah likhiye' : '');
  const save = async () => {
    setBusy(true);
    const common = { start_date: head.start_date || null, note: head.note, over_plan: head.over_plan, fixed: fixedBody(fixed) };
    try {
      let dealId = deal?.id || head.deal_id;
      if (mode === 'new' && dealId === NEW_DEAL) dealId = (await scApi.createDeal({ site_id: siteId, party_id: head.party_id, name: head.new_deal.trim() })).deal.id;
      const res = mode === 'new'
        ? await scApi.create({ ...common, site_id: siteId, ...(work ? { work_id: work.id } : whereBody(head)), party_id: head.party_id, deal_id: dealId, lines: lines.map(lineBody) })
        : await scApi.edit(theka.id, { ...common, reason: reason.trim() });
      toast.success(res.message); onSaved();
    } catch (e) { toast.error(errText(e, 'Subcontract save nahi hua')); } finally { setBusy(false); }
  };
  const workName = mode === 'edit' ? theka?.work_name : work?.name || works.find(w => w.id === head.work_id)?.name;
  return (
    <ReportModal open={Boolean(mode)} onClose={onClose} title={mode === 'edit' ? 'Stage badlo' : 'Stage jodo'} subtitle={`${workName || ''}${mode === 'edit' ? ` · ${theka?.party_name}` : deal ? ` · ${deal.name}` : ''}`} size="xl" testId="sc-theka-modal">
      <div className="space-y-4 overflow-y-auto p-5">
        {mode === 'new' && <StageWhere deal={deal} work={work} siteId={siteId} head={head} setHead={next => { if (next.party_id !== head.party_id) setLines([]); setHead(next); }}
          contractors={contractors} works={works} deals={deals} thekas={thekas} />}
        <div className="grid gap-3 sm:grid-cols-3">
          <Field label="Subcontract kab se (optional)"><input type="date" className={fieldClass} value={head.start_date} onChange={e => setHead({ ...head, start_date: e.target.value })} data-testid="sc-theka-start" /></Field>
          <Field label="Plan se zyada naap"><select className={fieldClass} value={head.over_plan} onChange={e => setHead({ ...head, over_plan: e.target.value })} data-testid="sc-theka-over-plan">
            <option value="work">Work ka niyam</option>{Object.entries(OVER_LABEL).map(([k, label]) => <option key={k} value={k}>{label}</option>)}</select></Field>
        </div>
        <Field label="Note (optional)"><input className={fieldClass} maxLength={300} value={head.note} onChange={e => setHead({ ...head, note: e.target.value })} data-testid="sc-theka-note" /></Field>
        <FixedFields value={fixed} onChange={setFixed} />
        {mode === 'new' && <div className="space-y-2 rounded-xl border border-slate-200 p-3" data-testid="sc-theka-lines">
          <p className="text-sm font-bold text-slate-800">Kaam rate / Haazri rate <span className="font-normal text-slate-500">(optional; baad me bhi jod sakte hain)</span></p>
          {!head.party_id && <p className="text-xs text-slate-500">Pehle subcontractor chuniye; uski services yahan aayengi.</p>}
          {lines.map((l, i) => (
            <div key={i} className="flex items-start gap-2">
              <div className="flex-1"><RateLineFields line={l} services={services} onChange={v => setLines(list => list.map((x, j) => (j === i ? v : x)))} testId={`sc-new-line-${i}`} /></div>
              <button type="button" aria-label="Rate hatao" className="mt-2.5 text-slate-400 transition-colors hover:text-rose-600" onClick={() => setLines(list => list.filter((_, j) => j !== i))} data-testid={`sc-new-line-remove-${i}`}><Trash2 className="h-4 w-4" /></button>
            </div>
          ))}
          {head.party_id && <div className="flex flex-wrap gap-2">
            <Button type="button" variant="outline" size="sm" onClick={() => setLines(list => [...list, blankLine('work')])} data-testid="sc-new-line-add-work"><Plus className="mr-1 h-3.5 w-3.5" />Kaam rate</Button>
            <Button type="button" variant="outline" size="sm" onClick={() => setLines(list => [...list, blankLine('attendance')])} data-testid="sc-new-line-add-attendance"><Plus className="mr-1 h-3.5 w-3.5" />Haazri rate</Button>
          </div>}
        </div>}
        {mode === 'edit' && <Field label="Badlaav ki wajah (zaroori; history me rahegi)"><input className={fieldClass} maxLength={300} value={reason} onChange={e => setReason(e.target.value)} data-testid="sc-theka-reason" /></Field>}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4">
          <p className="text-xs text-slate-500" data-testid="sc-theka-hint">{problem || 'Sab optional hai: jo chahiye wahi bhariye. Har badlaav subcontract ki history me jaata hai.'}</p>
          <div className="flex gap-2">
            <Button type="button" variant="outline" onClick={onClose} data-testid="sc-theka-close">Wapas</Button>
            <Button type="button" onClick={save} disabled={busy || Boolean(problem)} className="bg-slate-900 text-white hover:bg-slate-800" data-testid="sc-theka-save">
              {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <><Save className="mr-1 h-4 w-4" />Save</>}</Button>
          </div>
        </div>
      </div>
    </ReportModal>
  );
};
