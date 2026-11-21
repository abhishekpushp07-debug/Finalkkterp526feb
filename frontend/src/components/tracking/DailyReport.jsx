import React, { useEffect, useState } from 'react';
import axios from '../../services/managedAxios';
import { ScopedControl } from '../access/ScopedControl';
import { clock, dayLabel, duration, isoDay, lastWorkingDay, screenName } from './trackingFormat';
import { ExportButtons } from '../reports/rangeExportKit';
import { exportDaily } from './trackingExport';
import { ActivityList } from './ActivityList';

const LOCAL = { action: 'local' };
const MODES = [['day', 'Din'], ['week', 'Hafta'], ['month', 'Mahina']];
const shift = (day, by) => { const d = new Date(`${day}T00:00:00`); d.setDate(d.getDate() + by); return isoDay(d); };

const SectionBars = ({ sections, total, screens, testId }) => {
  const [open, setOpen] = useState(null);
  if (!sections.length) return <p className="text-xs text-slate-500">Is din koi kaam ka samay darj nahi</p>;
  return (
    <div className="space-y-1.5" data-testid={testId}>
      {sections.map(s => (
        <div key={s.section}>
          <ScopedControl as="button" policy={LOCAL} type="button" onClick={() => setOpen(open === s.section ? null : s.section)} className="block w-full text-left" data-testid={`${testId}-${s.section}`}>
            <span className="flex items-baseline justify-between gap-3 text-xs"><span className="font-semibold text-slate-800">{s.section}</span><span className="shrink-0 font-bold text-slate-900">{s.minutes} min</span></span>
            <span className="mt-0.5 block h-2 overflow-hidden rounded-full bg-slate-100"><span className="block h-full rounded-full bg-emerald-600" style={{ width: `${Math.max(2, Math.round((s.seconds / (total || 1)) * 100))}%` }} /></span>
          </ScopedControl>
          {open === s.section && screens && (
            <ul className="mt-1 space-y-0.5 rounded-lg bg-slate-50 px-3 py-2 text-[11px] text-slate-700">
              {screens.filter(x => x.section === s.section).map(x => <li key={x.screen} className="flex justify-between gap-3"><span className="min-w-0 truncate">{screenName(x.screen)}</span><span className="shrink-0 font-semibold">{duration(x.seconds)}</span></li>)}
            </ul>
          )}
        </div>
      ))}
    </div>
  );
};

const DayActivity = ({ userId, day }) => {
  const [open, setOpen] = useState(false);
  return (
    <div className="mt-3 border-t border-slate-100 pt-3">
      <ScopedControl as="button" policy={LOCAL} type="button" onClick={() => setOpen(o => !o)} data-testid={`daily-show-activity-${userId}`}
        className="rounded-full border border-amber-300 px-3 py-1 text-xs font-semibold text-amber-800 transition-colors hover:bg-amber-50">{open ? 'Band kijiye' : 'Kya edit kiya / photos dekhiye'}</ScopedControl>
      {open && <div className="mt-3"><ActivityList userId={userId} day={day} stacked /></div>}
    </div>
  );
};

