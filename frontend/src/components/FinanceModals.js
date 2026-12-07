/**
 * Finance KPI Drilldown Modals
 * Handles: finance_fd, finance_bg, finance_interest
 * Theme: Blue/Navy portfolio personality with maturity tracking
 */
import React from 'react';
import {
  fmt, useKpiDrilldown, ModalShell, ModalHeader, GrandTotalCards,
  DateRow, AsOnNote, SearchBar, ExportBar, ColumnHeader, GroupAccordion,
  DrillPanel, ReconFooter, LoadingState, EmptyState, StatusTag, getStatusStyle
} from './DrilldownShared';

// ═══ Fixed Deposit Portfolio ═══
export const FinanceFDModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('finance_fd', token, period);
  const g = h.config.gradient || ['#2563eb', '#1d4ed8'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="🏦" title="Fixed Deposit Portfolio" subtitle={`KPI #${kpi.no} · Finance · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <AsOnNote />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search bank..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div className="dd-scroll dd-body">
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            {/* FD Cards with maturity countdown */}
            {h.filteredGroups.map((group, gi) => {
              const statusStyle = group.status_label ? getStatusStyle(group.status_label) : null;
              const daysLeft = group.rows?.[0]?.days_left || 0;
              return (
                <div key={gi} data-testid={`drilldown-group-${gi}`} style={{ borderRadius: 14, background: 'linear-gradient(145deg,#eff6ff,#dbeafe)', border: `2px solid ${statusStyle?.border || '#93c5fd'}`, borderLeft: `5px solid ${statusStyle?.color || '#2563eb'}`, padding: '14px', marginBottom: 10, boxShadow: '0 2px 8px rgba(37,99,235,0.06)' }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <div style={{ width: 32, height: 32, borderRadius: 10, background: '#2563eb', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 16, fontWeight: 900, color: '#fff' }}>{gi + 1}</div>
                      <div>
                        <p style={{ fontSize: 15, fontWeight: 800, color: '#0f172a', margin: 0 }}>{group.label}</p>
                        <p style={{ fontSize: 13, color: '#2563eb', fontWeight: 700, margin: '2px 0 0' }}>{group.subtotals?.amount}</p>
                      </div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      {group.status_label && <StatusTag label={group.status_label} />}
                      <p style={{ fontSize: 12, color: '#64748b', margin: '3px 0 0' }}>{daysLeft} days left</p>
                    </div>
                  </div>
                  {group.rows?.map((row, ri) => (
                    <div key={ri} onClick={() => h.setDrill(row)} style={{ display: 'grid', gridTemplateColumns: h.columns.map(c => c.width || '1fr').join(' '), gap: 4, padding: '8px 4px', cursor: 'pointer', background: 'rgba(255,255,255,0.7)', borderRadius: 8, border: '1px solid rgba(37,99,235,0.1)' }}>
                      {h.columns.map((col, ci) => (
                        <div key={ci} style={{ textAlign: 'center' }}>
                          <p style={{ fontSize: 12, color: '#94a3b8', margin: '0 0 1px', textTransform: 'uppercase', letterSpacing: '0.06em' }}>{col.label}</p>
                          <p style={{ fontSize: 13, fontWeight: 800, color: col.type === 'currency' ? '#2563eb' : '#475569', margin: 0 }}>
                            {col.type === 'currency' && typeof row[col.key] === 'number' ? fmt(row[col.key]) : String(row[col.key] ?? '')}
                          </p>
                        </div>
                      ))}
                    </div>
                  ))}
                </div>
              );
            })}
            <ReconFooter grandTotals={h.grandTotals} config={h.config} filteredGroups={h.filteredGroups} selSites={h.selSites} periodStr={h.periodStr} />
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};

// ═══ Bank Guarantee Portfolio ═══
export const FinanceBGModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('finance_bg', token, period);
  const g = h.config.gradient || ['#2563eb', '#1d4ed8'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="🛡️" title="Bank Guarantee Portfolio" subtitle={`KPI #${kpi.no} · Finance · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <AsOnNote />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search BG..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div className="dd-scroll dd-body">
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            {h.filteredGroups.map((group, gi) => {
              const statusStyle = group.status_label ? getStatusStyle(group.status_label) : null;
              return (
                <div key={gi} data-testid={`drilldown-group-${gi}`} style={{ borderRadius: 14, background: 'linear-gradient(145deg,#eff6ff,#dbeafe)', border: `2px solid ${statusStyle?.border || '#93c5fd'}`, borderLeft: `5px solid ${statusStyle?.color || '#2563eb'}`, padding: '14px', marginBottom: 10 }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <div style={{ width: 28, height: 28, borderRadius: 8, background: '#2563eb', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 14, fontWeight: 900, color: '#fff' }}>{gi + 1}</div>
                      <p style={{ fontSize: 15, fontWeight: 800, color: '#0f172a', margin: 0 }}>{group.label}</p>
                    </div>
                    <StatusTag label={group.status_label} />
                  </div>
                  {group.rows?.map((row, ri) => (
                    <div key={ri} onClick={() => h.setDrill(row)} style={{ display: 'grid', gridTemplateColumns: h.columns.map(c => c.width || '1fr').join(' '), gap: 4, padding: '8px 4px', cursor: 'pointer', background: 'rgba(255,255,255,0.7)', borderRadius: 8, border: '1px solid rgba(37,99,235,0.1)' }}>
                      {h.columns.map((col, ci) => (
                        <div key={ci} style={{ textAlign: 'center' }}>
                          <p style={{ fontSize: 12, color: '#94a3b8', margin: '0 0 1px', textTransform: 'uppercase' }}>{col.label}</p>
                          <p style={{ fontSize: 13, fontWeight: 800, color: col.type === 'currency' ? '#2563eb' : '#475569', margin: 0 }}>
                            {col.type === 'currency' && typeof row[col.key] === 'number' ? fmt(row[col.key]) : String(row[col.key] ?? '')}
                          </p>
                        </div>
                      ))}
                    </div>
                  ))}
                </div>
              );
            })}
            <ReconFooter grandTotals={h.grandTotals} config={h.config} filteredGroups={h.filteredGroups} selSites={h.selSites} periodStr={h.periodStr} />
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};

// ═══ Loan Interest Schedule ═══
export const FinanceInterestModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('finance_interest', token, period);
  const g = h.config.gradient || ['#b45309', '#92400e'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="💹" title={h.config.title || 'Loan Interest Schedule — Period-wise'} subtitle={`KPI #${kpi.no} · Finance · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search lender..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div className="dd-scroll dd-body">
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
