import React, { useState } from 'react';
import { ChevronDown, Clock3, Coffee, FilePlus2, LayoutGrid, ShieldAlert } from 'lucide-react';
import { ScopedControl } from '../access/ScopedControl';
import { clock, dayLabel, duration, screenName, STATUS } from './trackingFormat';

const LOCAL = { action: 'local' };
const TARGET = 7 * 3600;
const ms = iso => new Date(iso).getTime();
// Inactive = 3 minute ya zyada bina kaam. Break = 5 minute se zyada inactive (owner rule).
const GAP = {
  break: { name: 'Break', bar: 'bg-red-500', chip: 'bg-red-100 text-red-800', time: 'text-red-700' },
  idle: { name: 'Inactive', bar: 'bg-amber-300', chip: 'bg-amber-100 text-amber-800', time: 'text-amber-700' },
};
const gapOf = b => GAP[b.isBreak ? 'break' : 'idle'];
const idleText = e => `${e.idle_count ?? 0} baar · ${duration(e.idle_seconds)}`;
const breakText = e => `${e.break_count ?? 0} baar · ${duration(e.break_seconds)}`;

export const SectionBars = ({ sections, total, screens, testId }) => {
  const [open, setOpen] = useState(null);
  if (!sections.length) return <p className="text-xs text-slate-500">Koi kaam ka samay darj nahi</p>;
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

const Legend = ({ tone, label }) => <span className="flex items-center gap-1"><i className={`inline-block h-2 w-2 rounded-full ${tone}`} />{label}</span>;

// The day as one strip: green = lagataar kaam, amber = inactive (3–5 minute), red = break (5 minute se zyada).
export const DayTimeline = ({ sessions = [], breaks = [], testId }) => {
  if (!sessions.length) return null;
  const blocks = [...sessions.map(s => ({ ...s, work: true })), ...breaks].sort((a, b) => ms(a.start) - ms(b.start));
  const first = blocks[0].start; const last = blocks[blocks.length - 1].end;
  const span = Math.max(1, ms(last) - ms(first));
  return (
    <div data-testid={testId}>
      <div className="flex h-3 w-full overflow-hidden rounded-full bg-slate-100">
        {blocks.map(b => <span key={`${b.start}-${b.work ? 'w' : 'b'}`} title={`${b.work ? 'Kaam' : gapOf(b).name} · ${clock(b.start)} – ${clock(b.end)} · ${duration(b.seconds)}`}
          className={b.work ? 'bg-emerald-500' : gapOf(b).bar} style={{ width: `${((ms(b.end) - ms(b.start)) / span) * 100}%`, minWidth: b.work ? 2 : 0 }} />)}
      </div>
      <div className="mt-1 flex flex-wrap items-center justify-between gap-2 text-[10px] font-semibold text-slate-500">
        <span>{clock(first)}</span>
        <span className="flex flex-wrap items-center gap-3"><Legend tone="bg-emerald-500" label="Kaam" /><Legend tone="bg-amber-300" label="Inactive (3–5 min)" /><Legend tone="bg-red-500" label="Break (5 min se zyada)" /></span>
        <span>{clock(last)}</span>
      </div>
    </div>
  );
};

// Har inactive gap: break hai ya chhota inactive, kab se, kab tak, kitni der; aur lagataar kaam ke hisse.
export const BreakList = ({ day, testId }) => {
  if (!day.timeline) {
    return <p className="text-xs text-slate-500" data-testid={testId}>{day.seconds ? `Is din ka break-wise byora darj nahi hai (yeh tracking is din ke baad shuru hui). Pehli se aakhri baar ke beech lagbhag ${duration(day.idle_seconds)} kaam nahi hua.` : 'Is din koi kaam ka samay darj nahi.'}</p>;
  }
  return (
    <div className="space-y-3" data-testid={testId}>
      <DayTimeline sessions={day.sessions} breaks={day.breaks} testId={`${testId}-timeline`} />
      {day.breaks.length ? (
        <div className="overflow-hidden rounded-lg border border-slate-200">
          <table className="w-full text-xs">
            <thead><tr className="bg-slate-100 text-left text-[10px] font-black uppercase tracking-wider text-slate-600"><th className="px-3 py-1.5">#</th><th className="px-3 py-1.5">Kya</th><th className="px-3 py-1.5">Kab se</th><th className="px-3 py-1.5">Kab tak</th><th className="px-3 py-1.5 text-right">Kitni der</th></tr></thead>
            <tbody>{day.breaks.map((b, i) => (
              <tr key={b.start} className="border-t border-slate-100" data-testid={`${testId}-row-${i}`} data-kind={b.isBreak ? 'break' : 'idle'}>
                <td className="px-3 py-1.5 text-slate-500">{i + 1}</td>
                <td className="px-3 py-1.5"><span className={`inline-flex whitespace-nowrap rounded-full px-2 py-0.5 text-[10px] font-bold ${gapOf(b).chip}`}>{gapOf(b).name}</span></td>
                <td className="px-3 py-1.5 font-semibold tabular-nums text-slate-800">{clock(b.start)}</td><td className="px-3 py-1.5 font-semibold tabular-nums text-slate-800">{clock(b.end)}</td>
                <td className={`px-3 py-1.5 text-right font-black tabular-nums ${gapOf(b).time}`}>{duration(b.seconds)}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      ) : <p className="text-xs font-semibold text-emerald-700">Koi break ya inactive samay nahi: 3 minute se lamba koi gap nahi mila.</p>}
      <div>
        <p className="mb-1 text-[11px] font-bold text-slate-500">Lagataar kaam ke hisse</p>
        <div className="flex flex-wrap gap-1.5">{day.sessions.map(s => <span key={s.start} className="rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold tabular-nums text-emerald-800">{clock(s.start)} – {clock(s.end)} · {duration(s.seconds)}</span>)}</div>
      </div>
    </div>
  );
};

const Segment = ({ icon: Icon, title, wide, testId, children }) => (
  <section data-testid={testId} className={`rounded-xl border border-slate-200 bg-white p-4 ${wide ? 'md:col-span-2' : ''}`}>
    <h4 className="mb-3 flex items-center gap-2 text-[11px] font-black uppercase tracking-wider text-slate-500"><Icon className="h-4 w-4" />{title}</h4>
    {children}
  </section>
);

const Fact = ({ label, value, red, testId, sub, subTestId }) => (
  <div className="min-w-0">
    <p className="text-[11px] font-semibold text-slate-500">{label}</p>
    <p className={`text-base font-black tabular-nums ${red ? 'text-red-700' : 'text-slate-900'}`} data-testid={testId}>{value}</p>
    {sub && <p className="text-[11px] font-semibold text-slate-500" data-testid={subTestId}>{sub}</p>}
  </div>
);

const FACTS = 'grid grid-cols-[repeat(2,minmax(0,1fr))] gap-3 sm:grid-cols-[repeat(3,minmax(0,1fr))]';
const Chips = ({ title, rows, tone, testId }) => (rows || []).length > 0 && (
  <div className="mt-3" data-testid={testId}>
    <p className="mb-1 text-[11px] font-bold text-slate-500">{title}</p>
    <div className="flex flex-wrap gap-1.5">{rows.map(r => <span key={r.key} className={`rounded-full px-2.5 py-1 text-[11px] font-bold ${tone}`}>{r.label}: {r.count}</span>)}</div>
  </div>
);

const EntriesSegment = ({ e, id, day }) => (
  <Segment icon={FilePlus2} title="Entries (sirf ginti)" testId={`daily-seg-entries-${id}`}>
    <div className={FACTS}>
      <Fact label="Banayi" value={e.entries_made ?? 0} />
      <Fact label="Badli" value={e.entries_changed ?? 0} />
      <Fact label="Masters" value={e.masters_changed ?? 0} />
      <Fact label="Photos" value={e.photos ?? 0} />
      <Fact label="Check ki" value={e.checks ?? 0} />
      {day && <Fact label="Checking me pending" value={e.checking_pending ?? 0} testId={`daily-pending-${id}`} />}
    </div>
    <Chips title="Kis type ki kitni entries" rows={(e.entries_by_type || []).map(t => ({ key: t.label, ...t }))} tone="bg-sky-50 text-sky-800" testId={`daily-entry-types-${id}`} />
    <Chips title="Kis site par kaam kiya (entries)" rows={(e.sites_worked || []).map(s => ({ key: s.site_id, label: s.name, count: s.count }))} tone="bg-teal-50 text-teal-800" testId={`daily-sites-${id}`} />
  </Segment>
);

const ErrorsSegment = ({ e, id, day }) => (
  <Segment icon={ShieldAlert} title="Checking me galtiyan" testId={`daily-seg-errors-${id}`}>
    <div className={FACTS}>
      <Fact label="Pakdi gayi" value={e.errors_found ?? 0} red={e.errors_found > 0} />
      <Fact label="Theek ki" value={e.errors_fixed ?? 0} />
      {day && <Fact label="Abhi baaki" value={e.errors_open ?? 0} red={e.errors_open > 0} testId={`daily-errors-open-${id}`} />}
    </div>
    <p className="mt-3 text-[11px] text-slate-500">Pakdi gayi = checker ne is employee ki entry reject ya flag ki. Theek ki = reject/flag hui entry sudhaar kar dobara bheji. Abhi baaki = reject/flag hui entry jo ab tak theek nahi hui.</p>
  </Segment>
);

const DaySegments = ({ e }) => {
  const id = e.user_id;
  return (
    <>
      <Segment icon={Clock3} title="Samay" testId={`daily-seg-time-${id}`}>
        <div className={FACTS}>
          <Fact label="Pehli baar" value={clock(e.first_seen)} />
          <Fact label="Aakhri baar" value={clock(e.last_seen)} />
          <Fact label="Kul kaam" value={duration(e.seconds)} red={e.alert} />
          <Fact label="Pehli entry" value={clock(e.first_entry_at)} testId={`daily-first-entry-${id}`} />
          <Fact label="Aakhri entry" value={clock(e.last_entry_at)} testId={`daily-last-entry-${id}`} />
          <Fact label="7 ghante me se" value={`${Math.min(100, Math.round(((e.seconds || 0) / TARGET) * 100))}%`} red={e.alert} />
          <Fact label="Sabse lamba lagataar kaam" value={duration(e.longest_session_seconds)} />
        </div>
      </Segment>
      <Segment icon={LayoutGrid} title="Kis section me kitna samay" testId={`daily-seg-sections-${id}`}>
        <SectionBars sections={e.sections || []} total={e.total} screens={e.screens} testId={`daily-sections-${id}`} />
      </Segment>
      <EntriesSegment e={e} id={id} day />
      <ErrorsSegment e={e} id={id} day />
      <Segment icon={Coffee} title="Inactive aur break" wide testId={`daily-seg-idle-${id}`}>
        <div className={`${FACTS} mb-3`}>
          <Fact label="Kitni baar inactive (3 min+)" value={e.idle_count ?? 0} red={e.idle_count > 0} />
          <Fact label="Kul inactive samay" value={duration(e.idle_seconds)} red={e.idle_seconds > 0} />
          <Fact label="Break (5 min se zyada)" value={`${e.break_count ?? 0} baar`} red={e.break_count > 0} testId={`daily-break-count-${id}`} />
          <Fact label="Kul break samay" value={duration(e.break_seconds)} red={e.break_seconds > 0} testId={`daily-break-time-${id}`} />
          <Fact label="Sabse lamba break" value={duration(e.longest_break_seconds)} />
        </div>
        <BreakList day={e} testId={`daily-breaks-${id}`} />
      </Segment>
    </>
  );
};

const RangeSegments = ({ e }) => {
  const id = e.user_id;
  return (
    <>
      <Segment icon={Clock3} title="Samay" testId={`daily-seg-time-${id}`}>
        <div className={FACTS}>
          <Fact label="Kul samay" value={duration(e.total_seconds)} />
          <Fact label="Avg / kaam ka din" value={duration(e.avg_seconds)} />
          <Fact label="Din aaye" value={e.present_days} />
          <Fact label="Laal din" value={e.alert_days} red={e.alert_days > 0} />
          <Fact label="Absent din" value={e.absent_days} red={e.absent_days > 0} />
        </div>
      </Segment>
      <Segment icon={LayoutGrid} title="Kis section me kitna samay" testId={`daily-seg-sections-${id}`}>
        <SectionBars sections={e.sections || []} total={e.total} testId={`daily-sections-${id}`} />
      </Segment>
      <EntriesSegment e={e} id={id} />
      <ErrorsSegment e={e} id={id} />
      <Segment icon={Coffee} title="Din-wise: samay, entries, galtiyan, inactive, break" wide testId={`daily-seg-days-${id}`}>
        <div className="overflow-x-auto rounded-lg border border-slate-200">
          <table className="w-full min-w-[640px] text-xs">
            <thead><tr className="bg-slate-100 text-left text-[10px] font-black uppercase tracking-wider text-slate-600"><th className="px-3 py-1.5">Din</th><th className="px-3 py-1.5 text-right">Samay</th><th className="px-3 py-1.5 text-right">Entries</th><th className="px-3 py-1.5 text-right">Galtiyan</th><th className="px-3 py-1.5 text-right">Inactive</th><th className="px-3 py-1.5 text-right">Break</th><th className="px-3 py-1.5">Haal</th></tr></thead>
            <tbody>{(e.days || []).map(d => (
              <tr key={d.date} className="border-t border-slate-100"><td className="whitespace-nowrap px-3 py-1.5 font-semibold text-slate-800">{dayLabel(d.date)} <span className="font-normal text-slate-500">{d.weekday}</span></td>
                <td className={`px-3 py-1.5 text-right font-black tabular-nums ${d.alert ? 'text-red-700' : 'text-slate-900'}`}>{duration(d.seconds)}</td>
                <td className="px-3 py-1.5 text-right tabular-nums">{d.entries_made ?? 0}</td><td className="px-3 py-1.5 text-right tabular-nums">{d.errors_found ?? 0}</td>
                <td className="whitespace-nowrap px-3 py-1.5 text-right tabular-nums">{idleText(d)}</td>
                <td className={`whitespace-nowrap px-3 py-1.5 text-right tabular-nums ${d.break_count > 0 ? 'font-bold text-red-700' : ''}`}>{breakText(d)}</td>
                <td className="px-3 py-1.5"><span className={`inline-flex whitespace-nowrap rounded-full px-2 py-0.5 text-[10px] font-bold ${STATUS[d.status]?.chip || ''}`}>{STATUS[d.status]?.label || d.status}</span></td></tr>
            ))}</tbody>
          </table>
        </div>
      </Segment>
    </>
  );
};

// One employee: the headline numbers always visible, the five segments on tap. Counts only, never entry details.
export const EmployeeReportCard = ({ e, mode }) => {
  const [open, setOpen] = useState(false);
  const id = e.user_id;
  const day = mode === 'day';
  return (
    <article className={`overflow-hidden rounded-2xl border bg-white shadow-sm ${e.alert ? 'border-red-300' : 'border-slate-200'}`} data-testid={`daily-card-${id}`}>
      <ScopedControl as="button" policy={LOCAL} type="button" aria-expanded={open} onClick={() => setOpen(o => !o)} data-testid={`daily-toggle-${id}`}
        className="grid w-full grid-cols-[repeat(2,minmax(0,1fr))] items-center gap-x-4 gap-y-3 px-4 py-4 text-left transition-colors duration-150 hover:bg-slate-50 lg:grid-cols-[minmax(0,1.5fr)_repeat(5,minmax(0,1fr))_auto]">
        <div className="col-span-2 flex min-w-0 items-center gap-3 lg:col-span-1">
          <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-sm font-black ${e.alert ? 'bg-red-100 text-red-700' : 'bg-emerald-100 text-emerald-700'}`}>{(e.name || '?').charAt(0)}</span>
          <div className="min-w-0">
            <p className="truncate text-base font-black text-slate-900">{e.name}</p>
            <p className="truncate text-xs text-slate-500">{e.designation || e.phone}{e.alert ? <span className="ml-2 font-bold text-red-700" data-testid={`daily-alert-${id}`}>{day ? '7 ghante se kam' : `${e.alert_days} din 7 ghante se kam`}</span> : null}</p>
          </div>
        </div>
        <Fact label="Kul samay" value={duration(e.total)} red={e.alert} testId={`daily-total-${id}`} />
        <Fact label="Entries banayi" value={e.entries_made ?? 0} testId={`daily-entries-${id}`} />
        <Fact label="Galtiyan pakdi" value={e.errors_found ?? 0} red={e.errors_found > 0} testId={`daily-errors-${id}`} />
        <Fact label="Inactive (3 min+)" value={idleText(e)} red={e.idle_count > 0} testId={`daily-idle-${id}`} />
        <Fact label="Break (5 min+)" value={breakText(e)} red={e.break_count > 0} testId={`daily-break-${id}`} />
        <ChevronDown className={`hidden h-5 w-5 text-slate-400 transition-transform duration-200 lg:block ${open ? 'rotate-180' : ''}`} />
      </ScopedControl>
      {day && (e.timeline || e.idle_now_seconds > 0) && (
        <div className="space-y-2 px-4 pb-3">
          {e.idle_now_seconds > 0 && <p className={`inline-flex rounded-full px-3 py-1 text-[11px] font-bold ${e.on_break_now ? 'bg-red-600 text-white' : 'bg-amber-200 text-amber-900'}`} data-testid={`daily-idle-now-${id}`}>{e.on_break_now ? 'Abhi break par' : 'Abhi inactive'}: {duration(e.idle_now_seconds)} se koi kaam nahi</p>}
          {e.timeline && !open && <DayTimeline sessions={e.sessions} breaks={e.breaks} testId={`daily-timeline-${id}`} />}
        </div>
      )}
      {open && <div className="grid gap-3 border-t border-slate-100 bg-slate-50/70 p-4 md:grid-cols-[repeat(2,minmax(0,1fr))]" data-testid={`daily-detail-${id}`}>{day ? <DaySegments e={e} /> : <RangeSegments e={e} />}</div>}
    </article>
  );
};
