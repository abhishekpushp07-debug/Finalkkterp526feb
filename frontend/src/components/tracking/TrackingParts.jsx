import React, { useEffect, useState } from 'react';
import { ChevronDown, ClipboardCheck, Coffee, Loader2, MonitorSmartphone, PencilLine } from 'lucide-react';
import axios from '../../services/managedAxios';
import { duration, clock, dayLabel, TRACK_PRESETS, presetDays, STATUS, screenName, timelineOf } from './trackingFormat';
import { ActivityList } from './ActivityList';
import { BreakList } from './DailyParts';

const TARGET = 7 * 3600;
const MODULES = { challan: 'Challan', challans: 'Challan', bill: 'Bill', bills: 'Bill', payment: 'Payment', payments: 'Payment', expense: 'Daily Kharch', expenses: 'Daily Kharch', roznamcha: 'Roznamcha', p2: 'P2', receipt: 'Govt Receipt', receipts: 'Govt Receipt' };
export const moduleName = key => MODULES[key] || (key || 'Other').replace(/[_-]/g, ' ');

// Latest request wins: a slow answer for old dates never replaces the new one.
export const useTrackingData = (url, from, to, skip = false) => {
  const [state, setState] = useState({ data: null, loading: !skip, error: null });
  useEffect(() => {
    if (skip || !from || !to || from > to) { setState({ data: null, loading: false, error: null }); return undefined; }
    let live = true;
    setState(s => ({ ...s, loading: true, error: null }));
    axios.get(url, { params: { date_from: from, date_to: to } })
      .then(res => live && setState({ data: res.data, loading: false, error: null }))
      .catch(err => live && setState({ data: null, loading: false, error: err.response?.data?.detail || 'Data load nahi hua' }));
    return () => { live = false; };
  }, [url, from, to, skip]);
  return state;
};

export const PeriodBar = ({ from, to, onChange, testId = 'tracking-period' }) => (
  <div className="flex flex-wrap items-end gap-3" data-testid={testId}>
    <div className="flex flex-wrap gap-2">
      {TRACK_PRESETS.map(preset => {
        const [start, end] = presetDays(preset);
        const on = start === from && end === to;
        return (
          <button key={preset.key} type="button" aria-pressed={on} data-testid={`${testId}-${preset.key}`} onClick={() => onChange(start, end)}
            className={`rounded-full border px-4 py-2 text-sm font-semibold transition-colors duration-150 ${on ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-300 bg-white text-slate-700 hover:border-slate-500'}`}>
            {preset.label}
          </button>
        );
      })}
    </div>
    <div className="flex flex-wrap items-center gap-2 text-sm font-medium text-slate-600">
      <span>From</span>
      <input type="date" value={from} onChange={e => onChange(e.target.value, to)} data-testid={`${testId}-from`} className="h-10 rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-800" />
      <span>To</span>
      <input type="date" value={to} onChange={e => onChange(from, e.target.value)} data-testid={`${testId}-to`} className="h-10 rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-800" />
    </div>
  </div>
);

export const Tile = ({ label, value, sub, tone = 'slate', testId }) => {
  const tones = { slate: 'border-slate-200 bg-white text-slate-900', red: 'border-red-200 bg-red-50 text-red-700', green: 'border-emerald-200 bg-emerald-50 text-emerald-700', sky: 'border-sky-200 bg-sky-50 text-sky-800' };
  return (
    <div className={`rounded-2xl border px-5 py-4 ${tones[tone]}`} data-testid={testId}>
      <p className="text-xs font-bold uppercase tracking-wider text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-black tabular-nums" data-testid={testId && `${testId}-value`}>{value}</p>
      {sub && <p className="mt-1 text-xs text-slate-500">{sub}</p>}
    </div>
  );
};

export const StatusChip = ({ status, testId }) => {
  const s = STATUS[status] || STATUS.ok;
  return <span data-testid={testId} className={`inline-flex items-center whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-bold ${s.chip}`}>{s.label}</span>;
};

export const TimeBar = ({ seconds, status }) => (
  <div className="relative h-2.5 w-full overflow-hidden rounded-full bg-slate-200/80" title={`${duration(seconds)} / 7h`}>
    <div className={`h-full rounded-full ${STATUS[status]?.bar || 'bg-slate-400'} transition-[width] duration-500`} style={{ width: `${Math.min(100, (seconds / TARGET) * 100)}%` }} />
  </div>
);

