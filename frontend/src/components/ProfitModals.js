/**
 * Profit KPI Drilldown Modals
 * Handles: profit_gross, profit_gross_pct, profit_net, profit_net_pct
 * Theme: Amber/Gold P&L personality with PROFIT/LOSS tags
 */
import React from 'react';
import {
  fmt, useKpiDrilldown, ModalShell, ModalHeader, GrandTotalCards,
  DateRow, SearchBar, ExportBar, DrillPanel, ReconFooter, LoadingState, EmptyState, StatusTag, getStatusStyle
} from './DrilldownShared';

const ProfitGroupCard = ({ group, gi, columns, gradient, onRowClick }) => {
  const isProfit = group.status_label === 'PROFIT';
  const color = isProfit ? '#059669' : '#dc2626';
  const bgGrad = isProfit ? 'linear-gradient(145deg,#f0fdf4,#dcfce7)' : 'linear-gradient(145deg,#fef2f2,#fde8e8)';
  const borderColor = isProfit ? '#bbf7d0' : '#fecaca';
  const subEntries = group.subtotals ? Object.entries(group.subtotals) : [];
  const margin = group.subtotals?.margin || '0%';
  const marginVal = parseFloat(margin);

  return (
    <div data-testid={`drilldown-group-${gi}`} style={{ borderRadius: 14, background: bgGrad, border: `2px solid ${borderColor}`, borderLeft: `5px solid ${color}`, padding: '14px', marginBottom: 10, boxShadow: `0 4px 12px ${color}08` }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={{ width: 28, height: 28, borderRadius: 8, background: color, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 12, fontWeight: 900, color: '#fff' }}>{gi + 1}</div>
          <div>
            <p style={{ fontSize: 13, fontWeight: 800, color: '#0f172a', margin: 0 }}>{group.label}</p>
            <div style={{ display: 'flex', gap: 10, marginTop: 3 }}>
              {subEntries.map(([k, v]) => (
                <span key={k} style={{ fontSize: 9, color: '#64748b' }}>{k}: <strong style={{ color }}>{v}</strong></span>
              ))}
            </div>
          </div>
        </div>
        <StatusTag label={group.status_label} />
      </div>
      {/* Margin progress bar */}
      <div style={{ marginBottom: 8 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 3 }}>
          <span style={{ fontSize: 9, fontWeight: 700, color: '#64748b' }}>Margin</span>
          <span style={{ fontSize: 11, fontWeight: 900, color }}>{margin}</span>
        </div>
        <div style={{ height: 6, borderRadius: 3, background: `${color}15`, overflow: 'hidden' }}>
          <div style={{ height: '100%', width: `${Math.min(100, Math.abs(marginVal))}%`, borderRadius: 3, background: color, transition: 'width 0.7s' }} />
        </div>
      </div>
      {/* P&L row */}
      {group.rows?.map((row, ri) => (
        <div key={ri} onClick={() => onRowClick?.(row)} style={{ display: 'grid', gridTemplateColumns: columns.map(c => c.width || '1fr').join(' '), gap: 4, padding: '8px 4px', cursor: 'pointer', background: 'rgba(255,255,255,0.7)', borderRadius: 8, border: `1px solid ${borderColor}` }}>
          {columns.map((col, ci) => (
            <div key={ci} style={{ textAlign: 'center' }}>
              <p style={{ fontSize: 8, color: '#94a3b8', margin: '0 0 2px', textTransform: 'uppercase', letterSpacing: '0.06em' }}>{col.label}</p>
              <p style={{ fontSize: 10, fontWeight: 800, color: col.key === 'gp' || col.key === 'margin' ? color : '#475569', margin: 0 }}>
                {col.type === 'currency' && typeof row[col.key] === 'number' ? fmt(row[col.key]) : String(row[col.key] ?? '')}
              </p>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
};

// ═══ Gross Profit — Site-wise P&L ═══
export const ProfitGrossModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('profit_gross', token, period);
  const g = h.config.gradient || ['#b45309', '#92400e'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="📈" title="Gross Profit — Site-wise P&L" subtitle={`KPI #${kpi.no} · Profit · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search site..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            {h.filteredGroups.map((group, gi) => <ProfitGroupCard key={gi} group={group} gi={gi} columns={h.columns} gradient={g} onRowClick={h.setDrill} />)}
            <div style={{ borderRadius: 14, background: '#0f172a', padding: '14px 16px', border: '2px solid #1e293b', marginTop: 4 }}>
              <p style={{ fontSize: 9, color: 'rgba(255,255,255,0.4)', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 4px' }}>P&L Formula</p>
              <p style={{ fontFamily: '"SF Mono","Fira Code",monospace', fontSize: 11, color: '#fde68a', margin: '0 0 8px' }}>Gross Profit = Effective Revenue − Bills − Non-Supplier Payments</p>
              <p style={{ fontFamily: 'monospace', fontSize: 10, color: 'rgba(255,255,255,0.4)', margin: 0 }}>Effective Revenue = Gross Receipt − Retention</p>
            </div>
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};

// ═══ Gross Margin Analysis — Site Comparison ═══
export const ProfitGrossPctModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('profit_gross_pct', token, period);
  const g = h.config.gradient || ['#b45309', '#92400e'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="📊" title="Gross Margin Analysis — Site Comparison" subtitle={`KPI #${kpi.no} · Profit · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search site..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            {h.filteredGroups.map((group, gi) => <ProfitGroupCard key={gi} group={group} gi={gi} columns={h.columns} gradient={g} onRowClick={h.setDrill} />)}
            <ReconFooter grandTotals={h.grandTotals} config={h.config} filteredGroups={h.filteredGroups} selSites={h.selSites} periodStr={h.periodStr} />
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};

// ═══ Net Profit — Full P&L (All Sites) ═══
export const ProfitNetModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('profit_net', token, period);
  const g = h.config.gradient || ['#92400e', '#78350f'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="📈" title="Net Profit — Full P&L (All Sites)" subtitle={`KPI #${kpi.no} · Profit · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search site..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            {h.filteredGroups.map((group, gi) => <ProfitGroupCard key={gi} group={group} gi={gi} columns={h.columns} gradient={g} onRowClick={h.setDrill} />)}
            <div style={{ borderRadius: 14, background: '#0f172a', padding: '14px 16px', border: '2px solid #1e293b', marginTop: 4 }}>
              <p style={{ fontSize: 9, color: 'rgba(255,255,255,0.4)', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 4px' }}>Net P&L Formula</p>
              <p style={{ fontFamily: '"SF Mono","Fira Code",monospace', fontSize: 11, color: '#fde68a', margin: 0 }}>Net Profit = Effective Revenue − Total Expense (All Tiers)</p>
            </div>
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};

// ═══ Net Margin Analysis ═══
export const ProfitNetPctModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('profit_net_pct', token, period);
  const g = h.config.gradient || ['#92400e', '#78350f'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="📊" title="Net Margin Analysis — Site Comparison" subtitle={`KPI #${kpi.no} · Profit · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search site..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            {h.filteredGroups.map((group, gi) => <ProfitGroupCard key={gi} group={group} gi={gi} columns={h.columns} gradient={g} onRowClick={h.setDrill} />)}
            <ReconFooter grandTotals={h.grandTotals} config={h.config} filteredGroups={h.filteredGroups} selSites={h.selSites} periodStr={h.periodStr} />
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};
