/**
 * Analysis, Income, Material & Salary KPI Drilldown Modals
 * Handles: analysis_bill_pct, income_total, income_by_source, material_rates, salary_all
 * Theme: Teal (analysis) / Green (income) / Slate (material) / Purple (salary)
 */
import React from 'react';
import {
  fmt, useKpiDrilldown, ModalShell, ModalHeader, GrandTotalCards,
  DateRow, SearchBar, ExportBar, ColumnHeader, GroupAccordion,
  DrillPanel, ReconFooter, LoadingState, EmptyState, StatusTag, getStatusStyle
} from './DrilldownShared';

// ═══ Bill Efficiency Analysis — Site Comparison ═══
export const AnalysisBillPctModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('analysis_bill_pct', token, period);
  const g = h.config.gradient || ['#0d9488', '#0f766e'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="📉" title="Bill Efficiency Analysis — Site Comparison" subtitle={`KPI #${kpi.no} · Analysis · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search site..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            {/* Efficiency cards with bars */}
            {h.filteredGroups.map((group, gi) => {
              const statusStyle = group.status_label ? getStatusStyle(group.status_label) : null;
              const color = statusStyle?.color || '#0d9488';
              const pctVal = parseFloat(group.subtotals?.pct || '0');
              const barColor = pctVal > 100 ? '#dc2626' : pctVal > 90 ? '#d97706' : pctVal > 70 ? '#0d9488' : '#059669';
              return (
                <div key={gi} data-testid={`drilldown-group-${gi}`} style={{ borderRadius: 14, background: '#fff', border: `1px solid ${color}25`, borderLeft: `4px solid ${barColor}`, padding: '12px 14px', marginBottom: 8, boxShadow: '0 2px 6px rgba(0,0,0,0.03)' }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <div style={{ width: 24, height: 24, borderRadius: 7, background: barColor, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 10, fontWeight: 900, color: '#fff' }}>{gi + 1}</div>
                      <p style={{ fontSize: 12, fontWeight: 800, color: '#0f172a', margin: 0 }}>{group.label}</p>
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <span style={{ fontSize: 16, fontWeight: 900, color: barColor }}>{group.subtotals?.pct}</span>
                      <StatusTag label={group.status_label} />
                    </div>
                  </div>
                  {/* Efficiency bar */}
                  <div style={{ height: 8, borderRadius: 4, background: '#f1f5f9', overflow: 'hidden' }}>
                    <div style={{ height: '100%', width: `${Math.min(100, pctVal)}%`, borderRadius: 4, background: `linear-gradient(90deg,${barColor},${barColor}aa)`, transition: 'width 0.7s' }} />
                  </div>
                  {group.rows?.[0] && (
                    <div onClick={() => h.setDrill(group.rows[0])} style={{ display: 'flex', justifyContent: 'space-between', marginTop: 6, padding: '4px 0', cursor: 'pointer' }}>
                      <span style={{ fontSize: 9, color: '#64748b' }}>Bills: <strong>{group.rows[0].bills}</strong></span>
                      <span style={{ fontSize: 9, color: '#64748b' }}>Receipt: <strong>{group.rows[0].receipt}</strong></span>
                    </div>
                  )}
                </div>
              );
            })}
            {/* Efficiency guide */}
            <div style={{ borderRadius: 14, background: '#f0fdfa', border: '2px solid #ccfbf1', padding: '14px 16px', marginTop: 8 }}>
              <p style={{ fontSize: 10, fontWeight: 800, color: '#0f766e', margin: '0 0 6px', textTransform: 'uppercase', letterSpacing: '0.08em' }}>Efficiency Guide</p>
              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                {[['< 70%', 'EFFICIENT', '#059669'], ['70-90%', 'NORMAL', '#d97706'], ['90-100%', 'TIGHT', '#ea580c'], ['> 100%', 'OVER-BILLED', '#dc2626']].map(([range, label, c]) => (
                  <span key={label} style={{ fontSize: 9, color: c, fontWeight: 700 }}>{range} = {label}</span>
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

// ═══ Other Income Ledger ═══
export const IncomeTotalModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('income_total', token, period);
  const g = h.config.gradient || ['#059669', '#047857'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="💵" title="Other Income Ledger — All Sources" subtitle={`KPI #${kpi.no} · Income · ${h.periodStr}`} gradient={g} onClose={onClose}>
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
            <ReconFooter grandTotals={h.grandTotals} config={h.config} filteredGroups={h.filteredGroups} selSites={h.selSites} periodStr={h.periodStr} />
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};

// ═══ Other Income — By Source ═══
export const IncomeBySourceModal = ({ kpi, onClose, token, period }) => {
  const sourceKey = kpi.drilldown_source_key || '';
  const h = useKpiDrilldown('income_by_source', token, period, { source_key: sourceKey });
  const g = h.config.gradient || ['#059669', '#047857'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="💵" title={h.config.title || 'Other Income — By Source'} subtitle={`KPI #${kpi.no} · Income · ${h.periodStr}`} gradient={g} onClose={onClose}>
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
            <ReconFooter grandTotals={h.grandTotals} config={h.config} filteredGroups={h.filteredGroups} selSites={h.selSites} periodStr={h.periodStr} />
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};

// ═══ Material Rate Book ═══
export const MaterialRatesModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('material_rates', token, period);
  const g = h.config.gradient || ['#64748b', '#475569'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="🧱" title="Material Rate Book — Latest Prices" subtitle={`KPI #${kpi.no} · Materials · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search material..." /></div>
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