const ChecksList = ({ userId, day }) => {
  const [state, setState] = useState({ rows: null, loading: true });
  useEffect(() => {
    let live = true;
    axios.get('/api/employee-tracking/checks', { params: { user_id: userId, day } })
      .then(res => live && setState({ rows: res.data.checks || [], loading: false }))
      .catch(() => live && setState({ rows: [], loading: false }));
    return () => { live = false; };
  }, [userId, day]);
  if (state.loading) return <Loader2 className="h-4 w-4 animate-spin text-slate-400" />;
  if (!state.rows.length) return <p className="text-sm text-slate-500">Is din koi checking nahi.</p>;
  return (
    <div className="max-h-64 overflow-y-auto rounded-lg border border-slate-200 bg-white" data-testid={`tracking-checks-${userId}-${day}`}>
      {state.rows.map((row, i) => (
        <div key={`${row.entity_id}-${i}`} className="grid grid-cols-[5.5rem_minmax(0,1fr)_auto] gap-3 border-b border-slate-100 px-3 py-2 text-sm last:border-0">
          <span className="tabular-nums text-slate-500">{clock(row.at)}</span>
          <span className="min-w-0 truncate"><b className="text-slate-800">{moduleName(row.module)}</b> · {row.action || 'checked'}{row.comment ? ` · ${row.comment}` : ''}</span>
          <span className={`text-xs font-bold ${row.result === 'success' ? 'text-emerald-700' : 'text-amber-700'}`}>{row.seconds_spent ? duration(row.seconds_spent) : ''}</span>
        </div>
      ))}
    </div>
  );
};

// One day's breaks, read only when the day is opened (range views carry counts, not every stretch).
const DayBreaks = ({ day, userId }) => {
  const [state, setState] = useState(null);
  useEffect(() => {
    let live = true;
    axios.get('/api/employee-tracking/timeline', { params: { user_id: userId, day: day.date } })
      .then(res => live && setState({ ...day, ...res.data, ...timelineOf(res.data.spans) }))
      .catch(() => live && setState({ ...day, timeline: false }));
    return () => { live = false; };
  }, [userId, day]);
  if (!state) return <Loader2 className="h-4 w-4 animate-spin text-slate-400" />;
  return <BreakList day={state} testId={`tracking-breaks-${day.date}`} />;
};

const ActivitySection = ({ day, userId }) => {
  const [show, setShow] = useState(false);
  const any = (day.edits || 0) + (day.photos || 0) > 0;
  return (
    <div className="md:col-span-2" data-testid={`tracking-activity-section-${day.date}`}>
      {show ? <ActivityList userId={userId} day={day.date} /> : <>
        <p className="mb-2 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-500"><PencilLine className="h-4 w-4" />Kya edit kiya ({day.edits ?? 0}) · Photos ({day.photos ?? 0})</p>
        {any ? <button type="button" onClick={() => setShow(true)} data-testid={`tracking-show-activity-${day.date}`} className="rounded-full border border-amber-300 px-4 py-1.5 text-sm font-semibold text-amber-800 transition-colors hover:bg-amber-50">Har edit aur photo dekhiye</button>
          : <p className="text-sm text-slate-500">Is din koi entry ya photo nahi badli.</p>}
      </>}
    </div>
  );
};

