import React, { useMemo, useState } from 'react';
import { AlertTriangle, CalendarDays, ChevronDown, Mail, Search, Timer, Trophy, UserRound, Users } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { ExportButtons } from '../components/reports/rangeExportKit';
import { DayList, PeriodBar, PersonDays, Tile, useTrackingData } from '../components/tracking/TrackingParts';
import { exportTeam, exportTracking } from '../components/tracking/trackingExport';
import { DailyReport } from '../components/tracking/DailyReport';
import { ScoreBoard } from '../components/tracking/ScoreBoard';
import { WeeklyReport } from '../components/tracking/WeeklyReport';
import { duration, presetDays, TRACK_PRESETS } from '../components/tracking/trackingFormat';

const RULE = 'Sirf kaam ka samay ginta hai: 3 minute tak koi click, typing ya scroll nahi to ghadi ruk jaati hai aur woh gap "inactive" me darj hota hai; 5 minute se zyada inactive = break. Din mein 7 ghante se kam = laal alert (Sunday chhutti). Roz ki report: kitna samay, kis section me, kitni entries (type-wise) aur kis site par, pehli / aakhri entry, checking me pending aur galtiyan, kitni baar inactive aur har break ka samay.';

const Loading = ({ testId }) => <div className="space-y-2" data-testid={testId}>{[0, 1, 2].map(i => <div key={i} className="h-16 animate-pulse rounded-xl bg-slate-200/70" />)}</div>;
const ErrorNote = ({ text, testId }) => <p className="rounded-xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-800" data-testid={testId}>{text}</p>;

