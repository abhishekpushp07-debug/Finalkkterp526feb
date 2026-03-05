/**
 * Revenue KPI Drilldown Modals — Receipt-book style
 * Each receipt group is a site, rows are individual RA bills/receipts
 * Unique: Green gradient, receipt slip cards with deduction breakdown bars
 */
import React from 'react';
import {
  fmt, useKpiDrilldown, ModalShell, ModalHeader, GrandTotalCards,
  DateRow, SearchBar, ExportBar, DrillPanel, ReconFooter, LoadingState, EmptyState, StatusTag
} from './DrilldownShared';

/* ── Receipt Row (used across all revenue modals) ── */
const ReceiptRow = ({ row, columns, accent, onDrill }) => (
  <div onClick={() => onDrill(row)} style={{ display: 'flex', flexDirection: 'column', padding: '10px 12px', cursor: 'pointer', background: '#fff', border: '1px solid #e2e8f0', borderRadius: 10, marginBottom: 6, transition: 'box-shadow 0.15s' }}
    onMouseEnter={e => e.currentTarget.style.boxShadow = `0 2px 10px ${accent}15`}
    onMouseLeave={e => e.currentTarget.style.boxShadow = 'none'}>
    {/* Top line: RA bill + Date + Net amount */}
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
      <div>
        <p style={{ fontSize: 11, fontWeight: 800, color: '#0f172a', margin: 0 }}>{row.ra_bill || row.receipt || row.description || '—'}</p>
        <p style={{ fontSize: 9, color: '#94a3b8', margin: '2px 0 0' }}>{row.date || ''}{row.site ? ` · ${row.site}` : ''}</p>
      </div>
      <p style={{ fontSize: 14, fontWeight: 900, color: accent, margin: 0 }}>
        {fmt(row.gross || row.net || row.amount || 0)}
      </p>
    </div>
    {/* Deduction breakdown bar (for gross/net types with multiple currency columns) */}
    {columns.filter(c => c.type === 'currency' && c.key !== 'gross' && c.key !== 'net' && c.key !== 'amount').length > 0 && (
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        {columns.filter(c => c.type === 'currency' && c.key !== 'gross' && c.key !== 'net' && c.key !== 'amount').map(col => {
          const val = row[col.key];
          return val ? (
            <div key={col.key} style={{ display: 'flex', alignItems: 'center', gap: 3, padding: '2px 8px', borderRadius: 6, background: '#f1f5f9' }}>
              <span style={{ fontSize: 8, color: '#64748b', fontWeight: 600 }}>{col.label}:</span>
              <span style={{ fontSize: 9, fontWeight: 800, color: '#dc2626' }}>{fmt(val)}</span>
            </div>
          ) : null;
        })}
      </div>
    )}
  </div>
);

/* ── Site group card (receipt book group) ── */
const SiteReceiptGroup = ({ group, gi, columns, accent, expanded, toggle, onDrill }) => {
  const isOpen = expanded[group.key];
  const hasRows = group.rows?.length > 0;
  const subEntries = group.subtotals ? Object.entries(group.subtotals) : [];
  return (
    <div data-testid={`drilldown-group-${gi}`} style={{ marginBottom: 10 }}>
      <div onClick={() => hasRows && toggle(group.key)} style={{
        background: `linear-gradient(145deg,${accent}08,${accent}04)`,
        border: `1px solid ${accent}25`, borderLeft: `4px solid ${accent}`,
        borderRadius: isOpen ? '10px 10px 0 0' : 10, padding: '10px 14px',
        display: 'flex', alignItems: 'center', gap: 10, cursor: hasRows ? 'pointer' : 'default'
      }}>
        <div style={{ width: 28, height: 28, borderRadius: 8, background: accent, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 12, fontWeight: 900, color: '#fff', flexShrink: 0 }}>
          {group.label?.charAt(0) || (gi + 1)}
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <p style={{ fontSize: 12, fontWeight: 800, color: '#0f172a', margin: 0 }}>{group.label}</p>
          <div style={{ display: 'flex', gap: 12, marginTop: 3, flexWrap: 'wrap' }}>
            {subEntries.map(([k, v]) => (
              <span key={k} style={{ fontSize: 9, color: '#64748b' }}>{k}: <strong style={{ color: accent }}>{typeof v === 'number' ? fmt(v) : v}</strong></span>
            ))}
          </div>
        </div>
        {group.status_label && <StatusTag label={group.status_label} />}
        {hasRows && (
          <button style={{ fontSize: 9, fontWeight: 700, padding: '3px 10px', borderRadius: 14, border: `1px solid ${accent}`, background: isOpen ? accent : 'transparent', color: isOpen ? '#fff' : accent, cursor: 'pointer' }}>
            {isOpen ? '▲ Hide' : `▼ ${group.rows.length} Entries`}
          </button>
        )}
      </div>
      {isOpen && hasRows && (
        <div style={{ padding: '8px 10px', background: '#fafafa', borderRadius: '0 0 10px 10px', border: `1px solid ${accent}15`, borderTop: 'none' }}>
          {group.rows.map((row, ri) => <ReceiptRow key={ri} row={row} columns={columns} accent={accent} onDrill={onDrill} />)}
        </div>
      )}
    </div>
  );
};

