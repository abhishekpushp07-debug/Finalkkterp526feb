/**
 * Payment & Dues KPI Drilldown Modals
 * Handles: payment_by_type, payment_all, dues_by_type
 * Theme: Cyan (payments) / Red (dues) ledger personality
 */
import React from 'react';
import {
  fmt, useKpiDrilldown, ModalShell, ModalHeader, GrandTotalCards,
  DateRow, SearchBar, ExportBar, ColumnHeader, GroupAccordion,
  DrillPanel, ReconFooter, LoadingState, EmptyState
} from './DrilldownShared';

// ═══ Payment Ledger by Party Type ═══
export const PaymentByTypeModal = ({ kpi, onClose, token, period }) => {
  const partyType = kpi.drilldown_party_type || '';
  const h = useKpiDrilldown('payment_by_type', token, period, { party_type: partyType });
  const g = h.config.gradient || ['#0891b2', '#0e7490'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="💳" title={h.config.title || 'Payment Ledger'} subtitle={`KPI #${kpi.no} · Payments · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search party..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            <ColumnHeader columns={h.columns} gradient={g} />
            <GroupAccordion groups={h.filteredGroups} columns={h.columns} gradient={g} expanded={h.expanded} toggle={h.toggle} onRowClick={h.setDrill} />
            <ReconFooter grandTotals={h.grandTotals} config={h.config} filteredGroups={h.filteredGroups} selSites={h.selSites} periodStr={h.periodStr} />
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};

// ═══ All Payment Ledger ═══
export const PaymentAllModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('payment_all', token, period);
  const g = h.config.gradient || ['#0891b2', '#0e7490'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="💳" title="All Payment Ledger" subtitle={`KPI #${kpi.no} · Payments · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search party..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            <ColumnHeader columns={h.columns} gradient={g} />
            <GroupAccordion groups={h.filteredGroups} columns={h.columns} gradient={g} expanded={h.expanded} toggle={h.toggle} onRowClick={h.setDrill} />
            <ReconFooter grandTotals={h.grandTotals} config={h.config} filteredGroups={h.filteredGroups} selSites={h.selSites} periodStr={h.periodStr} />
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};

// ═══ Supplier Outstanding Ledger ═══
export const DuesByTypeModal = ({ kpi, onClose, token, period }) => {
  const partyType = kpi.drilldown_party_type || 'supplier';
  const h = useKpiDrilldown('dues_by_type', token, period, { party_type: partyType });
  const g = h.config.gradient || ['#dc2626', '#b91c1c'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="⚠️" title={h.config.title || 'Outstanding Ledger'} subtitle={`KPI #${kpi.no} · Dues · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search party..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            <ColumnHeader columns={h.columns} gradient={g} />
            <GroupAccordion groups={h.filteredGroups} columns={h.columns} gradient={g} expanded={h.expanded} toggle={h.toggle} onRowClick={h.setDrill} />
            {/* Outstanding summary */}
            <div style={{ borderRadius: 14, background: 'linear-gradient(135deg,#fef2f2,#fde8e8)', border: '2px solid #fecaca', padding: '14px 16px', marginTop: 12 }}>
              <p style={{ fontSize: 10, fontWeight: 800, color: '#991b1b', margin: '0 0 6px', textTransform: 'uppercase', letterSpacing: '0.08em' }}>Outstanding Summary</p>
              <p style={{ fontFamily: '"SF Mono","Fira Code",monospace', fontSize: 11, color: '#dc2626', margin: 0 }}>Outstanding = Opening Balance + Bills − Payments</p>
            </div>
            <ReconFooter grandTotals={h.grandTotals} config={h.config} filteredGroups={h.filteredGroups} selSites={h.selSites} periodStr={h.periodStr} />
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};
