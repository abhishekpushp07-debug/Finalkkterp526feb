import React, { useEffect, useMemo, useState } from 'react';
import { Search } from 'lucide-react';
import axios from '../../services/managedAxios';
import { ScopedControl } from '../access/ScopedControl';
import { dayLabel, duration, isoDay, lastWorkingDay, timelineOf } from './trackingFormat';
import { ExportButtons } from '../reports/rangeExportKit';
import { exportDaily } from './trackingExport';
import { Tile } from './TrackingParts';
import { EmployeeReportCard } from './DailyParts';

const LOCAL = { action: 'local' };
const MODES = [['day', 'Din'], ['week', 'Hafta'], ['month', 'Mahina']];
const SORTS = [['default', 'Laal pehle'], ['time', 'Kam samay pehle'], ['break', 'Zyada break pehle'], ['idle', 'Zyada inactive pehle'], ['errors', 'Zyada galtiyan pehle'], ['entries', 'Kam entries pehle'], ['name', 'Naam se']];
const ORDER = {
  time: (a, b) => a.total - b.total, idle: (a, b) => (b.idle_seconds || 0) - (a.idle_seconds || 0), break: (a, b) => (b.break_seconds || 0) - (a.break_seconds || 0),
  errors: (a, b) => (b.errors_found || 0) - (a.errors_found || 0), entries: (a, b) => (a.entries_made || 0) - (b.entries_made || 0),
  name: (a, b) => a.name.localeCompare(b.name),
};
const shift = (day, by) => { const d = new Date(`${day}T00:00:00`); d.setDate(d.getDate() + by); return isoDay(d); };
const sum = (rows, key) => rows.reduce((n, r) => n + (r[key] || 0), 0);

const TeamTiles = ({ rows, live }) => {
  const idleNow = rows.filter(r => r.idle_now_seconds > 0).length;
  const alerts = rows.filter(r => r.alert).length;
  const onBreak = rows.filter(r => r.on_break_now).length;
  return (
    <div className="grid grid-cols-[repeat(2,minmax(0,1fr))] gap-3 md:grid-cols-[repeat(3,minmax(0,1fr))] xl:grid-cols-[repeat(6,minmax(0,1fr))]" data-testid="daily-tiles">
      <Tile label="Employees" value={rows.length} sub={`${alerts} laal (7 ghante se kam)`} tone={alerts ? 'red' : 'green'} testId="daily-tile-employees" />
      <Tile label="Kul kaam ka samay" value={duration(sum(rows, 'total'))} sub="Sab employees ka jod" testId="daily-tile-time" />
      <Tile label="Entries banayi" value={sum(rows, 'entries_made')} sub={`${sum(rows, 'entries_changed')} entries badli`} tone="sky" testId="daily-tile-entries" />
      <Tile label="Galtiyan pakdi" value={sum(rows, 'errors_found')} sub={`${sum(rows, 'errors_fixed')} theek ki`} tone={sum(rows, 'errors_found') ? 'red' : 'green'} testId="daily-tile-errors" />
      <Tile label="Inactive (3 min+)" value={`${sum(rows, 'idle_count')} baar`} sub={live ? `${duration(sum(rows, 'idle_seconds'))} · abhi ${idleNow} inactive` : `Kul ${duration(sum(rows, 'idle_seconds'))}`} tone={sum(rows, 'idle_count') ? 'red' : 'green'} testId="daily-tile-idle" />
      <Tile label="Break (5 min+)" value={`${sum(rows, 'break_count')} baar`} sub={live ? `${duration(sum(rows, 'break_seconds'))} · abhi ${onBreak} break par` : `Kul ${duration(sum(rows, 'break_seconds'))}`} tone={sum(rows, 'break_count') ? 'red' : 'green'} testId="daily-tile-break" />
    </div>
  );
};