// Roz ki report: per employee first seen, last seen, total, minutes per main section, checks; under 7 hours is red.
export const DailyReport = () => {
  const [mode, setMode] = useState('day');
  const [day, setDay] = useState(() => lastWorkingDay());
  const [state, setState] = useState({ rows: [], loading: true, error: null, note: '' });
  useEffect(() => {
    let live = true;
    setState(s => ({ ...s, loading: true, error: null }));
    const from = mode === 'week' ? shift(day, -6) : mode === 'month' ? shift(day, -29) : day;
    const call = mode === 'day' ? axios.get('/api/employee-tracking/daily', { params: { day } }) : axios.get('/api/employee-tracking/summary', { params: { date_from: from, date_to: day } });
    call.then(({ data }) => {
      if (!live) return;
      const rows = mode === 'day' ? data.employees.map(e => ({ ...e, total: e.seconds }))
        : data.employees.map(e => ({ ...e, total: e.total_seconds, alert: e.alert_days > 0 }));
      setState({ rows, loading: false, error: null, note: mode === 'day' ? (data.live ? 'Aaj ka din: abhi chal raha hai' : `Raat ko bani report · ${dayLabel(day)}`) : `${dayLabel(from)} se ${dayLabel(day)} tak ka jod` });
    }).catch(err => live && setState({ rows: [], loading: false, error: err.response?.data?.detail || 'Report load nahi hui', note: '' }));
    return () => { live = false; };
  }, [mode, day]);
  return (
    <div className="space-y-4" data-testid="tracking-daily-view">
      <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4">
        <div className="inline-flex overflow-hidden rounded-full border border-slate-300" role="group">
          {MODES.map(([key, label]) => <ScopedControl as="button" policy={LOCAL} type="button" key={key} aria-pressed={mode === key} onClick={() => setMode(key)} data-testid={`daily-mode-${key}`}
            className={`px-4 py-1.5 text-sm font-bold transition-colors duration-150 ${mode === key ? 'bg-slate-900 text-white' : 'bg-white text-slate-600 hover:bg-slate-50'}`}>{label}</ScopedControl>)}
        </div>
        <ScopedControl as="input" policy={LOCAL} type="date" value={day} max={isoDay(new Date())} onChange={e => e.target.value && setDay(e.target.value)} data-testid="daily-date" className="h-9 rounded-lg border border-slate-300 px-3 text-sm" />
        <p className="text-sm text-slate-600" data-testid="daily-note">{state.note}</p>
        <div className="ml-auto"><ExportButtons testId="daily-export" disabled={state.loading || !state.rows.length} onExport={format => exportDaily(format, state.rows, state.note, `${mode}_${day}`)} /></div>
      </div>
      {state.error && <p className="rounded-xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-700" data-testid="daily-error">{String(state.error)}</p>}
      {state.loading ? <p className="px-2 text-sm text-slate-500">Load ho raha hai...</p> : !state.rows.length && !state.error ? <p className="rounded-xl border border-dashed border-slate-300 bg-white px-4 py-8 text-center text-sm text-slate-600" data-testid="daily-empty">Is din ke liye koi employee report nahi</p> : (
        <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
          {state.rows.map(e => (
            <article key={e.user_id} className={`rounded-2xl border bg-white p-4 ${e.alert ? 'border-red-300' : 'border-slate-200'}`} data-testid={`daily-card-${e.user_id}`}>
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="min-w-0"><p className="truncate text-base font-black text-slate-900">{e.name}</p><p className="text-xs text-slate-500">{e.designation || e.phone}</p></div>
                <p className={`text-xl font-black ${e.alert ? 'text-red-700' : 'text-slate-900'}`} data-testid={`daily-total-${e.user_id}`}>{duration(e.total)}</p>
              </div>
              {mode === 'day' && <p className="mt-1 text-xs text-slate-600">Pehli baar {clock(e.first_seen)} · Aakhri baar {clock(e.last_seen)} · {e.checks} entries check ki</p>}
              {mode !== 'day' && <p className="mt-1 text-xs text-slate-600">{e.present_days} din aaye · {e.alert_days} din laal · {e.checks} entries check ki</p>}
              <p className="mt-0.5 text-xs text-slate-600" data-testid={`daily-activity-counts-${e.user_id}`}>{e.edits ?? 0} entries banayi/badli · {e.photos ?? 0} photo lagayi/hatayi</p>
              {e.alert && <p className="mt-1 text-xs font-bold text-red-700" data-testid={`daily-alert-${e.user_id}`}>{mode === 'day' ? '7 ghante se kam' : `${e.alert_days} din 7 ghante se kam`}</p>}
              <div className="mt-3"><SectionBars sections={e.sections || []} total={e.total} screens={mode === 'day' ? e.screens : null} testId={`daily-sections-${e.user_id}`} /></div>
              {mode === 'day' && (e.edits > 0 || e.photos > 0) && <DayActivity userId={e.user_id} day={day} />}
            </article>
          ))}
        </div>
      )}
    </div>
  );
};
