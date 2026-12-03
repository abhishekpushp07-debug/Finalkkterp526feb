// Settings > Client Portal > Monthly pack: the Owner's card of the newest pack: every page with its first figures, as printed.
import React from 'react';
import { FileText } from 'lucide-react';

const MAIL = { sent: 'Mail gayi', failed: 'Mail nahi gayi', sending: 'Mail ja rahi hai' };

const shown = (value, kind) => {
  if (typeof value !== 'number') return value ?? '—';
  if (kind === 'money' || kind === 'money2') return `${value < 0 ? '-' : ''}₹${Math.abs(value).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  if (kind === 'pct') return `${value.toLocaleString('en-IN', { maximumFractionDigits: 2 })}%`;
  return value.toLocaleString('en-IN', { maximumFractionDigits: 3 });
};

export const PackSummary = ({ client, p }) => (
  <div className="rounded-xl border border-teal-200 bg-teal-50/40 p-3" data-testid={`pack-summary-${client.id}`}>
    <div className="flex flex-wrap items-center justify-between gap-2">
      <p className="flex items-center text-sm font-bold text-slate-900"><FileText className="mr-1.5 h-4 w-4 text-teal-700" />{p.month_words} ka pack · {p.reports.length} reports</p>
      <span className={`text-xs font-semibold ${p.mail?.status === 'failed' ? 'text-rose-700' : 'text-teal-800'}`} data-testid={`pack-summary-mail-${client.id}`}>
        {p.mail ? `${MAIL[p.mail.status] || p.mail.status} · ${p.mail.to}` : 'Mail nahi bheji'}
      </span>
    </div>
    <p className="mt-0.5 text-xs text-slate-600" data-testid={`pack-summary-sites-${client.id}`}>{p.sites.join(', ')}</p>
    <div className="mt-2 grid gap-2 sm:grid-cols-2">
      {p.summary.map((s, i) => (
        <div key={`${s.title}-${i}`} className="rounded-lg border border-slate-200 bg-white px-2.5 py-2" data-testid={`pack-summary-page-${client.id}-${i}`}>
          <p className="truncate text-xs font-semibold text-slate-800" title={s.title}>{s.title}</p>
          {s.figures.length ? s.figures.map(f => (
            <p key={f.label} className="flex justify-between gap-2 text-[11px] text-slate-600"><span className="truncate">{f.label}</span><span className="font-mono text-slate-900">{shown(f.value, f.kind)}</span></p>
          )) : <p className="text-[11px] text-slate-400">Is page par sirf table hai.</p>}
        </div>
      ))}
    </div>
    {p.visible === false && <p className="mt-2 text-xs font-semibold text-rose-700" data-testid={`pack-summary-hidden-${client.id}`}>Client ko yeh pack abhi nahi dikh raha: iski koi report ab Off hai, ya site badli, ya pack Off hai. Pack dobara banaiye.</p>}
    {p.skipped.length > 0 && <p className="mt-2 text-xs font-semibold text-amber-800" data-testid={`pack-summary-skipped-${client.id}`}>Pack me nahi aayi: {p.skipped.join('; ')}</p>}
  </div>
);