const EmployeeCard = ({ person, canSeeChecks, from, to, group }) => {
  const [open, setOpen] = useState(false);
  return (
    <div data-testid={`tracking-employee-${person.user_id}`} className={`overflow-hidden rounded-2xl border bg-white shadow-sm ${person.alert_days ? 'border-red-200' : 'border-slate-200'}`}>
      <button type="button" aria-expanded={open} onClick={() => setOpen(o => !o)} data-testid={`tracking-employee-toggle-${person.user_id}`}
        className="grid w-full grid-cols-2 gap-4 px-5 py-4 text-left md:grid-cols-[minmax(0,1.4fr)_repeat(7,minmax(0,1fr))_auto] md:items-center">
        <div className="col-span-2 flex min-w-0 items-center gap-3 md:col-span-1">
          <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-sm font-black ${person.alert_days ? 'bg-red-100 text-red-700' : 'bg-emerald-100 text-emerald-700'}`}>{person.name.charAt(0)}</span>
          <div className="min-w-0">
            <p className="truncate font-bold text-slate-900">{person.name}</p>
            <p className="truncate text-xs text-slate-500">{person.designation || 'Employee'} · {person.phone}</p>
          </div>
        </div>
        <Stat label="Kul samay" value={duration(person.total_seconds)} testId={`tracking-employee-total-${person.user_id}`} />
        <Stat label="Avg / din" value={duration(person.avg_seconds)} />
        <Stat label="Aaj" value={person.today_seconds == null ? '—' : duration(person.today_seconds)} />
        <Stat label="Laal din" value={person.alert_days} red={person.alert_days > 0} testId={`tracking-employee-alerts-${person.user_id}`} sub={`${person.short_days} kam · ${person.absent_days} absent`} />
        <Stat label="Checks" value={person.checks} />
        <Stat label="Edits" value={person.edits ?? 0} testId={`tracking-employee-edits-${person.user_id}`} />
        <Stat label="Photos" value={person.photos ?? 0} testId={`tracking-employee-photos-${person.user_id}`} />
        <ChevronDown className={`hidden h-5 w-5 text-slate-400 transition-transform md:block ${open ? 'rotate-180' : ''}`} />
      </button>
      {open && <div className="border-t border-slate-100 bg-slate-50/60 p-4">
        {person.days ? <DayList days={person.days} userId={person.user_id} canSeeChecks={canSeeChecks} group={group} testId={`tracking-employee-days-${person.user_id}`} />
          : <PersonDays userId={person.user_id} from={from} to={to} group={group} testId={`tracking-employee-days-${person.user_id}`} />}
      </div>}
    </div>
  );
};

const Stat = ({ label, value, sub, red = false, testId }) => (
  <div>
    <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">{label}</p>
    <p className={`text-base font-black tabular-nums ${red ? 'text-red-700' : 'text-slate-900'}`} data-testid={testId}>{value}</p>
    {sub && <p className="text-xs text-slate-500">{sub}</p>}
  </div>
);

const TeamView = ({ from, to, group }) => {
  const { data, loading, error } = useTrackingData('/api/employee-tracking/summary', from, to);
  const [search, setSearch] = useState('');
  const [onlyAlerts, setOnlyAlerts] = useState(false);
  const shown = useMemo(() => (data?.employees || []).filter(e => (!onlyAlerts || e.alert_days > 0)
    && `${e.name} ${e.designation} ${e.phone}`.toLowerCase().includes(search.trim().toLowerCase())), [data, search, onlyAlerts]);
  if (loading) return <Loading testId="tracking-team-loading" />;
  if (error) return <ErrorNote text={error} testId="tracking-team-error" />;
  if (!data) return null;
  const t = data.totals;
  return (
    <div className="space-y-5" data-testid="tracking-team-view">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <Tile label="Employees" value={t.employees} testId="tracking-tile-employees" />
        <Tile label="Laal din" value={t.alert_days} sub={`${t.short_days} din 7 ghante se kam · ${t.absent_days} din absent`} tone={t.alert_days ? 'red' : 'green'} testId="tracking-tile-alert-days" />
        <Tile label="Alert wale employees" value={t.employees_with_alert} tone={t.employees_with_alert ? 'red' : 'green'} testId="tracking-tile-alert-employees" />
        <Tile label="Checking decisions" value={t.checks} tone="sky" testId="tracking-tile-checks" />
        <Tile label="Edits · Photos" value={`${t.edits ?? 0} · ${t.photos ?? 0}`} sub="Kitni entries banayi/badli · kitni photo lagayi/hatayi" tone="sky" testId="tracking-tile-edits" />
      </div>
      {t.employees_with_alert > 0 && (
        <div role="alert" data-testid="tracking-team-alert" className="flex items-start gap-3 rounded-2xl border border-red-300 bg-red-50 px-5 py-4">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" />
          <p className="text-sm font-semibold text-red-900">{t.employees_with_alert} employee is period mein kisi din 7 ghante se kam rahe. Laal card kholkar din-wise dekhiye.</p>
        </div>
      )}
      {!data.tracking_started_on && <p className="rounded-xl bg-sky-50 px-4 py-3 text-sm text-sky-900" data-testid="tracking-not-started">Tracking abhi shuru nahi hui. Jaise hi koi employee app kholega, uska samay yahan dikhne lagega.</p>}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex min-w-0 flex-1 flex-wrap items-center gap-3">
          <label className="relative min-w-[220px] flex-1 md:max-w-sm">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Employee dhoondhiye..." data-testid="tracking-search" className="h-10 w-full rounded-full border border-slate-300 bg-white pl-9 pr-4 text-sm" />
          </label>
          <button type="button" aria-pressed={onlyAlerts} onClick={() => setOnlyAlerts(v => !v)} data-testid="tracking-only-alerts"
            className={`rounded-full border px-4 py-2 text-sm font-semibold transition-colors ${onlyAlerts ? 'border-red-600 bg-red-600 text-white' : 'border-red-300 bg-white text-red-700 hover:bg-red-50'}`}>Sirf laal wale</button>
        </div>
        <ExportButtons testId="tracking-export" disabled={!shown.length} onExport={format => exportTeam(format, shown, from, to, group)} />
      </div>
      <div className="space-y-3" data-testid="tracking-employee-list">
        {!shown.length && <p className="rounded-xl border border-dashed border-slate-300 bg-white px-4 py-8 text-center text-sm text-slate-600" data-testid="tracking-empty">Koi employee nahi mila.</p>}
        {shown.map(person => <EmployeeCard key={person.user_id} person={person} canSeeChecks from={from} to={to} group={group} />)}
      </div>
    </div>
  );
};

const MyView = ({ from, to, group }) => {
  const { data, loading, error } = useTrackingData('/api/employee-tracking/me', from, to);
  if (loading) return <Loading testId="tracking-me-loading" />;
  if (error) return <ErrorNote text={error} testId="tracking-me-error" />;
  if (!data) return null;
  if (!data.tracked || !data.employee) return <p className="rounded-xl bg-slate-100 px-4 py-6 text-center text-sm text-slate-700" data-testid="tracking-me-untracked">Owner ka samay track nahi hota.</p>;
  const me = data.employee;
  return (
    <div className="space-y-5" data-testid="tracking-me-view">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Tile label="Aaj ab tak" value={me.today_seconds == null ? '—' : duration(me.today_seconds)} sub="Har minute update hota hai" tone="sky" testId="tracking-me-today" />
        <Tile label="Kul samay" value={duration(me.total_seconds)} testId="tracking-me-total" />
        <Tile label="Avg / kaam ka din" value={duration(me.avg_seconds)} tone={me.avg_seconds && me.avg_seconds < data.target_seconds ? 'red' : 'green'} testId="tracking-me-avg" />
        <Tile label="Laal din" value={me.alert_days} sub={`${me.short_days} kam · ${me.absent_days} absent`} tone={me.alert_days ? 'red' : 'green'} testId="tracking-me-alerts" />
      </div>
      <div className="flex justify-end"><ExportButtons testId="tracking-me-export" disabled={!me.days.length} onExport={format => exportTracking(format, [me], from, to, `Mera samay - ${me.name}`, group)} /></div>
      <DayList days={me.days} userId={me.user_id} canSeeChecks={false} group={group} testId="tracking-me-days" />
    </div>
  );
};

export default function EmployeeTrackingPage() {
  const { user, hasPermission } = useAuth();
  const canTeam = hasPermission('admin.employee_tracking.view');
  const tracked = Boolean(user) && !user.is_owner && !user.is_ceo;
  const [tab, setTab] = useState(canTeam ? 'daily' : 'me');
  const [[from, to], setRange] = useState(() => presetDays(TRACK_PRESETS.find(p => p.key === 'last7')));
  const [group, setGroup] = useState('day');
  const tabs = [canTeam && { key: 'daily', label: 'Roz ki report', icon: CalendarDays }, canTeam && { key: 'team', label: 'Sab employees', icon: Users },
    canTeam && { key: 'weekly', label: 'Monday report', icon: Mail }, tracked && { key: 'me', label: 'Mera samay', icon: UserRound },
    { key: 'score', label: 'Mahine ka score', icon: Trophy }].filter(Boolean);
  const view = tabs.some(t => t.key === tab) ? tab : tabs[0].key;
  const ranged = view === 'team' || view === 'me';
  return (
    <div className="mx-auto max-w-[1400px] space-y-6 pb-10" data-testid="employee-tracking-page">
      <header className="rounded-3xl bg-slate-950 px-6 py-6 text-white shadow-xl md:px-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex items-start gap-4">
            <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-emerald-400 text-slate-950"><Timer className="h-6 w-6" /></span>
            <div>
              <h1 className="text-3xl font-black tracking-tight md:text-4xl" data-testid="tracking-title">{canTeam ? 'Employee Tracking' : 'Mera Samay'}</h1>
              <p className="mt-1 max-w-2xl text-sm text-slate-300">{RULE}</p>
            </div>
          </div>
          {tabs.length > 1 && (
            <div className="flex flex-wrap rounded-3xl bg-white/10 p-1" role="tablist">
              {tabs.map(t => (
                <button key={t.key} type="button" role="tab" aria-selected={view === t.key} onClick={() => setTab(t.key)} data-testid={`tracking-tab-${t.key}`}
                  className={`flex items-center gap-2 rounded-full px-4 py-2 text-sm font-bold transition-colors ${view === t.key ? 'bg-white text-slate-950' : 'text-white hover:bg-white/10'}`}>
                  <t.icon className="h-4 w-4" />{t.label}
                </button>
              ))}
            </div>
          )}
        </div>
      </header>
      {ranged && <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <PeriodBar from={from} to={to} onChange={(a, b) => setRange([a, b])} group={group} onGroup={setGroup} />
        {from > to && <p className="mt-3 text-sm font-semibold text-red-700" data-testid="tracking-range-error">From taarikh, To taarikh se pehle honi chahiye.</p>}
      </section>}
      {view === 'daily' ? <DailyReport /> : view === 'team' ? <TeamView from={from} to={to} group={group} /> : view === 'weekly' ? <WeeklyReport />
        : view === 'score' ? <ScoreBoard /> : <MyView from={from} to={to} group={group} />}
    </div>
  );
}
