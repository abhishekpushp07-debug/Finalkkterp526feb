import React from 'react';
import { AlertTriangle } from 'lucide-react';
import { formatDate } from '../../../services/api';

const qty = n => Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 4 });
const Tag = ({ work }) => <span className={`mr-1.5 rounded px-1 py-0.5 text-[10px] font-bold ${work ? 'bg-sky-100 text-sky-800' : 'bg-violet-100 text-violet-800'}`}>{work ? 'Kaam' : 'Haazri'}</span>;
const slug = text => String(text || '').toLowerCase().replace(/[^a-z0-9]+/g, '-');

// "Ab tak" on a theka card: kaam measured per service (with % of the work's plan when the unit matches), haazri din, entries.
// Read from the live entries every time; cancelled entries do not count.
export const ThekaProgress = ({ theka }) => {
  const p = theka.progress;
  if (!p) return null;
  const over = p.work.filter(w => w.over);
  return (
    <div className="space-y-1.5 rounded-lg border border-slate-200 bg-slate-50/70 px-3 py-2" data-testid={`sc-progress-${theka.id}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-[11px] font-extrabold uppercase tracking-wider text-slate-500">Ab tak</p>
        <p className="text-[11px] text-slate-500" data-testid={`sc-progress-entries-${theka.id}`}>{p.entries ? `${p.entries} entry · aakhri ${formatDate(p.last_date)}` : 'Abhi koi entry nahi'}</p>
      </div>
      {p.wp && <div className="text-xs" data-testid={`sc-progress-wp-${theka.id}`}>
        <div className="flex flex-wrap justify-between gap-2"><span className="font-semibold text-sky-800">Work Programme · {p.wp.stage_name}</span>
          <span className="tabular-nums font-bold text-sky-900">{p.wp.achieved_pct}% hua</span></div>
        <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-sky-100"><div className="h-full rounded-full bg-sky-500 transition-[width] duration-500" style={{ width: `${Math.min(p.wp.achieved_pct, 100)}%` }} /></div>
      </div>}
      {over.length > 0 && <p className="flex items-center gap-1.5 rounded-md bg-rose-100 px-2 py-1 text-xs font-bold text-rose-800" data-testid={`sc-over-${theka.id}`}>
        <AlertTriangle className="h-3.5 w-3.5 shrink-0" />Plan se zyada: {over.map(w => `${w.item_name} ${w.plan_pct}%`).join(', ')}</p>}
      {p.work.map(w => (
        <div key={`${w.item_id}-${w.unit}`} className="text-xs" data-testid={`sc-progress-work-${theka.id}-${w.item_id}${p.work.filter(x => x.item_id === w.item_id).length > 1 ? `-${slug(w.unit)}` : ''}`}>
          <div className="flex flex-wrap justify-between gap-2">
            <span className="font-semibold text-slate-800"><Tag work />{w.item_name}</span>
            <span className="tabular-nums text-slate-700">{qty(w.quantity)} {w.unit}{w.plan_pct != null && <b className={w.over ? 'text-rose-700' : 'text-slate-900'}> · {w.plan_pct}% plan</b>}</span>
          </div>
          {w.plan_pct != null && <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-200"><div className={`h-full rounded-full transition-[width] duration-500 ${w.over ? 'bg-rose-500' : 'bg-emerald-500'}`} style={{ width: `${Math.min(w.plan_pct, 100)}%` }} /></div>}
        </div>
      ))}
      {p.attendance.map(a => (
        <div key={a.item_id} className="flex flex-wrap justify-between gap-2 text-xs" data-testid={`sc-progress-att-${theka.id}-${a.item_id}`}>
          <span className="font-semibold text-slate-800"><Tag />{a.item_name}</span>
          <span className="tabular-nums text-slate-700">{qty(a.days)} din{a.overtime ? ` · ${qty(a.overtime)} overtime` : ''}</span>
        </div>
      ))}
    </div>
  );
};
