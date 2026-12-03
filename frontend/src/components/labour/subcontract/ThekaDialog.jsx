import React, { useEffect, useMemo, useState } from 'react';
import { Loader2, Plus, Save, Trash2 } from 'lucide-react';
import { toast } from 'sonner';
import { ReportModal } from '../../ReportModal';
import { Button } from '../../ui/button';
import { errText, fieldClass } from '../lrKit';
import { blankFixed, FixedFields, fixedBody, fixedProblem, fromFixed } from './FixedFields';
import { blankLine, lineBody, lineReady, RateLineFields } from './RateLineFields';
import { OVER_LABEL, scApi } from './scKit';

const Field = ({ label, children }) => <label className="block text-xs font-bold text-slate-600">{label}{children}</label>;

// Owner / Super Admin. mode 'new': a theka on a work (contractor + any mix of Fixed, Kaam rate, Haazri rate). 'edit': head + Fixed, with a reason.
export const ThekaDialog = ({ mode, work, theka, siteId, contractors, taken, onClose, onSaved }) => {
  const [head, setHead] = useState({ party_id: '', start_date: '', over_plan: 'work', note: '' });
  const [fixed, setFixed] = useState(blankFixed());
  const [lines, setLines] = useState([]);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!mode) return;
    setReason(''); setLines([]);
    setHead(mode === 'edit' ? { party_id: theka.party_id, start_date: theka.start_date || '', over_plan: theka.over_plan || 'work', note: theka.note || '' } : { party_id: '', start_date: '', over_plan: 'work', note: '' });
    setFixed(mode === 'edit' ? fromFixed(theka.fixed) : blankFixed());
  }, [mode, theka]);
  const services = useMemo(() => contractors.find(c => c.id === head.party_id)?.services || [], [contractors, head.party_id]);
  const free = contractors.filter(c => !(taken || []).includes(c.id));
  const problem = fixedProblem(fixed) || (lines.some(l => !lineReady(l)) ? 'Har rate line me service, unit aur rate (paise tak) bhariye' : '')
    || (mode === 'new' && !head.party_id ? 'Subcontractor chuniye' : '') || (mode === 'edit' && reason.trim().length < 3 ? 'Badlaav ki wajah likhiye' : '');
  const save = async () => {
    setBusy(true);
    const common = { start_date: head.start_date || null, note: head.note, over_plan: head.over_plan, fixed: fixedBody(fixed) };
    try {
      const res = mode === 'new'
        ? await scApi.create({ ...common, site_id: siteId, work_id: work.id, party_id: head.party_id, lines: lines.map(lineBody) })
        : await scApi.edit(theka.id, { ...common, reason: reason.trim() });
      toast.success(res.message); onSaved();
    } catch (e) { toast.error(errText(e, 'Subcontract save nahi hua')); } finally { setBusy(false); }
  };
  const workName = mode === 'edit' ? theka?.work_name : work?.name;
  return (
    <ReportModal open={Boolean(mode)} onClose={onClose} title={mode === 'edit' ? 'Subcontract badlo' : 'Subcontract jodo'} subtitle={`${workName || ''}${mode === 'edit' ? ` · ${theka?.party_name}` : ''}`} size="xl" testId="sc-theka-modal">
      <div className="space-y-4 overflow-y-auto p-5">
        <div className="grid gap-3 sm:grid-cols-3">
          {mode === 'new' && <Field label="Subcontractor"><select className={fieldClass} value={head.party_id} onChange={e => { setHead({ ...head, party_id: e.target.value }); setLines([]); }} data-testid="sc-theka-party">
            <option value="">Subcontractor chuniye</option>{free.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></Field>}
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
