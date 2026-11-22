import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Loader2, Mail } from 'lucide-react';
import axios from '../../services/managedAxios';
import { dayLabel, duration } from './trackingFormat';
import { Tile } from './TrackingParts';
import { whenText } from '../drive/driveFormat';

const MailLine = ({ data }) => {
  const mail = data.mail;
  let tone = 'border-slate-200 bg-white text-slate-700';
  let text = 'Is hafte ki mail nahi gayi thi (us waqt email set nahi thi ya report band thi).';
  if (data.running) text = `Yeh hafta abhi chal raha hai. Iski mail agle Monday jayegi. ${data.schedule}.`;
  else if (mail?.status === 'sent') { tone = 'border-emerald-200 bg-emerald-50 text-emerald-900'; text = `Mail ${mail.to} par bheji gayi · ${whenText(mail.at)}`; }
  else if (mail?.status === 'failed') { tone = 'border-red-200 bg-red-50 text-red-800'; text = `Mail nahi gayi: ${mail.error || 'dikkat aayi'}`; }
  return (
    <div className={`flex flex-wrap items-center gap-3 rounded-2xl border px-4 py-3 text-sm font-semibold ${tone}`} data-testid="weekly-mail-status">
      <Mail className="h-4 w-4 shrink-0" />
      <p className="min-w-0 flex-1">{text}</p>
      {!data.email && <Link to="/owner-alerts" data-testid="weekly-set-email" className="rounded-full bg-slate-950 px-3 py-1.5 text-xs font-bold text-white transition-colors hover:bg-slate-800">Email set kijiye</Link>}
    </div>
  );
};

const HEADS = ['Employee', 'Haziri', 'Kul samay', 'Avg / din', 'Laal din', 'Entries', 'Galti (mili / sudhari)', 'Checked badli', 'Score'];

// The Monday team report inside the app: the same rows the Monday mail carries, for any of the last 12 weeks.
export const WeeklyReport = () => {
  const [week, setWeek] = useState('');
  const [state, setState] = useState({ data: null, loading: true, error: null });
  useEffect(() => {
    let live = true;
    setState(s => ({ ...s, loading: true, error: null }));
    axios.get('/api/employee-tracking/weekly-report', { params: week ? { week } : {} })
      .then(res => live && setState({ data: res.data, loading: false, error: null }))
      .catch(err => live && setState({ data: null, loading: false, error: err.response?.data?.detail || 'Report load nahi hui' }));
    return () => { live = false; };
  }, [week]);
  const { data, loading, error } = state;
  if (error) return <p className="rounded-xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-800" data-testid="weekly-error">{String(error)}</p>;
  if (!data) return <div className="flex items-center gap-2 py-6 text-sm text-slate-500" data-testid="weekly-loading"><Loader2 className="h-4 w-4 animate-spin" />Report ban rahi hai…</div>;
  const t = data.totals;
  return (
    <div className="space-y-5" data-testid="weekly-report">
      <section className="flex flex-wrap items-end justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4">
        <label className="text-sm font-semibold text-slate-700">Hafta (Monday se Sunday)
          <select value={data.week_start} onChange={e => setWeek(e.target.value)} data-testid="weekly-week-select" className="mt-1 block h-10 rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-800">
            {data.weeks.map(w => <option key={w.start} value={w.start}>{dayLabel(w.start)} – {dayLabel(w.end)}{w.running ? ' (chal raha hafta)' : ''}</option>)}
          </select>
        </label>
        {loading && <Loader2 className="h-4 w-4 animate-spin text-slate-400" />}
      </section>
      <MailLine data={data} />
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Tile label="Employees" value={t.employees} testId="weekly-tile-employees" />
        <Tile label="Laal din" value={t.alert_days} tone={t.alert_days ? 'red' : 'green'} sub="7 ghante se kam ya absent" testId="weekly-tile-alert-days" />
        <Tile label="Checking me pakdi galtiyan" value={t.errors_found} sub={`${t.errors_fixed} sudhari gayi`} tone={t.errors_found ? 'red' : 'green'} testId="weekly-tile-errors" />
        <Tile label="Checked entry badli" value={t.checked_changes} tone={t.checked_changes ? 'red' : 'green'} testId="weekly-tile-changed" />
      </div>
      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white" data-testid="weekly-table">
        <table className="w-full min-w-[820px] text-sm">
          <thead><tr className="bg-teal-50 text-left text-[11px] font-bold uppercase tracking-wider text-teal-800">{HEADS.map(h => <th key={h} className="px-4 py-3">{h}</th>)}</tr></thead>
          <tbody>
            {data.employees.map((r) => {
              const f = r.facts;
              const red = f.short_days + f.absent_days;
              return (
                <tr key={r.user_id} className="border-t border-slate-100" data-testid={`weekly-row-${r.user_id}`}>
                  <td className="px-4 py-3"><b className="text-slate-900">{r.name}</b><span className="block text-xs text-slate-500">{r.designation || 'Employee'}</span></td>
                  <td className="px-4 py-3 tabular-nums">{f.present_days} / {f.working_days}</td>
                  <td className="px-4 py-3 tabular-nums">{duration(f.total_seconds)}</td>
                  <td className="px-4 py-3 tabular-nums">{duration(f.avg_seconds)}</td>
                  <td className={`px-4 py-3 font-bold tabular-nums ${red ? 'text-red-700' : 'text-slate-700'}`}>{red}</td>
                  <td className="px-4 py-3 tabular-nums">{f.entries_made + f.entries_changed}</td>
                  <td className="px-4 py-3 tabular-nums">{f.errors_found} / {f.errors_fixed}</td>
                  <td className={`px-4 py-3 font-bold tabular-nums ${f.checked_changes ? 'text-red-700' : 'text-slate-700'}`}>{f.checked_changes}</td>
                  <td className={`px-4 py-3 text-base font-black tabular-nums ${r.score != null && r.score < 50 ? 'text-red-700' : 'text-slate-900'}`}>{r.score ?? '—'}</td>
                </tr>
              );
            })}
            {!data.employees.length && <tr><td colSpan={HEADS.length} className="px-4 py-8 text-center text-slate-500" data-testid="weekly-empty">Is hafte koi employee nahi tha.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
};
