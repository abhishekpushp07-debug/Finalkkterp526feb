import React from 'react';
import { ChevronDown, ChevronRight } from 'lucide-react';
import { formatCurrency } from '../../../../services/api';
import { PARTY_TYPE } from './scReportKit';
import { ThekaReportCard } from './ThekaReportCard';
import { ScStatementButtons } from './ScStatementButtons';

const Fig = ({ label, value, tone = 'text-slate-900', testId }) => (
  <div className="min-w-0" data-testid={testId}>
    <p className="truncate text-[10px] font-bold uppercase tracking-wide text-slate-500">{label}</p>
    <p className={`truncate text-sm font-extrabold tabular-nums ${tone}`}>{value}</p>
  </div>
);

// One contractor: own ledger position (paid lives only here), theka totals, then a card for every theka.
// ranged: a From date is set, so ledger bills / paid are for the period while held / payable / balance stay as of To.
export const ContractorSegment = ({ c, open, onToggle, ranged, period, siteIds }) => {
  const l = c.ledger;
  const sites = new Set(c.thekas.map(t => t.site_id)).size;
  return (
    <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white" data-testid={`sc-report-contractor-${c.party_id}`}>
      <button type="button" onClick={onToggle} data-testid={`sc-report-contractor-toggle-${c.party_id}`}
        className="flex w-full items-center justify-between gap-3 px-4 py-3.5 text-left transition-colors duration-150 hover:bg-emerald-50/50">
        <span className="flex min-w-0 items-center gap-2">{open ? <ChevronDown className="h-5 w-5 shrink-0 text-emerald-700" /> : <ChevronRight className="h-5 w-5 shrink-0 text-slate-400" />}
          <span className="min-w-0"><span className="block truncate text-base font-black text-slate-900">{c.party_name}</span>
            <span className="block text-xs text-slate-500">{PARTY_TYPE[c.party_type] || c.party_type || 'Subcontractor'} · {c.thekas.length} subcontracts · {sites} site{sites > 1 ? 's' : ''}{c.hidden > 0 && ` · ${c.hidden} subcontracts filter se chhupe`}</span></span></span>
        <span className="shrink-0 text-right"><span className="block text-[10px] font-bold uppercase tracking-wide text-slate-500">Balance</span>
          <span className="block text-lg font-black tabular-nums text-slate-900" data-testid={`sc-report-balance-${c.party_id}`}>{l ? formatCurrency(l.balance) : '—'}</span></span>
      </button>
      <div className="grid grid-cols-2 gap-3 border-t border-slate-100 bg-slate-50/70 px-4 py-3 sm:grid-cols-3 lg:grid-cols-6" data-testid={`sc-report-ledger-${c.party_id}`}>
        <Fig label={ranged ? 'Bills (is period)' : 'Sab bills (ledger)'} value={l ? formatCurrency(l.billed) : '—'} testId={`sc-report-l-billed-${c.party_id}`} />
        <Fig label={ranged ? 'Paid (is period)' : 'Paid'} value={l ? formatCurrency(l.paid) : '—'} tone="text-emerald-800" testId={`sc-report-l-paid-${c.party_id}`} />
        <Fig label="Retention roka" value={l ? formatCurrency(l.retention_held) : '—'} tone="text-amber-700" testId={`sc-report-l-held-${c.party_id}`} />
        <Fig label="Payable now" value={l ? formatCurrency(l.payable_now) : '—'} tone="text-rose-700" testId={`sc-report-l-payable-${c.party_id}`} />
        <Fig label="Advance" value={l ? formatCurrency(l.advance) : '—'} testId={`sc-report-l-advance-${c.party_id}`} />
        <Fig label="Subcontract ki kimat" value={formatCurrency(c.totals.kimat)} testId={`sc-report-t-kimat-${c.party_id}`} />
        <Fig label="Subcontract bills (net)" value={formatCurrency(c.totals.bill_net)} testId={`sc-report-t-net-${c.party_id}`} />
        <Fig label="Katauti" value={formatCurrency(c.totals.katauti)} tone="text-rose-700" testId={`sc-report-t-katauti-${c.party_id}`} />
        <Fig label="Subcontract retention roka" value={formatCurrency(c.totals.retention_held)} tone="text-amber-700" testId={`sc-report-t-held-${c.party_id}`} />
        <Fig label="Baaki (kimat − bill)" value={formatCurrency(c.totals.baaki)} testId={`sc-report-t-baaki-${c.party_id}`} />
        <Fig label="Bina-bill entries" value={`${formatCurrency(c.totals.unbilled)} (${c.totals.unbilled_count})`} tone={c.totals.unbilled_count ? 'text-amber-700' : 'text-slate-900'} testId={`sc-report-t-unbilled-${c.party_id}`} />
      </div>
      <ScStatementButtons partyId={c.party_id} partyName={c.party_name} period={period} siteIds={siteIds} />
      {open && <div className="grid gap-3 border-t border-slate-100 p-4 xl:grid-cols-2" data-testid={`sc-report-thekas-${c.party_id}`}>{c.thekas.map(t => <ThekaReportCard key={t.id} t={t} />)}</div>}
    </section>
  );
};
