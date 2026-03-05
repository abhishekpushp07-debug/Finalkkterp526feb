/**
 * Revenue KPI Drilldown Modals
 * Handles: revenue_gross, revenue_retention, revenue_net, revenue_gst, revenue_tds, revenue_other_ded
 * Theme: Green/Emerald/Amber receipt-book personality
 */
import React from 'react';
import {
  fmt, useKpiDrilldown, ModalShell, ModalHeader, GrandTotalCards,
  DateRow, SearchBar, ExportBar, ColumnHeader, GroupAccordion,
  DrillPanel, ReconFooter, LoadingState, EmptyState, StatusTag
} from './DrilldownShared';

// ═══ Receipt Ledger — Gross Govt Receipts ═══
export const RevenueGrossModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('revenue_gross', token, period);
  const g = h.config.gradient || ['#059669', '#047857'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="🧾" title="Receipt Ledger — Gross Govt Receipts" subtitle={`KPI #${kpi.no} · Revenue · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}>
          <SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search by RA bill..." />
        </div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            <ColumnHeader columns={h.columns} gradient={g} />
            <GroupAccordion groups={h.filteredGroups} columns={h.columns} gradient={g} expanded={h.expanded} toggle={h.toggle} onRowClick={h.setDrill} />
            <ReconFooter grandTotals={h.grandTotals} config={h.config} filteredGroups={h.filteredGroups} selSites={h.selSites} periodStr={h.periodStr} />
            <p style={{ textAlign: 'center', fontSize: 8, color: '#cbd5e1', textTransform: 'uppercase', letterSpacing: '0.1em', padding: '12px 0 4px' }}>{h.periodStr} · Revenue</p>
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};

// ═══ Retention Money Tracker ═══
export const RevenueRetentionModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('revenue_retention', token, period);
  const g = h.config.gradient || ['#d97706', '#b45309'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="🔒" title="Retention Money Tracker" subtitle={`KPI #${kpi.no} · Revenue · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search RA bill..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            <ColumnHeader columns={h.columns} gradient={g} />
            <GroupAccordion groups={h.filteredGroups} columns={h.columns} gradient={g} expanded={h.expanded} toggle={h.toggle} onRowClick={h.setDrill} />
            {/* Retention-specific: aging summary */}
            {h.filteredGroups.length > 0 && (
              <div style={{ borderRadius: 14, background: 'linear-gradient(135deg,#fffbeb,#fef3c7)', border: '2px solid #fde68a', padding: '14px 16px', marginTop: 12 }}>
                <p style={{ fontSize: 10, fontWeight: 800, color: '#92400e', margin: '0 0 6px', textTransform: 'uppercase', letterSpacing: '0.08em' }}>Retention Aging Overview</p>
                <div style={{ display: 'flex', gap: 16 }}>
                  {['RECENT', 'AGING', 'OVERDUE'].map(label => {
                    const count = h.filteredGroups.reduce((s, g) => s + (g.rows || []).filter(r => r.status === label).length, 0);
                    return (
                      <div key={label} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                        <StatusTag label={label} />
                        <span style={{ fontSize: 12, fontWeight: 900, color: '#78350f' }}>{count}</span>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
            <ReconFooter grandTotals={h.grandTotals} config={h.config} filteredGroups={h.filteredGroups} selSites={h.selSites} periodStr={h.periodStr} />
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};

// ═══ Net Receipt Ledger ═══
export const RevenueNetModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('revenue_net', token, period);
  const g = h.config.gradient || ['#059669', '#047857'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="💰" title="Net Receipt Ledger — After All Deductions" subtitle={`KPI #${kpi.no} · Revenue · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            <ColumnHeader columns={h.columns} gradient={g} />
            <GroupAccordion groups={h.filteredGroups} columns={h.columns} gradient={g} expanded={h.expanded} toggle={h.toggle} onRowClick={h.setDrill} />
            {/* Net Revenue formula */}
            <div style={{ borderRadius: 14, background: '#0f172a', padding: '14px 16px', border: '2px solid #1e293b', marginTop: 12 }}>
              <p style={{ fontSize: 9, color: 'rgba(255,255,255,0.4)', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 6px' }}>Formula</p>
              <p style={{ fontFamily: '"SF Mono","Fira Code",monospace', fontSize: 11, color: '#34d399', margin: 0 }}>Net Receipt = Gross − TDS − GST − Retention − Other</p>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, marginTop: 8 }}>
                {h.grandTotals.map((gt, i) => (
                  <div key={i}><p style={{ fontSize: 9, color: 'rgba(255,255,255,0.45)', margin: '0 0 2px' }}>{gt.label}</p><p style={{ fontSize: 14, fontWeight: 900, color: '#fde68a', margin: 0 }}>{gt.type === 'currency' ? fmt(gt.value) : gt.value}</p></div>
                ))}
              </div>
            </div>
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};

// ═══ GST / TDS / Other Deduction Detail ═══
export const RevenueDeductionModal = ({ kpi, onClose, token, period }) => {
  const deductionType = kpi.drilldown_type; // revenue_gst, revenue_tds, revenue_other_ded
  const icons = { revenue_gst: '🏛️', revenue_tds: '🏛️', revenue_other_ded: '📋' };
  const labels = { revenue_gst: 'GST', revenue_tds: 'TDS', revenue_other_ded: 'Other' };
  const h = useKpiDrilldown(deductionType, token, period, { source_key: deductionType });
  const g = h.config.gradient || ['#2563eb', '#1d4ed8'];
  const label = labels[deductionType] || 'Deduction';
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon={icons[deductionType] || '📋'} title={`${label} Deduction Detail`} subtitle={`KPI #${kpi.no} · Revenue · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            <ColumnHeader columns={h.columns} gradient={g} />
            <GroupAccordion groups={h.filteredGroups} columns={h.columns} gradient={g} expanded={h.expanded} toggle={h.toggle} onRowClick={h.setDrill} />
            <div style={{ borderRadius: 14, background: 'linear-gradient(135deg,#eff6ff,#dbeafe)', border: '2px solid #93c5fd', padding: '14px 16px', marginTop: 12 }}>
              <p style={{ fontSize: 10, fontWeight: 800, color: '#1e40af', margin: '0 0 4px', textTransform: 'uppercase', letterSpacing: '0.08em' }}>Govt Deduction Note</p>
              <p style={{ fontSize: 10, color: '#475569', margin: 0 }}>{label} deducted by government from gross receipts. This is a permanent expense — counted in "Other Cost to Company".</p>
            </div>
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};