const DayDetail = ({ day, userId, canSeeChecks }) => {
  const [showChecks, setShowChecks] = useState(false);
  const top = day.screens[0]?.seconds || 1;
  return (
    <div className="grid gap-5 border-t border-slate-200/70 px-4 pb-4 pt-3 md:grid-cols-2">
      <div>
        <p className="mb-2 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-500"><MonitorSmartphone className="h-4 w-4" />Kis screen par kitna samay</p>
        {!day.screens.length && <p className="text-sm text-slate-500">Is din koi screen time nahi.</p>}
        <div className="space-y-2">
          {day.screens.slice(0, 12).map(s => (
            <div key={s.screen} className="grid grid-cols-[minmax(0,1fr)_4.5rem] items-center gap-3 text-sm">
              <div className="min-w-0">
                <p className="truncate font-medium text-slate-800" title={s.screen}>{screenName(s.screen)}</p>
                <div className="mt-1 h-1.5 rounded-full bg-slate-100"><div className="h-full rounded-full bg-sky-500" style={{ width: `${(s.seconds / top) * 100}%` }} /></div>
              </div>
              <span className="text-right font-semibold tabular-nums text-slate-700">{duration(s.seconds)}</span>
            </div>
          ))}
        </div>
      </div>
      <div>
        <p className="mb-2 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-500"><ClipboardCheck className="h-4 w-4" />Kya check kiya ({day.checks})</p>
        <div className="mb-3 flex flex-wrap gap-2">
          {Object.entries(day.checks_by_module || {}).map(([key, count]) => (
            <span key={key} className="rounded-full bg-violet-100 px-3 py-1 text-xs font-bold text-violet-800">{moduleName(key)}: {count}</span>
          ))}
          {!day.checks && <span className="text-sm text-slate-500">Koi checking nahi.</span>}
        </div>
        {canSeeChecks && day.checks > 0 && (showChecks ? <ChecksList userId={userId} day={day.date} /> : (
          <button type="button" onClick={() => setShowChecks(true)} data-testid={`tracking-show-checks-${day.date}`} className="rounded-full border border-violet-300 px-4 py-1.5 text-sm font-semibold text-violet-800 transition-colors hover:bg-violet-50">Har checking dekhiye</button>
        ))}
      </div>
      <div className="md:col-span-2" data-testid={`tracking-breaks-section-${day.date}`}>
        <p className="mb-2 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-500"><Coffee className="h-4 w-4" />Inactive ({day.idle_count ?? 0} baar · {duration(day.idle_seconds)}) · Break 5 min+ ({day.break_count ?? 0} baar · {duration(day.break_seconds)})</p>
        <DayBreaks day={day} userId={userId} />
      </div>
      <ActivitySection day={day} userId={userId} />
    </div>
  );
};

export const DayRow = ({ day, userId, canSeeChecks }) => {
  const [open, setOpen] = useState(false);
  return (
    <div data-testid={`tracking-day-${day.date}`} data-alert={day.alert || undefined}
      className={`overflow-hidden rounded-xl border transition-colors ${day.alert ? 'border-red-200 bg-red-50/70' : 'border-slate-200 bg-white'}`}>
      <button type="button" aria-expanded={open} onClick={() => setOpen(o => !o)} data-testid={`tracking-day-toggle-${day.date}`}
        className="grid w-full grid-cols-[minmax(0,1fr)_auto] items-center gap-4 px-4 py-3 text-left">
        <div className="min-w-0 space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-bold text-slate-900">{dayLabel(day.date)}</span>
            <span className="text-sm text-slate-500">{day.weekday}</span>
            <StatusChip status={day.status} testId={`tracking-day-status-${day.date}`} />
          </div>
          <TimeBar seconds={day.seconds} status={day.status} />
        </div>
        <div className="flex items-center gap-4">
          <div className="text-right">
            <p className={`text-lg font-black tabular-nums ${day.alert ? 'text-red-700' : 'text-slate-900'}`} data-testid={`tracking-day-time-${day.date}`}>{duration(day.seconds)}</p>
            <p className="text-xs text-slate-500" data-testid={`tracking-day-counts-${day.date}`}>{clock(day.first_seen)} – {clock(day.last_seen)} · {day.checks} check · {day.edits ?? 0} edit · {day.photos ?? 0} photo · {day.break_count ?? 0} break ({duration(day.break_seconds)}) · {day.idle_count ?? 0} baar inactive</p>
          </div>
          <ChevronDown className={`h-5 w-5 shrink-0 text-slate-400 transition-transform ${open ? 'rotate-180' : ''}`} />
        </div>
      </button>
      {open && <DayDetail day={day} userId={userId} canSeeChecks={canSeeChecks} />}
    </div>
  );
};

export const DayList = ({ days, userId, canSeeChecks, testId }) => (
  <div className="space-y-2" data-testid={testId}>
    {!days.length && <p className="rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-6 text-center text-sm text-slate-600">Is period mein koi din nahi (tracking shuru hone se pehle ya joining se pehle ke din nahi gine jaate).</p>}
    {days.map(day => <DayRow key={day.date} day={day} userId={userId} canSeeChecks={canSeeChecks} />)}
  </div>
);
