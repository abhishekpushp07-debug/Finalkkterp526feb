import React, { useEffect, useState } from 'react';
import { ChevronDown, Loader2, Trophy } from 'lucide-react';
import axios from '../../services/managedAxios';
import { duration } from './trackingFormat';
import { Tile } from './TrackingParts';

const TONES = {
  green: 'bg-emerald-100 text-emerald-800', teal: 'bg-teal-100 text-teal-800', amber: 'bg-amber-100 text-amber-900',
  red: 'bg-red-100 text-red-800', slate: 'bg-slate-100 text-slate-600',
};
const RING = { green: 'text-emerald-600', teal: 'text-teal-600', amber: 'text-amber-600', red: 'text-red-600', slate: 'text-slate-400' };
const pad = n => String(n).padStart(2, '0');
const thisMonth = () => { const d = new Date(); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}`; };

const Part = ({ rule, value }) => {
  const penalty = rule.max < 0;
  const shown = value == null ? '—' : penalty ? value : `${value} / ${rule.max}`;
  return (
    <div title={rule.how}>
      <div className="flex items-baseline justify-between gap-2 text-xs">
        <span className="font-semibold text-slate-600">{rule.label}</span>
        <span className={`font-black tabular-nums ${penalty && value < 0 ? 'text-red-700' : 'text-slate-900'}`}>{shown}</span>
      </div>
      {!penalty && <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-100"><div className="h-full rounded-full bg-teal-600" style={{ width: `${value == null ? 0 : Math.min(100, (value / rule.max) * 100)}%` }} /></div>}
    </div>
  );
};

const ScoreCard = ({ person, rank, rules, mine }) => {
  const [open, setOpen] = useState(false);
  const f = person.facts;
  return (
    <div className={`overflow-hidden rounded-2xl border bg-white ${mine ? 'border-teal-400' : 'border-slate-200'}`} data-testid={`score-card-${person.user_id}`}>
      <button type="button" aria-expanded={open} onClick={() => setOpen(o => !o)} data-testid={`score-toggle-${person.user_id}`} className="flex w-full items-center gap-4 px-5 py-4 text-left">
        <span className="w-7 shrink-0 text-center text-sm font-black tabular-nums text-slate-400">{person.score == null ? '—' : rank}</span>
        <div className="min-w-0 flex-1">
          <p className="truncate font-bold text-slate-900">{person.name}{mine && <span className="ml-2 rounded-full bg-teal-100 px-2 py-0.5 text-[10px] font-bold text-teal-800">Aap</span>}</p>
          <p className="truncate text-xs text-slate-500">{person.designation || 'Employee'} · Haziri {f.present_days}/{f.working_days} din · Avg {duration(f.avg_seconds)}</p>
        </div>
        {person.grade && <span className={`hidden rounded-full px-3 py-1 text-xs font-bold sm:inline ${TONES[person.tone]}`} data-testid={`score-grade-${person.user_id}`}>{person.grade}</span>}
        <p className={`text-3xl font-black tabular-nums ${RING[person.tone]}`} data-testid={`score-value-${person.user_id}`}>{person.score ?? '—'}<span className="text-sm font-bold text-slate-400">/100</span></p>
        <ChevronDown className={`h-5 w-5 shrink-0 text-slate-400 transition-transform ${open ? 'rotate-180' : ''}`} />
      </button>
      {open && (
        <div className="space-y-3 border-t border-slate-100 bg-slate-50/60 px-5 py-4" data-testid={`score-detail-${person.user_id}`}>
          {person.note && <p className="text-xs font-semibold text-amber-800">{person.note}</p>}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">{rules.map(rule => <Part key={rule.key} rule={rule} value={person.parts[rule.key]} />)}</div>
          <p className="text-xs text-slate-600">Entries {f.entries_made + f.entries_changed} · Checks {f.checks} · Galti mili {f.errors_found}, sudhari {f.errors_fixed} · Laal din {f.short_days + f.absent_days} · Checked entry badli {f.checked_changes} baar</p>
        </div>
      )}
    </div>
  );
};

// Mahine ka score: har employee ka ek number (100 me se). Owner rule: sabko sabka score dikhta hai.
export const ScoreBoard = () => {
  const [month, setMonth] = useState(thisMonth);
  const [state, setState] = useState({ data: null, loading: true, error: null });
  useEffect(() => {
    if (!/^\d{4}-\d{2}$/.test(month)) return undefined;
    let live = true;
    setState(s => ({ ...s, loading: true, error: null }));
    axios.get('/api/employee-tracking/score', { params: { month } })
      .then(res => live && setState({ data: res.data, loading: false, error: null }))
      .catch(err => live && setState({ data: null, loading: false, error: err.response?.data?.detail || 'Score load nahi hua' }));
    return () => { live = false; };
  }, [month]);
  const { data, loading, error } = state;
  return (
    <div className="space-y-5" data-testid="score-board">
      <section className="flex flex-wrap items-end justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4">
        <label className="text-sm font-semibold text-slate-700">Mahina
          <input type="month" value={month} max={thisMonth()} onChange={e => setMonth(e.target.value)} data-testid="score-month" className="mt-1 block h-10 rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-800" />
        </label>
        <p className="flex items-center gap-2 text-sm text-slate-600"><Trophy className="h-4 w-4 text-amber-500" />Sabko sabka score dikhta hai. Score sirf tracker aur Checking ke record se banta hai.</p>
      </section>
      {loading && <div className="flex items-center gap-2 py-6 text-sm text-slate-500" data-testid="score-loading"><Loader2 className="h-4 w-4 animate-spin" />Score ban raha hai…</div>}
      {error && <p className="rounded-xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-800" data-testid="score-error">{String(error)}</p>}
      {data && !loading && (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-3">
            <Tile label="Team ka average" value={data.average ?? '—'} sub="100 me se" tone="sky" testId="score-average" />
            <Tile label="Employees" value={data.employees.length} testId="score-count" />
            <Tile label="Kamzor (50 se kam)" value={data.employees.filter(e => e.score != null && e.score < 50).length} tone={data.employees.some(e => e.score != null && e.score < 50) ? 'red' : 'green'} testId="score-weak" />
          </div>
          <details className="rounded-2xl border border-slate-200 bg-white px-5 py-3 text-sm" data-testid="score-rule">
            <summary className="cursor-pointer font-bold text-slate-900">Score kaise banta hai (100 number)</summary>
            <ul className="mt-3 space-y-1.5 text-slate-600">{data.rule.map(r => <li key={r.key}><b className="text-slate-900">{r.label} ({r.max > 0 ? r.max : r.max}):</b> {r.how}</li>)}</ul>
          </details>
          <div className="space-y-3" data-testid="score-list">
            {!data.employees.length && <p className="rounded-xl border border-dashed border-slate-300 bg-white px-4 py-8 text-center text-sm text-slate-600" data-testid="score-empty">Is company me abhi koi employee nahi hai.</p>}
            {data.employees.map((person, i) => <ScoreCard key={person.user_id} person={person} rank={i + 1} rules={data.rule} mine={person.user_id === data.me} />)}
          </div>
        </>
      )}
    </div>
  );
};