// ═══ Receipt Ledger — Gross Govt Receipts ═══
export const RevenueGrossModal = ({ kpi, onClose, token, period }) => {
  const h = useKpiDrilldown('revenue_gross', token, period);
  const g = h.config.gradient || ['#059669', '#047857'];
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="🧾" title="Receipt Ledger — Gross Govt Receipts" subtitle={`KPI #${kpi.no} · Revenue · ${h.periodStr}`} gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <DateRow {...h} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search RA bill / site..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            {h.filteredGroups.map((group, gi) => <SiteReceiptGroup key={gi} group={group} gi={gi} columns={h.columns} accent="#059669" expanded={h.expanded} toggle={h.toggle} onDrill={h.setDrill} />)}
            <ReconFooter grandTotals={h.grandTotals} config={h.config} filteredGroups={h.filteredGroups} selSites={h.selSites} periodStr={h.periodStr} />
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
            {h.filteredGroups.map((group, gi) => <SiteReceiptGroup key={gi} group={group} gi={gi} columns={h.columns} accent="#d97706" expanded={h.expanded} toggle={h.toggle} onDrill={h.setDrill} />)}
            <div style={{ borderRadius: 14, background: 'linear-gradient(135deg,#fffbeb,#fef3c7)', border: '2px solid #fde68a', padding: '14px 16px', marginTop: 12 }}>
              <p style={{ fontSize: 10, fontWeight: 800, color: '#92400e', margin: '0 0 6px', textTransform: 'uppercase', letterSpacing: '0.08em' }}>Retention Aging Overview</p>
              <div style={{ display: 'flex', gap: 16 }}>
                {['RECENT', 'AGING', 'OVERDUE'].map(label => {
                  const count = h.filteredGroups.reduce((s, grp) => s + (grp.rows || []).filter(r => r.status === label).length, 0);
                  return <div key={label} style={{ display: 'flex', alignItems: 'center', gap: 6 }}><StatusTag label={label} /><span style={{ fontSize: 12, fontWeight: 900, color: '#78350f' }}>{count}</span></div>;
                })}
              </div>
            </div>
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
            {h.filteredGroups.map((group, gi) => <SiteReceiptGroup key={gi} group={group} gi={gi} columns={h.columns} accent="#059669" expanded={h.expanded} toggle={h.toggle} onDrill={h.setDrill} />)}
            <div style={{ borderRadius: 14, background: '#0f172a', padding: '14px 16px', border: '2px solid #1e293b', marginTop: 12 }}>
              <p style={{ fontSize: 9, color: 'rgba(255,255,255,0.4)', textTransform: 'uppercase', letterSpacing: '0.12em', margin: '0 0 6px' }}>Formula</p>
              <p style={{ fontFamily: '"SF Mono","Fira Code",monospace', fontSize: 11, color: '#34d399', margin: 0 }}>Net Receipt = Gross − TDS − GST − Retention − Other</p>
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
  const deductionType = kpi.drilldown_type;
  const icons = { revenue_gst: '🏛️', revenue_tds: '🏛️', revenue_other_ded: '📋' };
  const labels = { revenue_gst: 'GST', revenue_tds: 'TDS', revenue_other_ded: 'Other' };
  const h = useKpiDrilldown(deductionType, token, period);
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
            {h.filteredGroups.map((group, gi) => <SiteReceiptGroup key={gi} group={group} gi={gi} columns={h.columns} accent="#2563eb" expanded={h.expanded} toggle={h.toggle} onDrill={h.setDrill} />)}
            <div style={{ borderRadius: 14, background: 'linear-gradient(135deg,#eff6ff,#dbeafe)', border: '2px solid #93c5fd', padding: '14px 16px', marginTop: 12 }}>
              <p style={{ fontSize: 10, fontWeight: 800, color: '#1e40af', margin: '0 0 4px', textTransform: 'uppercase', letterSpacing: '0.08em' }}>Govt Deduction Note</p>
              <p style={{ fontSize: 10, color: '#475569', margin: 0 }}>{label} deducted by government from gross receipts. Counted in "Other Cost to Company".</p>
            </div>
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};
