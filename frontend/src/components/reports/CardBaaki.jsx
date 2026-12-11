import React, { useEffect, useState } from 'react';
import { ChevronRight, Scale } from 'lucide-react';
import axios from '../../services/managedAxios';
import { formatDate } from '../../services/api';
import { formatReportMoney as formatCurrency } from '../../services/reportMoney';
import { ScopedControl } from '../access/ScopedControl';
import { ReportModal } from '../ReportModal.jsx';

const LOCAL = { action: 'local' };

// Baaki lines of the cards on screen (party ledgers, shuru se aaj tak). Read apart from the card, so the card opens as fast as before.
// asOf = the card's last day (default today); sites = the Site Filter's sites: Baaki and the Cumulative due stand on those.
export const useCardBaaki = (allowed, asOf, sites = '') => {
  const [info, setInfo] = useState(null);
  useEffect(() => {
    if (!allowed) { setInfo(null); return undefined; }
    let alive = true;
    setInfo(null);
    axios.get('/api/simple-reports/company/baaki-lines', { params: { ...(asOf ? { as_of: asOf } : {}), ...(sites ? { sites } : {}) } })
      .then(r => { if (alive) setInfo(r.data); }).catch(() => { if (alive) setInfo(null); });
    return () => { alive = false; };
  }, [allowed, asOf, sites]);
  return info;
};

const lines = c => [
  { key: 'supplier', label: 'Supplier ka baaki', value: c.supplier.dues, sub: c.supplier.advance ? `Advance ${formatCurrency(c.supplier.advance)}` : '' },
  { key: 'salary', label: 'Salary baaki', value: c.salary.dues },
  { key: 'lender', label: 'Lender: mool baaki', value: c.lender.principal_due || 0, sub: `Byaaj baaki ${formatCurrency(c.lender.interest_due || 0)}` },
  { key: 'others', label: 'Baaki individuals ka baaki', value: c.others.dues, sub: c.others.advance ? `Advance ${formatCurrency(c.others.advance)}` : `${c.others.types.length} type` },
];
const hasAny = c => !!c && [c.supplier.dues, c.supplier.advance, c.salary.dues, c.salary.advance, c.lender.dues, c.lender.advance, c.others.dues, c.others.advance].some(v => v > 0);

// The dashed "sirf jaankari" block on a Current Status card. Tapping it opens the breakdown behind it.
export const CardBaakiBlock = ({ info, siteId = null, onOpen, testId }) => {
  const c = info && (siteId ? info.sites[siteId] : info.company);
  if (!hasAny(c)) return null;
  return (
    <ScopedControl as="button" policy={LOCAL} type="button" onClick={onOpen} data-testid={testId} data-print-keep=""
      className="mt-3 ml-2.5 block w-[calc(100%-10px)] min-w-0 rounded-xl border border-dashed border-slate-400 bg-slate-50 px-3 py-2.5 text-left transition-colors duration-150 hover:bg-slate-100">
      <span className="mb-2 flex flex-wrap items-center gap-x-2 gap-y-1">
        <Scale className="h-3 w-3 shrink-0 text-slate-500" />
        <span className="text-[9px] font-extrabold uppercase tracking-widest text-slate-600">Baaki</span>
        <span className="rounded border border-slate-300 bg-white px-1.5 py-0.5 text-[8px] font-extrabold uppercase tracking-wider text-slate-500">Sirf jaankari · jod mein nahi</span>
        <span className="text-[9px] font-semibold text-slate-500" data-testid={`${testId}-as-of`}>Shuru se {formatDate(info.as_of)} tak</span>
        <ChevronRight className="ml-auto h-3 w-3 shrink-0 text-slate-400" />
      </span>
      <span className="grid min-w-0 grid-cols-2 gap-x-3 gap-y-2 sm:grid-cols-4">
        {lines(c).map(line => (
          <span key={line.key} className="block min-w-0">
            <span className="block text-[9px] font-semibold uppercase tracking-wider text-slate-500">{line.label}</span>
            <span className="block text-xs font-extrabold text-slate-800" data-testid={`${testId}-${line.key}`}>{formatCurrency(line.value)}</span>
            {line.sub && <span className="block text-[10px] text-slate-500" data-testid={`${testId}-${line.key}-sub`}>{line.sub}</span>}
          </span>
        ))}
      </span>
    </ScopedControl>
  );
};

const People = ({ rows, testId, lender }) => (
  <table className="w-full text-sm" data-testid={testId}>
    <tbody>
      {rows.slice(0, 300).map((p, i) => (
        <tr key={`${p.name}-${i}`} className="border-b border-slate-100 last:border-0">
          <td className="py-1.5 pr-3 text-slate-800">{p.name}</td>
          {lender && <td className="py-1.5 pr-3 text-right text-xs tabular-nums text-slate-500">{p.status < 0 ? `mool ${formatCurrency(p.principal_due || 0)} · byaaj ${formatCurrency(p.interest_due || 0)}` : ''}</td>}
          <td className={`py-1.5 text-right font-bold tabular-nums ${p.status < 0 ? 'text-rose-700' : 'text-emerald-700'}`}>{formatCurrency(p.baaki)} {p.status < 0 ? 'dena' : 'advance'}</td>
        </tr>))}
      {!rows.length && <tr><td className="py-3 text-slate-500">Koi baaki nahi.</td></tr>}
    </tbody>
  </table>
);

const Section = ({ title, total, children, testId }) => (
  <section className="space-y-2 rounded-xl border border-slate-200 p-3" data-testid={testId}>
    <p className="flex flex-wrap items-baseline justify-between gap-2 text-sm font-bold text-slate-800"><span>{title}</span><span className="tabular-nums">{total}</span></p>
    {children}
  </section>
);

// What is behind one card's baaki: each line with its individuals; the other types one by one.
export const CardBaakiModal = ({ info, open, siteId = null, title, onClose }) => {
  const c = info && (siteId ? info.sites[siteId] : info.company);
  if (!open || !c) return null;
  return (
    <ReportModal open onClose={onClose} size="xl" drillArea="status" testId="card-baaki-modal" title={`Baaki · ${title}`} subtitle={`Shuru se ${formatDate(info.as_of)} tak · ${info.note}`}>
      <div className="space-y-3">
        <Section title="Supplier" total={`${formatCurrency(c.supplier.dues)} dena · ${formatCurrency(c.supplier.advance)} advance`} testId="card-baaki-supplier"><People rows={c.supplier.people} testId="card-baaki-supplier-people" /></Section>
        <Section title="Staff (salary baaki)" total={`${formatCurrency(c.salary.dues)} dena`} testId="card-baaki-salary"><People rows={c.salary.people} testId="card-baaki-salary-people" /></Section>
        <Section title="Lender" total={`mool ${formatCurrency(c.lender.principal_due || 0)} · byaaj ${formatCurrency(c.lender.interest_due || 0)}`} testId="card-baaki-lender"><People rows={c.lender.people} lender testId="card-baaki-lender-people" /></Section>
        {c.others.types.map(t => (
          <Section key={t.party_type} title={t.label} total={`${formatCurrency(t.dues)} dena${t.advance ? ` · ${formatCurrency(t.advance)} advance` : ''}`} testId={`card-baaki-type-${t.party_type}`}>
            <People rows={t.people} testId={`card-baaki-type-${t.party_type}-people`} />
          </Section>))}
      </div>
    </ReportModal>
  );
};
