import React from 'react';
import { Plus } from 'lucide-react';
import { Button } from '../../ui/button';
import { OVER_LABEL } from './scKit';
import { ThekaCard } from './ThekaCard';

const qty = n => Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 4 });

// One site work and its thekas (contractor-wise). Many contractors can work on one work.
export const WorkBlock = ({ work, thekas, money, manage, onNew, cardProps }) => (
  <section className="rounded-2xl border border-slate-200 bg-white/70 p-4 backdrop-blur-sm" data-testid={`sc-work-${work.id}`}>
    <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
      <div className="min-w-0">
        <h3 className="text-lg font-black text-slate-900" data-testid={`sc-work-name-${work.id}`}>{work.name}
          {work.status !== 'active' && <span className="ml-2 rounded-full bg-slate-200 px-2 py-0.5 align-middle text-[11px] font-bold text-slate-600">Band</span>}</h3>
        <p className="text-xs text-slate-500">{work.planned_qty ? `Plan ${qty(work.planned_qty)} ${work.unit_symbol || ''} · ` : ''}Plan se zyada naap: {OVER_LABEL[work.over_plan] || OVER_LABEL.warn} · {thekas.length} subcontract</p>
      </div>
      {manage && work.status === 'active' && <Button size="sm" onClick={() => onNew(work)} className="bg-amber-600 text-white hover:bg-amber-700" data-testid={`sc-work-add-theka-${work.id}`}><Plus className="mr-1 h-3.5 w-3.5" />Subcontract jodo</Button>}
    </div>
    {thekas.length ? <div className="grid gap-3 xl:grid-cols-2">{thekas.map(t => <ThekaCard key={t.id} theka={t} money={money} manage={manage} {...cardProps} />)}</div>
      : <p className="rounded-xl border border-dashed border-slate-300 px-3 py-4 text-center text-xs text-slate-500" data-testid={`sc-work-empty-${work.id}`}>Is Work par abhi koi subcontract nahi.</p>}
  </section>
);