// Roz ki report: per employee time, sections, entry counts and sites, checking mistakes and pending, inactive spells and every break (5 min+). Under 7 hours is red.
export const DailyReport = () => {
  const [mode, setMode] = useState('day');
  const [day, setDay] = useState(() => lastWorkingDay());
  const [search, setSearch] = useState('');
  const [sort, setSort] = useState('default');
  const [state, setState] = useState({ rows: [], loading: true, error: null, note: '', live: false });
  useEffect(() => {
    let live = true;
    setState(s => ({ ...s, loading: true, error: null }));
    const from = mode === 'week' ? shift(day, -6) : mode === 'month' ? shift(day, -29) : day;
    const call = mode === 'day' ? axios.get('/api/employee-tracking/daily', { params: { day } }) : axios.get('/api/employee-tracking/summary', { params: { date_from: from, date_to: day } });
    call.then(({ data }) => {
      if (!live) return;
      const rows = mode === 'day' ? data.employees.map(e => ({ ...e, total: e.seconds, ...timelineOf(e.spans) }))
        : data.employees.map(e => ({ ...e, total: e.total_seconds, alert: e.alert_days > 0 }));
      setState({ rows, loading: false, error: null, live: mode === 'day' && Boolean(data.live), note: mode === 'day' ? (data.live ? 'Aaj ka din: abhi chal raha hai' : `Raat ko bani report · ${dayLabel(day)}`) : `${dayLabel(from)} se ${dayLabel(day)} tak ka jod` });
    }).catch(err => live && setState({ rows: [], loading: false, error: err.response?.data?.detail || 'Report load nahi hui', note: '', live: false }));
    return () => { live = false; };
  }, [mode, day]);
  const shown = useMemo(() => {
    const found = state.rows.filter(e => `${e.name} ${e.designation} ${e.phone}`.toLowerCase().includes(search.trim().toLowerCase()));
    return ORDER[sort] ? [...found].sort(ORDER[sort]) : found;
  }, [state.rows, search, sort]);
  return (
    <div className="space-y-4" data-testid="tracking-daily-view">
      <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4">
        <div className="inline-flex overflow-hidden rounded-full border border-slate-300" role="group">
          {MODES.map(([key, label]) => <ScopedControl as="button" policy={LOCAL} type="button" key={key} aria-pressed={mode === key} onClick={() => setMode(key)} data-testid={`daily-mode-${key}`}
            className={`px-4 py-1.5 text-sm font-bold transition-colors duration-150 ${mode === key ? 'bg-slate-900 text-white' : 'bg-white text-slate-600 hover:bg-slate-50'}`}>{label}</ScopedControl>)}
        </div>
        <ScopedControl as="input" policy={LOCAL} type="date" value={day} max={isoDay(new Date())} onChange={e => e.target.value && setDay(e.target.value)} data-testid="daily-date" className="h-9 rounded-lg border border-slate-300 px-3 text-sm" />
        <p className="text-sm text-slate-600" data-testid="daily-note">{state.note}</p>
        <div className="ml-auto"><ExportButtons testId="daily-export" disabled={state.loading || !shown.length} onExport={format => exportDaily(format, shown, state.note, `${mode}_${day}`)} /></div>
      </div>
      {state.error && <p className="rounded-xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-700" data-testid="daily-error">{String(state.error)}</p>}
      {state.loading ? <p className="px-2 text-sm text-slate-500">Load ho raha hai...</p> : !state.rows.length && !state.error ? <p className="rounded-xl border border-dashed border-slate-300 bg-white px-4 py-8 text-center text-sm text-slate-600" data-testid="daily-empty">Is din ke liye koi employee report nahi</p> : !state.error && (
        <>
          <TeamTiles rows={state.rows} live={state.live} />
          <div className="flex flex-wrap items-center gap-3">
            <label className="relative min-w-[200px] flex-1 md:max-w-sm">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <ScopedControl as="input" policy={LOCAL} value={search} onChange={e => setSearch(e.target.value)} placeholder="Employee dhoondhiye..." data-testid="daily-search" className="h-10 w-full rounded-full border border-slate-300 bg-white pl-9 pr-4 text-sm" />
            </label>
            <label className="flex items-center gap-2 text-sm font-semibold text-slate-600">Kram
              <ScopedControl as="select" policy={LOCAL} value={sort} onChange={e => setSort(e.target.value)} data-testid="daily-sort" className="h-10 rounded-full border border-slate-300 bg-white px-3 text-sm text-slate-800">
                {SORTS.map(([key, label]) => <option key={key} value={key}>{label}</option>)}
              </ScopedControl>
            </label>
            <p className="text-xs text-slate-500">Card par tap kijiye: samay, section, entries ki ginti aur site, checking me pending / galtiyan, aur har break ka samay.</p>
          </div>
          <div className="space-y-3" data-testid="daily-list">
            {!shown.length && <p className="rounded-xl border border-dashed border-slate-300 bg-white px-4 py-8 text-center text-sm text-slate-600" data-testid="daily-no-match">Koi employee nahi mila.</p>}
            {shown.map(e => <EmployeeReportCard key={e.user_id} e={e} mode={mode} />)}
          </div>
        </>
      )}
    </div>
  );
};
