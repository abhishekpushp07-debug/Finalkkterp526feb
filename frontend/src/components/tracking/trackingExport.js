import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { exportSummaryDetail } from '../reports/rangeExportKit';
import { duration, clock, groupDays, STATUS, screenName } from './trackingFormat';

const hours = seconds => Math.round(((seconds || 0) / 3600) * 100) / 100;
const topScreens = day => (day.screens || []).slice(0, 3).map(s => `${screenName(s.screen)} ${duration(s.seconds)}`).join(', ');

const minutes = seconds => Math.floor((seconds || 0) / 60);

// Roz ki report: Summary = one line per employee; Detail = one line per employee per main section.
export const exportDaily = (format, rows, label, slug) => exportSummaryDetail(format, {
  filename: `roz_ki_report_${slug}`, title: 'Roz ki employee report', period: label,
  note: `${label} · sirf kaam ka samay (3 minute bina kaam = ghadi band, inactive) · 5 minute se zyada inactive = break · 7 ghante se kam = laal (Sunday chhod kar)`,
  summary: {
    totals: [['Employees', rows.length], ['Laal', rows.filter(e => e.alert).length]],
    head: ['Employee', 'Designation', 'Total time', 'Total minutes', 'First seen', 'Last seen', 'Pehli entry', 'Aakhri entry', 'Entries banayi', 'Entries badli', 'Entries type-wise', 'Sites par kaam',
      'Checking me pending', 'Galtiyan pakdi', 'Galtiyan theek ki', 'Galtiyan abhi baaki', 'Inactive (baar)', 'Inactive minutes', 'Break (baar)', 'Break minutes', 'Sabse lamba break (min)', 'Checks', 'Photos', '7 ghante se kam'],
    rows: rows.map(e => [e.name, e.designation || '', duration(e.total), minutes(e.total), clock(e.first_seen), clock(e.last_seen), e.first_entry_at ? clock(e.first_entry_at) : '', e.last_entry_at ? clock(e.last_entry_at) : '',
      e.entries_made ?? 0, e.entries_changed ?? 0, (e.entries_by_type || []).map(t => `${t.label} ${t.count}`).join(', '), (e.sites_worked || []).map(s => `${s.name} ${s.count}`).join(', '),
      e.checking_pending ?? '', e.errors_found ?? 0, e.errors_fixed ?? 0, e.errors_open ?? '', e.idle_count ?? 0, minutes(e.idle_seconds), e.break_count ?? 0, minutes(e.break_seconds), minutes(e.longest_break_seconds),
      e.checks, e.photos ?? 0, e.alert ? 'Haan' : '']),
  },
  detail: {
    head: ['Employee', 'Type', 'Section / Site', 'From', 'To', 'Minutes / Count'],
    rows: rows.flatMap(e => [
      ...(e.sections || []).map(s => [e.name, 'Section ka samay', s.section, '', '', s.minutes ?? minutes(s.seconds)]),
      ...(e.sites_worked || []).map(s => [e.name, 'Site par entries', s.name, '', '', s.count]),
      ...(e.sessions || []).map(s => [e.name, 'Lagataar kaam', '', clock(s.start), clock(s.end), minutes(s.seconds)]),
      ...(e.breaks || []).map(b => [e.name, b.isBreak ? 'Break (5 min se zyada)' : 'Inactive (3–5 min)', '', clock(b.start), clock(b.end), minutes(b.seconds)]),
    ]),
  },
});

// Detail of a week-wise or month-wise export: one line per employee per week / month.
const foldDetail = (employees, group) => ({
  head: ['Employee', group === 'month' ? 'Mahina' : 'Hafta', 'Time', 'Hours', 'Avg per working day', 'Working days', 'Present days', '7 ghante se kam (din)', 'Absent (din)', 'Checks', 'Edits', 'Photos',
    'Inactive (baar)', 'Inactive minutes', 'Break (baar)', 'Break minutes'],
  rows: employees.flatMap(e => groupDays(e.days, group).map(f => [e.name, f.label, duration(f.seconds), hours(f.seconds), duration(f.avg_seconds), f.working_days, f.present_days, f.short_days, f.absent_days,
    f.checks, f.edits, f.photos, f.idle_count, minutes(f.idle_seconds), f.break_count, minutes(f.break_seconds)])),
});

// A long period lists the team by totals only; the export reads everyone's days once, when it is asked for.
export const exportTeam = async (format, employees, from, to, group) => {
  try {
    let rows = employees;
    if (employees.some(e => !e.days)) {
      const res = await axios.get('/api/employee-tracking/summary', { params: { date_from: from, date_to: to, days: true } });
      const wanted = new Set(employees.map(e => e.user_id));
      rows = res.data.employees.filter(e => wanted.has(e.user_id));
    }
    await exportTracking(format, rows, from, to, 'Employee Tracking', group);
  } catch { toast.error('Export nahi bana. Dobara koshish kijiye.'); }
};

// Summary = one line per employee; Detail = one line per employee per day (or per week / month, as the screen shows).
export const exportTracking = (format, employees, from, to, title = 'Employee Tracking', group = 'day') => exportSummaryDetail(format, {
  filename: `employee_tracking_${from}_to_${to}`, title, period: `${from} to ${to}`,
  note: `Period: ${from} to ${to} · sirf kaam ka samay (3 minute bina kaam = ghadi band, inactive) · 5 minute se zyada inactive = break · 7 ghante se kam = laal (Sunday chhod kar)`,
  summary: {
    totals: [['Employees', employees.length], ['Laal din (sab milake)', employees.reduce((s, e) => s + e.alert_days, 0)]],
    head: ['Employee', 'Designation', 'Total time', 'Total hours', 'Avg per working day', 'Working days', 'Present days', '7 ghante se kam (din)', 'Absent (din)', 'Laal din', 'Checks', 'Edits', 'Photos', 'Inactive (baar)', 'Inactive minutes', 'Break (baar)', 'Break minutes'],
    rows: employees.map(e => [e.name, e.designation || '', duration(e.total_seconds), hours(e.total_seconds), duration(e.avg_seconds), e.working_days, e.present_days, e.short_days, e.absent_days, e.alert_days, e.checks, e.edits ?? 0, e.photos ?? 0,
      e.idle_count ?? 0, minutes(e.idle_seconds), e.break_count ?? 0, minutes(e.break_seconds)]),
  },
  detail: group !== 'day' ? foldDetail(employees, group) : {
    head: ['Employee', 'Date', 'Day', 'Time', 'Hours', 'Status', 'First seen', 'Last seen', 'Pehli entry', 'Aakhri entry', 'Top screens', 'Checks', 'Edits', 'Photos', 'Sites par kaam', 'Inactive (baar)', 'Inactive minutes', 'Break (baar)', 'Break minutes'],
    rows: employees.flatMap(e => e.days.map(d => [e.name, d.date, d.weekday, duration(d.seconds), hours(d.seconds), STATUS[d.status]?.label || d.status, clock(d.first_seen), clock(d.last_seen),
      d.first_entry_at ? clock(d.first_entry_at) : '', d.last_entry_at ? clock(d.last_entry_at) : '', topScreens(d), d.checks, d.edits ?? 0, d.photos ?? 0,
      (d.sites_worked || []).map(s => `${s.name} ${s.count}`).join(', '), d.idle_count ?? 0, minutes(d.idle_seconds), d.break_count ?? 0, minutes(d.break_seconds)])),
  },
});
