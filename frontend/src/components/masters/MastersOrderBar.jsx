import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Check, ChevronRight, Lock } from 'lucide-react';
import axios from '../../services/managedAxios';
import { ScopedControl } from '../access/ScopedControl';
import { MASTERS_CHANGED } from './ItemIdentity';

const LOCAL = { action: 'local' };
// Owner ka kram: pehle Units, phir Item Categories (units par tick), phir Items (category ke andar), phir Parties (item categories ke saath).
const STEPS = [
  { key: 'units', label: 'Units', to: '/settings/masters?tab=units', needs: null, todo: 'Yahan se shuru kijiye' },
  { key: 'item_categories', label: 'Item Categories', to: '/settings/masters?tab=item-categories', needs: 'units', todo: 'Ab category banaiye, units par tick ke saath' },
  { key: 'items', label: 'Items', to: '/settings/items', needs: 'item_categories', todo: 'Ab category ke andar items banaiye' },
  { key: 'parties', label: 'Parties', to: '/settings/parties', needs: null, todo: 'Ab party banaiye, item categories ke saath' },
];
const TONE = {
  done: 'border-emerald-200 bg-emerald-50 text-emerald-900', next: 'border-amber-400 bg-amber-50 text-amber-900',
  locked: 'border-slate-200 bg-slate-100 text-slate-500', open: 'border-slate-200 bg-white text-slate-700',
};
const BADGE = { done: 'bg-emerald-600 text-white', next: 'bg-amber-500 text-white', locked: 'bg-slate-300 text-slate-600', open: 'bg-slate-200 text-slate-700' };

const stateOf = (step, counts, next) => {
  if (step.needs && !counts[step.needs]) return 'locked';
  if (counts[step.key] > 0) return 'done';
  return next === step.key ? 'next' : 'open';
};

const Step = ({ step, index, state, count, needsLabel, current }) => (
  <ScopedControl as={Link} policy={LOCAL} to={step.to} data-testid={`masters-order-step-${step.key}`} data-state={state} aria-current={current ? 'step' : undefined}
    className={`flex min-w-0 items-center gap-2.5 rounded-xl border px-3 py-2 transition-colors duration-150 hover:border-slate-400 ${TONE[state]} ${current ? 'ring-2 ring-slate-900/70 ring-offset-1' : ''}`}>
    <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-black ${BADGE[state]}`}>
      {state === 'done' ? <Check className="h-4 w-4" /> : state === 'locked' ? <Lock className="h-3.5 w-3.5" /> : index + 1}
    </span>
    <span className="min-w-0">
      <span className="flex flex-wrap items-baseline gap-x-1.5"><span className="text-sm font-black leading-tight">{step.label}</span><span className="text-xs font-bold tabular-nums" data-testid={`masters-order-count-${step.key}`}>{count}</span></span>
      <span className="block truncate text-[11px] font-semibold">{state === 'locked' ? `Pehle ${needsLabel} banaiye` : state === 'next' ? step.todo : state === 'done' ? 'Ban chuka' : 'Abhi khaali'}</span>
    </span>
  </ScopedControl>
);

// Masters ka kram ek nazar me: har step ki ginti, kaun-sa ab banana hai, aur kaun-sa pichhle ke bina band hai.
export const MastersOrderBar = ({ current }) => {
  const [data, setData] = useState(null);
  useEffect(() => {
    let live = true;
    const load = () => axios.get('/api/masters/order-status').then(res => live && setData(res.data)).catch(() => {});
    load();
    window.addEventListener(MASTERS_CHANGED, load);
    return () => { live = false; window.removeEventListener(MASTERS_CHANGED, load); };
  }, []);
  if (!data) return null;
  const counts = Object.fromEntries(data.steps.map(s => [s.key, s.count]));
  return (
    <nav aria-label="Masters ka kram" data-testid="masters-order-bar" data-next={data.next || 'complete'} className="rounded-2xl border border-slate-200 bg-white/90 p-3 shadow-sm">
      <p className="mb-2 px-1 text-[11px] font-black uppercase tracking-wider text-slate-500">Masters ka kram <span className="font-semibold normal-case tracking-normal text-slate-400">· isi kram me banaiye, har form me wahi ek list dikhegi</span></p>
      <div className="grid grid-cols-[repeat(2,minmax(0,1fr))] items-stretch gap-2 lg:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)_auto_minmax(0,1fr)_auto_minmax(0,1fr)]">
        {STEPS.map((step, index) => (
          <React.Fragment key={step.key}>
            {index > 0 && <ChevronRight className="hidden h-4 w-4 self-center text-slate-300 lg:block" />}
            <Step step={step} index={index} state={stateOf(step, counts, data.next)} count={counts[step.key] ?? 0} current={current === step.key}
              needsLabel={STEPS.find(s => s.key === step.needs)?.label} />
          </React.Fragment>
        ))}
      </div>
    </nav>
  );
};
