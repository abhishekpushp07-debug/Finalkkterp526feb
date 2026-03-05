/**
 * Cost KPI Drilldown Modals
 * Handles: cost_dk, cost_wallet, cost_salary, cost_p2, cost_other, cost_total_expense
 * Theme: Orange/Red/Purple expense-book personality
 */
import React from 'react';
import {
  fmt, useKpiDrilldown, ModalShell, ModalHeader, GrandTotalCards,
  DateRow, SearchBar, ExportBar, ColumnHeader, GroupAccordion,
  DrillPanel, ReconFooter, LoadingState, EmptyState, StatusTag, getStatusStyle
} from './DrilldownShared';

// ═══ Daily Kharch Expense Book ═══
export const CostDKModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('cost_dk', token, period);
  const g = h.config.gradient || ['#ea580c', '#c2410c'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="📋" title="Daily Kharch Expense Book" subtitle={`KPI #${kpi.no} · Cost · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search description..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            <ColumnHeader columns={h.columns} gradient={g} />
            {/* Category-colored groups for DK personality */}
            {h.filteredGroups.map((group, gi) => {
              const catColors = ['#ea580c', '#d97706', '#ca8a04', '#059669', '#0891b2', '#7c3aed', '#dc2626', '#0d9488'];
              const color = catColors[gi % catColors.length];
              const isOpen = h.expanded[group.key];
              const subEntries = group.subtotals ? Object.entries(group.subtotals) : [];
              return (
                <div key={gi} data-testid={`drilldown-group-${gi}`} style={{ marginBottom: 8 }}>
                  <div onClick={() => group.rows?.length && h.toggle(group.key)} style={{
                    background: `linear-gradient(90deg,${color}10,${color}05)`, border: `1px solid ${color}25`,
                    borderLeft: `4px solid ${color}`, borderRadius: isOpen ? '10px 10px 0 0' : 10, padding: '10px 14px',
                    display: 'flex', alignItems: 'center', gap: 10, cursor: 'pointer'
                  }}>
                    <div style={{ width: 28, height: 28, borderRadius: 8, background: color, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 12, fontWeight: 900, color: '#fff', flexShrink: 0 }}>{gi + 1}</div>
                    <div style={{ flex: 1 }}>
                      <p style={{ fontSize: 12, fontWeight: 800, color: '#0f172a', margin: 0 }}>{group.label}</p>
                      {subEntries.map(([k, v]) => (
                        <span key={k} style={{ fontSize: 10, color: '#64748b', marginRight: 12 }}>{k}: <strong style={{ color }}>{typeof v === 'number' ? fmt(v) : v}</strong></span>
                      ))}
                    </div>
                    <p style={{ fontSize: 14, fontWeight: 900, color, margin: 0 }}>{fmt(parseFloat(String(group.subtotals?.amount || 0).replace(/[^0-9.-]/g, '')))}</p>
                  </div>
                  {isOpen && group.rows?.length > 0 && (
                    <div style={{ border: `1px solid ${color}15`, borderTop: 'none', borderRadius: '0 0 10px 10px' }}>
                      {group.rows.map((row, ri) => (
                        <div key={ri} onClick={() => h.setDrill(row)} style={{ display: 'grid', gridTemplateColumns: `30px ${h.columns.map(c => c.width || '1fr').join(' ')}`, gap: 4, padding: '7px 8px', cursor: 'pointer', background: ri % 2 === 0 ? '#fff' : '#fafafa', borderBottom: '1px solid #f1f5f9' }}>
                          <div style={{ fontSize: 9, color: '#94a3b8', padding: '0 4px' }}>{ri + 1}</div>
                          {h.columns.map((col, ci) => (
                            <div key={ci} style={{ fontSize: 10, fontWeight: col.type === 'currency' ? 800 : 600, color: col.type === 'currency' ? '#0f172a' : '#475569', textAlign: col.type === 'currency' ? 'right' : 'left', padding: '0 4px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                              {col.type === 'currency' && typeof row[col.key] === 'number' ? fmt(row[col.key]) : String(row[col.key] ?? '')}
                            </div>
                          ))}
                        </div>
                      ))}
                    </div>
                  )}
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

// ═══ Wallet / Roznamcha Expense Book ═══
export const CostWalletModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('cost_wallet', token, period);
  const g = h.config.gradient || ['#0d9488', '#0f766e'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="👛" title="Wallet / Roznamcha Expense Book" subtitle={`KPI #${kpi.no} · Cost · ${h.periodStr}`} gradient={g} onClose={onClose}>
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

// ═══ Salary Payment Report — Staff-wise ═══
export const CostSalaryModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('cost_salary', token, period);
  const g = h.config.gradient || ['#7c3aed', '#6d28d9'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="👷" title="Salary Payment Report — Staff-wise" subtitle={`KPI #${kpi.no} · Cost · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search staff..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            {/* Staff cards with salary personality */}
            {h.filteredGroups.map((group, gi) => {
              const statusStyle = group.status_label ? getStatusStyle(group.status_label) : null;
              const subEntries = group.subtotals ? Object.entries(group.subtotals) : [];
              return (
                <div key={gi} data-testid={`drilldown-group-${gi}`} style={{ marginBottom: 10, borderRadius: 14, background: 'linear-gradient(145deg,#f5f3ff,#ede9fe)', border: '1px solid #ddd6fe', borderLeft: `4px solid ${statusStyle?.color || '#7c3aed'}`, padding: '12px 14px', boxShadow: '0 2px 8px rgba(124,58,237,0.06)' }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <div style={{ width: 32, height: 32, borderRadius: 10, background: '#7c3aed', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 14, fontWeight: 900, color: '#fff' }}>{gi + 1}</div>
                      <div>
                        <p style={{ fontSize: 13, fontWeight: 800, color: '#0f172a', margin: 0 }}>{group.label}</p>
                        <div style={{ display: 'flex', gap: 10, marginTop: 3 }}>
                          {subEntries.map(([k, v]) => (
                            <span key={k} style={{ fontSize: 9, color: '#64748b' }}>{k}: <strong style={{ color: '#7c3aed' }}>{v}</strong></span>
                          ))}
                        </div>
                      </div>
                    </div>
                    {group.status_label && <StatusTag label={group.status_label} />}
                  </div>
                  {/* Salary detail row */}
                  {group.rows?.map((row, ri) => (
                    <div key={ri} onClick={() => h.setDrill(row)} style={{ display: 'grid', gridTemplateColumns: h.columns.map(c => c.width || '1fr').join(' '), gap: 4, padding: '8px 4px', cursor: 'pointer', background: 'rgba(255,255,255,0.6)', borderRadius: 8, border: '1px solid rgba(124,58,237,0.1)' }}>
                      {h.columns.map((col, ci) => (
                        <div key={ci} style={{ textAlign: 'center' }}>
                          <p style={{ fontSize: 8, color: '#94a3b8', margin: '0 0 2px', textTransform: 'uppercase', letterSpacing: '0.06em' }}>{col.label}</p>
                          <p style={{ fontSize: 11, fontWeight: 800, color: col.type === 'currency' ? '#7c3aed' : '#475569', margin: 0 }}>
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

// ═══ P2 Commission & Receivable Report ═══
export const CostP2Modal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('cost_p2', token, period);
  const g = h.config.gradient || ['#ca8a04', '#a16207'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="🤝" title="P2 Commission & Receivable Report" subtitle={`KPI #${kpi.no} · Cost · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search deal..." /></div>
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

// ═══ Other Cost — Component Breakdown ═══
export const CostOtherModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('cost_other', token, period);
  const g = h.config.gradient || ['#dc2626', '#b91c1c'];
  const compColors = ['#ea580c', '#7c3aed', '#0d9488', '#ca8a04', '#2563eb', '#dc2626', '#b45309'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="💸" title="Other Cost to Company — Component Breakdown" subtitle={`KPI #${kpi.no} · Cost · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '12px 16px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            {/* Card-based like ExpenseAggregateModal */}
            {h.filteredGroups.map((group, gi) => {
              const color = compColors[gi % compColors.length];
              const amt = parseFloat(String(group.subtotals?.amount || '0').replace(/[^0-9.-]/g, ''));
              const totalAmt = h.grandTotals[0]?.value || 1;
              const pct = totalAmt ? (amt / totalAmt * 100).toFixed(1) : '0.0';
              return (
                <div key={gi} data-testid={`drilldown-group-${gi}`} style={{ borderRadius: 14, background: `linear-gradient(145deg,${color}08,${color}04)`, borderLeft: `4px solid ${color}`, padding: '12px 14px', marginBottom: 10, boxShadow: `0 2px 8px ${color}10` }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 }}>
                    <p style={{ fontSize: 12, fontWeight: 800, color: '#0f172a', margin: 0 }}>{gi + 1}. {group.label}</p>
                    <div style={{ textAlign: 'right' }}>
                      <p style={{ fontSize: 15, fontWeight: 900, color, margin: 0 }}>{group.subtotals?.amount}</p>
                      <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0' }}>{pct}% of total</p>
                    </div>
                  </div>
                  <div style={{ height: 5, borderRadius: 3, background: `${color}15`, overflow: 'hidden' }}>
                    <div style={{ height: '100%', width: `${Math.min(100, parseFloat(pct))}%`, borderRadius: 3, background: color, transition: 'width 0.7s' }} />
                  </div>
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

// ═══ Complete Expense Statement ═══
export const CostTotalModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('cost_total_expense', token, period);
  const g = h.config.gradient || ['#991b1b', '#7f1d1d'];
  const tierColors = ['#7c3aed', '#0891b2', '#dc2626'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="🧾" title="Complete Expense Statement" subtitle={`KPI #${kpi.no} · Cost · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '12px 16px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            {/* 3-tier breakdown cards */}
            {h.filteredGroups.map((group, gi) => {
              const color = tierColors[gi % tierColors.length];
              return (
                <div key={gi} data-testid={`drilldown-group-${gi}`} style={{ borderRadius: 14, background: `linear-gradient(145deg,${color}08,${color}04)`, border: `2px solid ${color}20`, borderLeft: `5px solid ${color}`, padding: '16px', marginBottom: 12, boxShadow: `0 4px 12px ${color}08` }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <div style={{ width: 32, height: 32, borderRadius: 10, background: color, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 14, fontWeight: 900, color: '#fff' }}>{gi + 1}</div>
                      <p style={{ fontSize: 13, fontWeight: 800, color: '#0f172a', margin: 0 }}>{group.label}</p>
                    </div>
                    <p style={{ fontSize: 18, fontWeight: 900, color, margin: 0 }}>{group.subtotals?.amount}</p>
                  </div>
                </div>
              );
            })}
            {/* Total bar */}
            <div style={{ borderRadius: 14, background: '#0f172a', padding: '14px 16px', border: '2px solid #1e293b', marginTop: 4 }}>
              <p style={{ fontSize: 9, color: 'rgba(255,255,255,0.4)', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 4px' }}>Formula</p>
              <p style={{ fontFamily: '"SF Mono","Fira Code",monospace', fontSize: 11, color: '#fde68a', margin: '0 0 6px' }}>Total = Bills + Non-Supplier Payments + Other Cost</p>
              <p style={{ fontSize: 18, fontWeight: 900, color: '#f87171', margin: 0 }}>{h.grandTotals[0] ? fmt(h.grandTotals[0].value) : '₹0'}</p>
            </div>
          </>
        )}
      </div>
    </ModalShell>
  );
};
