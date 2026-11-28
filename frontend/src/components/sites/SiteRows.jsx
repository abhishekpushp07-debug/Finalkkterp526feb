import React from 'react';
import { Building2, Camera, FileCheck2, MapPin, Power, RotateCcw, ShieldCheck } from 'lucide-react';
import { Button } from '../ui/button';
import { SitePhotoBar } from './SitePhotoBar';
import { EVENT_WORDS, fmtBytes, fmtCount, fmtDay, fmtWhen, photoEventText } from './siteFormat';

const Stat = ({ icon: Icon, children, testId }) => (
  <span className="inline-flex items-center gap-1 whitespace-nowrap text-xs text-slate-500" data-testid={testId}><Icon className="h-3.5 w-3.5 text-slate-400" />{children}</span>
);

const Shell = ({ site, inactive, children, actions, delay }) => (
  <li data-testid={`site-row-${site.id}`} data-status={site.status} style={{ animationDelay: `${delay}ms` }}
    className={`flex flex-wrap items-center justify-between gap-3 rounded-2xl border p-4 animate-in fade-in slide-in-from-bottom-1 fill-mode-both ${inactive ? 'border-slate-200 bg-slate-50' : 'border-slate-200 bg-white shadow-[0_1px_2px_rgba(15,23,42,0.04),0_8px_24px_rgba(15,23,42,0.04)]'}`}>
    <div className="flex min-w-0 flex-1 basis-64 items-start gap-3">
      <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${inactive ? 'bg-slate-200' : site.is_office ? 'bg-pink-50' : 'bg-teal-50'}`}>
        {site.is_office ? <Building2 className="h-5 w-5 text-pink-600" /> : <MapPin className={`h-5 w-5 ${inactive ? 'text-slate-500' : 'text-teal-700'}`} />}</span>
      <div className="min-w-0 space-y-1">
        <p className="flex flex-wrap items-center gap-2 text-sm font-extrabold text-slate-900">
          <span className="[overflow-wrap:anywhere]" data-testid={`site-row-name-${site.id}`}>{site.name}</span>
          {site.is_office && <span className="rounded-full bg-pink-100 px-2 py-0.5 text-[10px] font-bold text-pink-700">Office</span>}
          {inactive && <span className="rounded-full bg-slate-200 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-slate-600" data-testid={`site-row-chip-${site.id}`}>Inactive</span>}
        </p>
        {site.project_name && <p className="text-xs text-slate-500">{site.project_name}</p>}
        {children}
      </div>
    </div>
    <div className="flex shrink-0 flex-wrap gap-2">{actions}</div>
  </li>
);

const Stats = ({ site }) => (
  <p className="flex flex-wrap gap-x-4 gap-y-1">
    <Stat icon={FileCheck2} testId={`site-row-entries-${site.id}`}>{fmtCount(site.entries)} entries · last {fmtDay(site.last_entry_date)}</Stat>
    {site.unchecked > 0 && <Stat icon={ShieldCheck} testId={`site-row-unchecked-${site.id}`}>{fmtCount(site.unchecked)} not yet checked</Stat>}
    <Stat icon={Camera} testId={`site-row-photos-${site.id}`}>{fmtCount(site.photos.count)} photos · {fmtBytes(site.photos.bytes)}</Stat>
  </p>
);

export const ActiveSiteRow = ({ site, index, onMakeInactive }) => (
  <Shell site={site} delay={index * 40} actions={site.is_office
    ? <span className="rounded-lg bg-slate-100 px-3 py-2 text-xs font-semibold text-slate-500" data-testid={`site-row-office-note-${site.id}`}>Office always stays active</span>
    : <Button variant="outline" size="sm" onClick={() => onMakeInactive(site)} data-testid={`site-make-inactive-${site.id}`}
      className="border-slate-300 text-slate-800 hover:border-rose-300 hover:bg-rose-50 hover:text-rose-800"><Power className="mr-1.5 h-3.5 w-3.5" />Make inactive</Button>}>
    <Stats site={site} />
  </Shell>
);

export const InactiveSiteRow = ({ site, index, onReactivate, onProof, photoBar }) => (
  <Shell site={site} inactive delay={index * 40} actions={<>
    {site.proof_event_id && <Button variant="outline" size="sm" onClick={() => onProof(site.proof_event_id)} data-testid={`site-proof-open-${site.id}`}><ShieldCheck className="mr-1.5 h-3.5 w-3.5" />Proof &amp; statement</Button>}
    <Button size="sm" onClick={() => onReactivate(site)} data-testid={`site-reactivate-${site.id}`} className="bg-teal-700 text-white hover:bg-teal-800"><RotateCcw className="mr-1.5 h-3.5 w-3.5" />Reactivate</Button>
  </>}>
    <p className="text-xs text-slate-600" data-testid={`site-row-since-${site.id}`}>Inactive since {fmtDay(site.inactivated_at)}{site.inactivated_by_name ? ` · by ${site.inactivated_by_name}` : ''}</p>
    {site.status_reason && <p className="text-xs italic text-slate-500 [overflow-wrap:anywhere]">“{site.status_reason}”</p>}
    <Stats site={site} />
    <p className="text-xs font-semibold text-slate-600" data-testid={`site-row-after-${site.id}`}>View only: nayi entry band hai{site.entries_after_inactive > 0 ? ` · ${fmtCount(site.entries_after_inactive)} entries pehle ke niyam me inactive ke baad judi thin` : ''}</p>
    {photoBar && <SitePhotoBar site={site} {...photoBar} />}
  </Shell>
);

export const HistoryList = ({ events, onProof }) => (
  <ul className="divide-y divide-slate-100 overflow-hidden rounded-2xl border border-slate-200 bg-white" data-testid="site-status-history">
    {events.map(event => { const [word, tone] = EVENT_WORDS[event.kind] || [event.kind, 'text-slate-700 bg-slate-50 border-slate-200']; const photo = event.kind.startsWith('photo'); return (
      <li key={event.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-3" data-testid={`site-history-${event.id}`}>
        <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide ${tone}`}>{word}</span>
        <span className="min-w-0 flex-1 basis-48 text-sm">
          <span className="font-bold text-slate-900">{event.site_name}</span>
          <span className="text-slate-500"> · {fmtWhen(event.at)} · {event.by_name}</span>
          {event.reason && <span className="block text-xs italic text-slate-500 [overflow-wrap:anywhere]">“{event.reason}”</span>}
        </span>
        {photo ? <span className="text-xs tabular-nums text-slate-500" data-testid={`site-history-photos-${event.id}`}>{photoEventText(event)}</span> : <>
          <span className="text-xs tabular-nums text-slate-500">{fmtCount(event.numbers_checked)} numbers compared</span>
          <Button variant="ghost" size="sm" onClick={() => onProof(event.id)} data-testid={`site-history-proof-${event.id}`}>Proof</Button></>}
      </li>); })}
  </ul>
);
