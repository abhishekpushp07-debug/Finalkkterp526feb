import { exportSummaryDetail } from '../reports/rangeExportKit';
import { duration, clock, STATUS, screenName } from './trackingFormat';

const hours = seconds => Math.round(((seconds || 0) / 3600) * 100) / 100;
const topScreens = day => day.screens.slice(0, 3).map(s => `${screenName(s.screen)} ${duration(s.seconds)}`).join(', ');

// Summary = one line per employee; Detail = one line per employee per day.
export const exportTracking = (format, employees, from, to, title = 'Employee Tracking') => exportSummaryDetail(format, {
  filename: `employee_tracking_${from}_to_${to}`, title, period: `${from} to ${to}`,
  note: `Period: ${from} to ${to} · sirf kaam ka samay (3 minute bina kaam = ghadi band) · 7 ghante se kam = laal (Sunday chhod kar)`,
  summary: {
    totals: [['Employees', employees.length], ['Laal din (sab milake)', employees.reduce((s, e) => s + e.alert_days, 0)]],
    head: ['Employee', 'Designation', 'Total time', 'Total hours', 'Avg per working day', 'Working days', 'Present days', '7 ghante se kam (din)', 'Absent (din)', 'Laal din', 'Checks'],
    rows: employees.map(e => [e.name, e.designation || '', duration(e.total_seconds), hours(e.total_seconds), duration(e.avg_seconds), e.working_days, e.present_days, e.short_days, e.absent_days, e.alert_days, e.checks]),
  },
  detail: {
    head: ['Employee', 'Date', 'Day', 'Time', 'Hours', 'Status', 'First seen', 'Last seen', 'Top screens', 'Checks'],
    rows: employees.flatMap(e => e.days.map(d => [e.name, d.date, d.weekday, duration(d.seconds), hours(d.seconds), STATUS[d.status]?.label || d.status, clock(d.first_seen), clock(d.last_seen), topScreens(d), d.checks])),
  },
});
