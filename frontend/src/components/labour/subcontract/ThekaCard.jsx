import React, { useState } from 'react';
import { History, Pencil, Plus } from 'lucide-react';
import { formatCurrency, formatDate, formatRate } from '../../../services/api';
import { Button } from '../../ui/button';
import { KIND_LABEL, OVER_LABEL, ReasonBox, scApi } from './scKit';
import { ThekaHistory } from './ThekaHistory';
import { ThekaPdfButton } from './ThekaPdfButton';
import { ThekaProgress } from './ThekaProgress';
import { ThekaBills } from './ThekaBills';
import { RepriceDialog } from './RepriceDialog';

const Chip = ({ on, testId }) => <span className={`whitespace-nowrap rounded-full px-2 py-0.5 text-[11px] font-bold ${on ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-600'}`} data-testid={testId}>{on ? 'Chalu' : 'Band'}</span>;

const LineRow = ({ theka, line, manage, onRate, onAsk }) => (
  <div className="flex flex-wrap items-center gap-x-4 gap-y-1 border-b border-slate-100 py-2 last:border-0" data-testid={`sc-line-${line.id}`}>
    <span className={`rounded-md px-1.5 py-0.5 text-[11px] font-bold ${line.kind === 'work' ? 'bg-sky-100 text-sky-800' : 'bg-violet-100 text-violet-800'}`}>{KIND_LABEL[line.kind]}</span>
    <span className="min-w-[120px] flex-1 text-sm font-semibold text-slate-800">{line.item_name}
      {line.versions.length > 1 && <span className="block text-[11px] font-normal text-slate-500" data-testid={`sc-line-versions-count-${line.id}`}>{line.versions.length} rate (tareekh se)</span>}</span>
    <span className="text-sm font-bold text-slate-900" data-testid={`sc-line-rate-${line.id}`}>
      {line.rate_now != null ? `${formatRate(line.rate_now)} / ${line.unit}` : `${formatRate(line.versions[0].rate)} / ${line.unit} · ${formatDate(line.starts_on)} se`}</span>
    <Chip on={line.status === 'active'} testId={`sc-line-status-${line.id}`} />
    {manage && <span className="flex gap-1.5">
      <Button size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={() => onRate(line)} data-testid={`sc-line-rate-btn-${line.id}`}>Rate badlo</Button>
      <Button size="sm" variant="outline" className="h-7 px-2 text-xs" onClick={() => onAsk({ kind: 'line', line })} data-testid={`sc-line-toggle-${line.id}`}>{line.status === 'active' ? 'Band' : 'Chalu'}</Button>
      <Button size="sm" variant="outline" className="h-7 px-2 text-xs text-rose-700" onClick={() => onAsk({ kind: 'remove', line })} data-testid={`sc-line-remove-${line.id}`}>Hatao</Button>
    </span>}
  </div>
);

const Worth = ({ theka }) => (
  <div className="flex flex-wrap gap-x-2 gap-y-1 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-900" data-testid={`sc-worth-${theka.id}`}>
    <span>Subcontract ki kimat: <b>{formatCurrency(theka.worth.total)}</b></span>
    <span className="text-amber-800/80">= {theka.fixed ? `Fixed ${formatCurrency(theka.worth.fixed)} + ` : ''}plan matra × aaj ka rate {formatCurrency(theka.worth.by_plan)}</span>
  </div>
);

const Fixed = ({ theka }) => (
  <div className="text-xs text-slate-700" data-testid={`sc-fixed-${theka.id}`}>
    <span className="font-bold text-slate-900">Fixed {formatCurrency(theka.fixed.amount)}</span>
    {theka.fixed.milestones.length > 0 ? <span className="ml-2 inline-flex flex-wrap gap-1.5">{theka.fixed.milestones.map(m => (
      <span key={m.id} className="rounded-full bg-slate-100 px-2 py-0.5" data-testid={`sc-milestone-${m.id}`}>{m.name} {m.percent}% · {formatCurrency(theka.fixed.amount * m.percent / 100)}</span>))}</span>
      : <span className="ml-2 text-slate-500">bina milestone (bill kist se)</span>}
  </div>
);

const ASK = {
  line: (t, a) => ({ text: a.line.status === 'active' ? `"${a.line.item_name}" ka rate band hoga: nayi entry me nahi aayega. Purani entries waisi hi rahengi.` : `"${a.line.item_name}" ka rate dobara chalu hoga.`,
    confirm: a.line.status === 'active' ? 'Haan, band karo' : 'Haan, chalu karo', run: r => scApi.changeLine(t.id, a.line.id, { action: a.line.status === 'active' ? 'close' : 'open', reason: r }) }),
  remove: (t, a) => ({ text: `"${a.line.item_name}" ka rate subcontract se hatega. Kisi entry me laga ho to nahi hatega (tab Band kariye).`, confirm: 'Haan, hatao', tone: 'rose', run: r => scApi.removeLine(t.id, a.line.id, r) }),
  status: t => ({ text: t.status === 'active' ? 'Subcontract band hoga: isme nayi entry nahi banegi. Sab rate aur history dikhti rahegi.' : 'Subcontract dobara chalu hoga.',
    confirm: t.status === 'active' ? 'Haan, band karo' : 'Haan, chalu karo', run: r => scApi.edit(t.id, { status: t.status === 'active' ? 'closed' : 'active', reason: r }) }),
  delete: t => ({ text: 'Subcontract delete hoga (History me sab rahega). Entry ya bill bana ho to delete nahi hoga; tab Band kariye.', confirm: 'Haan, delete karo', tone: 'rose', run: r => scApi.remove(t.id, r) }),
};

