import React from 'react';
import { Link } from 'react-router-dom';
import { ChevronRight } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { canVisitPage } from '../../services/pagePolicies';

// A titled block of report links grouped in columns; each link opens its elite view on the owning page (permission-filtered).
const ReportRow = ({ code, name, hint, to, prefix }) => (
  <li>
    <Link to={to} data-testid={`${prefix}-report-${code}`}
      className="group flex items-center gap-3 px-4 py-3 min-w-0 hover:bg-slate-50 transition-colors duration-150 focus-visible:outline-none focus-visible:bg-slate-50">
      <span className="font-mono text-[10px] font-bold tracking-wider text-slate-500 border border-slate-200 rounded px-1.5 py-0.5 shrink-0 min-w-[3rem] text-center">{code}</span>
      <span className="min-w-0 flex-1">
        <span className="block text-sm font-semibold text-slate-900 truncate">{name}</span>
        <span className="block text-xs text-slate-500 line-clamp-2">{hint}</span>
      </span>
      <ChevronRight size={16} className="text-slate-400 shrink-0 transition-transform duration-150 group-hover:translate-x-0.5" />
    </Link>
  </li>
);

// A report marked { companyWide: true } needs company-wide access; site-scoped users never see its link.
const siteScoped = user => !user?.is_owner && !user?.is_admin && user?.assigned_site_ids?.length > 0;

export const ReportLinksSection = ({ prefix, eyebrow, title, note, groups: all, children = null }) => {
  const { user } = useAuth();
  const visible = r => canVisitPage(user, r[3]) && !(r[4]?.companyWide && siteScoped(user));
  const groups = all.map(g => ({ ...g, reports: g.reports.filter(visible) })).filter(g => g.reports.length);
  if (!groups.length) return null;
  return (
    <section className="my-5 bg-white border border-slate-200/90 rounded-2xl overflow-hidden" data-testid={`${prefix}-reports-section`}>
      <header className="flex flex-wrap items-end justify-between gap-2 px-5 pt-5 pb-4 border-b border-slate-200/90">
        <div>
          <p className="text-[11px] font-bold uppercase tracking-wider text-teal-700">{eyebrow}</p>
          <h2 className="text-base md:text-lg font-extrabold tracking-tight text-slate-900">{title}</h2>
        </div>
        <p className="text-xs text-slate-500" data-testid={`${prefix}-reports-count`}>{groups.reduce((n, g) => n + g.reports.length, 0)} reports · {note}</p>
      </header>
      {children}
      <div className="grid grid-cols-1 lg:grid-cols-3 divide-y lg:divide-y-0 lg:divide-x divide-slate-200/90">
        {groups.map(({ id, title: name, icon: Icon, accent, reports }) => (
          <div key={id} className="min-w-0" data-testid={`${prefix}-group-${id}`}>
            <h3 className="flex items-center gap-2 px-4 pt-4 pb-2 text-xs font-bold uppercase tracking-wider text-slate-700">
              <span className={`inline-flex items-center justify-center w-7 h-7 rounded-lg border ${accent}`}><Icon size={15} /></span>{name}
            </h3>
            <ul className="pb-2">{reports.map(([code, report, hint, to]) => <ReportRow key={code} code={code} name={report} hint={hint} to={to} prefix={prefix} />)}</ul>
          </div>
        ))}
      </div>
    </section>
  );
};