export const ThekaCard = ({ theka, money, manage, showWork, stage, canBill, onBill, onEdit, onAddLine, onRate, onChanged }) => {
  const [ask, setAsk] = useState(null);
  const [reprice, setReprice] = useState(false);
  const [history, setHistory] = useState(false);
  const box = ask && ASK[ask.kind](theka, ask);
  return (
    <div className={`space-y-3 rounded-xl border bg-white p-4 shadow-sm ${theka.status === 'active' ? 'border-slate-200' : 'border-slate-200 opacity-80'}`} data-testid={`sc-theka-${theka.id}`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="text-base font-black text-slate-900" data-testid={`sc-theka-party-${theka.id}`}>{stage ? <span data-testid={`sc-stage-work-${theka.id}`}>{theka.work_name}</span> : theka.party_name}{!stage && showWork && <span className="font-semibold text-slate-500"> · {theka.site_name ? `${theka.site_name} · ` : ''}{theka.work_name}</span>}
            {!stage && theka.deal_name && <span className="ml-2 rounded-full bg-amber-100 px-2 py-0.5 align-middle text-[11px] font-bold text-amber-800" data-testid={`sc-theka-deal-${theka.id}`}>Deal: {theka.deal_name}</span>}</p>
          <p className="text-xs text-slate-500">{theka.start_date ? `${formatDate(theka.start_date)} se` : 'Shuruaat ki tareekh nahi'} · Plan se zyada naap: {OVER_LABEL[theka.over_plan_used]}{theka.over_plan ? '' : ' (Work ka niyam)'}{theka.note ? ` · ${theka.note}` : ''}</p>
        </div>
        <Chip on={theka.status === 'active' && !theka.deal_closed} testId={`sc-theka-status-${theka.id}`} />
      </div>
      {money && theka.worth?.by_plan > 0 && <Worth theka={theka} />}
      {money && theka.fixed && <Fixed theka={theka} />}
      <ThekaProgress theka={theka} />
      {money && <ThekaBills theka={theka} canBill={canBill} onBill={onBill} onChanged={onChanged} />}
      <div>{theka.lines.length ? theka.lines.map(l => <LineRow key={l.id} theka={theka} line={l} manage={manage} onRate={line => onRate(theka, line)} onAsk={setAsk} />)
        : <p className="text-xs text-slate-500" data-testid={`sc-no-lines-${theka.id}`}>Koi Kaam / Haazri rate nahi: is subcontract ki haazri aur kaam sirf record (₹0) rahenge.</p>}</div>
      {box && <ReasonBox {...box} testId={`sc-ask-${theka.id}`} onClose={() => setAsk(null)} onDone={() => { setAsk(null); onChanged(); }} />}
      <div className="flex flex-wrap gap-2">
        {manage && <>
          <Button size="sm" variant="outline" onClick={() => onAddLine(theka)} data-testid={`sc-theka-add-line-${theka.id}`}><Plus className="mr-1 h-3.5 w-3.5" />Rate jodo</Button>
          <Button size="sm" variant="outline" onClick={() => onEdit(theka)} data-testid={`sc-theka-edit-${theka.id}`}><Pencil className="mr-1 h-3.5 w-3.5" />Badlo</Button>
          {theka.lines.length > 0 && <Button size="sm" variant="outline" onClick={() => setReprice(true)} data-testid={`sc-theka-reprice-${theka.id}`}>Rate dobara lagao</Button>}
          <Button size="sm" variant="outline" onClick={() => setAsk({ kind: 'status' })} data-testid={`sc-theka-toggle-${theka.id}`}>{theka.status === 'active' ? 'Band' : 'Chalu'}</Button>
          <Button size="sm" variant="outline" className="text-rose-700" onClick={() => setAsk({ kind: 'delete' })} data-testid={`sc-theka-delete-${theka.id}`}>Delete</Button>
        </>}
        {money && <ThekaPdfButton theka={theka} />}
        {money && <Button size="sm" variant="ghost" onClick={() => setHistory(h => !h)} data-testid={`sc-theka-history-${theka.id}`}><History className="mr-1 h-3.5 w-3.5" />History</Button>}
      </div>
      {history && <ThekaHistory theka={theka} />}
      {reprice && <RepriceDialog theka={theka} onClose={() => setReprice(false)} onDone={() => { setReprice(false); onChanged(); }} />}
    </div>
  );
};
