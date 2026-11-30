/**
 * Payment & Dues KPI Drilldown Modals — Party-wise ledger cards
 * Unique: Cyan gradient, letter-avatar party groups, payment slip rows with mode/ref
 */
import React from 'react';
import {
  fmt, useKpiDrilldown, ModalShell, ModalHeader, GrandTotalCards,
  DateRow, SearchBar, ExportBar, DrillPanel, ReconFooter, LoadingState, EmptyState, StatusTag, getStatusStyle
} from './DrilldownShared';

/* ── Payment slip row ── */
const PaymentSlip = ({ row, accent, onDrill }) => (
  <div onClick={() => onDrill(row)} style={{ display: 'flex', alignItems: 'center', padding: '8px 12px', cursor: 'pointer', background: '#fff', border: '1px solid #f1f5f9', borderRadius: 8, marginBottom: 4, gap: 10, transition: 'box-shadow 0.15s' }}
    onMouseEnter={e => e.currentTarget.style.boxShadow = `0 2px 8px ${accent}12`}
    onMouseLeave={e => e.currentTarget.style.boxShadow = 'none'}>
    <div style={{ flex: 1, minWidth: 0 }}>
      <p style={{ fontSize: 13, fontWeight: 700, color: '#0f172a', margin: 0 }}>{row.date || '—'}{row.site ? ` · ${row.site}` : ''}</p>
      <p style={{ fontSize: 12, color: '#94a3b8', margin: '2px 0 0' }}>{row.mode || '—'}{row.ref ? ` · Ref: ${row.ref}` : ''}</p>
    </div>
    <p style={{ fontSize: 15, fontWeight: 900, color: accent, margin: 0 }}>{fmt(row.amount || 0)}</p>
  </div>
);

/* ── Party group with letter avatar ── */
const PartyGroup = ({ group, gi, accent, expanded, toggle, onDrill }) => {
  const isOpen = expanded[group.key];
  const hasRows = group.rows?.length > 0;
  const sub = group.subtotals ? Object.entries(group.subtotals) : [];
  const statusColor = group.status_label ? getStatusStyle(group.status_label).color : accent;
  return (
    <div data-testid={`drilldown-group-${gi}`} style={{ marginBottom: 10 }}>
      <div onClick={() => hasRows && toggle(group.key)} style={{
        background: '#fff', border: `1px solid ${accent}20`, borderLeft: `4px solid ${statusColor}`,
        borderRadius: isOpen ? '12px 12px 0 0' : 12, padding: '10px 14px',
        display: 'flex', alignItems: 'center', gap: 10, cursor: hasRows ? 'pointer' : 'default',
        boxShadow: `0 2px 6px ${accent}06`
      }}>
        <div style={{ width: 32, height: 32, borderRadius: 10, background: accent, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 16, fontWeight: 900, color: '#fff', flexShrink: 0 }}>
          {group.label?.charAt(0)?.toUpperCase() || '?'}
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <p style={{ fontSize: 14, fontWeight: 800, color: '#0f172a', margin: 0, overflowWrap: 'anywhere' }}>{group.label}</p>
          <div style={{ display: 'flex', gap: 12, marginTop: 3, flexWrap: 'wrap' }}>
            {sub.map(([k, v]) => (
              <span key={k} style={{ fontSize: 12, color: '#64748b' }}>{k}: <strong style={{ color: accent }}>{typeof v === 'number' ? fmt(v) : v}</strong></span>
            ))}
          </div>
        </div>
        {group.status_label && <StatusTag label={group.status_label} />}
        {hasRows && (
          <button style={{ fontSize: 12, fontWeight: 700, padding: '3px 10px', borderRadius: 14, border: `1px solid ${accent}`, background: isOpen ? accent : 'transparent', color: isOpen ? '#fff' : accent, cursor: 'pointer' }}>
            {isOpen ? '▲' : `▼ ${group.rows.length}`}
          </button>
        )}
      </div>
      {isOpen && hasRows && (
        <div style={{ padding: '8px 10px', background: `${accent}04`, borderRadius: '0 0 12px 12px', border: `1px solid ${accent}12`, borderTop: 'none' }}>
          {group.rows.map((row, ri) => <PaymentSlip key={ri} row={row} accent={accent} onDrill={onDrill} />)}
        </div>
      )}
    </div>
  );
};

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
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search party / site..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div className="dd-scroll dd-body">
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            {h.filteredGroups.map((group, gi) => <PartyGroup key={gi} group={group} gi={gi} accent="#0891b2" expanded={h.expanded} toggle={h.toggle} onDrill={h.setDrill} />)}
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
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search party / site..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div className="dd-scroll dd-body">
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            {h.filteredGroups.map((group, gi) => <PartyGroup key={gi} group={group} gi={gi} accent="#0891b2" expanded={h.expanded} toggle={h.toggle} onDrill={h.setDrill} />)}
            <ReconFooter grandTotals={h.grandTotals} config={h.config} filteredGroups={h.filteredGroups} selSites={h.selSites} periodStr={h.periodStr} />
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};

// ═══ Dues / Outstanding Ledger ═══
export const DuesByTypeModal = ({ kpi, onClose, token, period }) => {
  const partyType = kpi.drilldown_party_type || 'supplier';
  const h = useKpiDrilldown('dues_by_type', token, period, { party_type: partyType });
  const g = h.config.gradient || ['#dc2626', '#b91c1c'];
  // Every party's own ledger from the beginning to today, same as the card (no date range).
  const flow = (h.columns || []).filter(c => c.key !== 'site').map(c => ({ l: c.label, k: c.key }));
  return (
    <ModalShell onClose={onClose} gradient={g}>
      <ModalHeader icon="⚠️" title={h.config.title || 'Outstanding Ledger'} subtitle={`KPI #${kpi.no} · Dues · as of ${h.data?.as_of || 'today'}, from the beginning`} subtitleTestId="dues-type-as-of" gradient={g} onClose={onClose}>
        <GrandTotalCards totals={h.grandTotals} gradient={g} />
        <div style={{ display: 'flex', gap: 6 }}><SearchBar search={h.search} setSearch={h.setSearch} placeholder="Search party..." /></div>
        <ExportBar columns={h.columns} groups={h.filteredGroups} config={h.config} periodStr={h.periodStr} />
      </ModalHeader>
      <div className="dd-scroll dd-body">
        {h.loading ? <LoadingState gradient={g} /> : h.filteredGroups.length === 0 ? <EmptyState /> : (
          <>
            {/* Outstanding cards with opening → billed → paid → outstanding flow */}
            {h.filteredGroups.map((group, gi) => {
              const isOpen = h.expanded[group.key];
              const sub = group.subtotals ? Object.entries(group.subtotals) : [];
              const outstanding = group.outstanding ?? group.rows?.[0]?.outstanding ?? 0;
              const color = outstanding > 0 ? '#dc2626' : outstanding < 0 ? '#059669' : '#64748b';
              return (
                <div key={gi} data-testid={`drilldown-group-${gi}`} style={{ marginBottom: 10 }}>
                  <div onClick={() => group.rows?.length && h.toggle(group.key)} style={{
                    background: '#fff', border: `1px solid ${color}20`, borderLeft: `4px solid ${color}`,
                    borderRadius: isOpen ? '12px 12px 0 0' : 12, padding: '12px 14px',
                    display: 'flex', alignItems: 'center', gap: 10, cursor: 'pointer', boxShadow: `0 2px 8px ${color}06`
                  }}>
                    <div style={{ width: 32, height: 32, borderRadius: 10, background: color, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 16, fontWeight: 900, color: '#fff', flexShrink: 0 }}>
                      {group.label?.charAt(0)?.toUpperCase() || '?'}
                    </div>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <p style={{ fontSize: 14, fontWeight: 800, color: '#0f172a', margin: 0 }}>{group.label}</p>
                      <div style={{ display: 'flex', gap: 10, marginTop: 3, flexWrap: 'wrap' }}>
                        {sub.map(([k, v]) => (
                          <span key={k} style={{ fontSize: 12, color: '#64748b' }}>{k.replace(/_/g, ' ')}: <strong style={{ color }}>{typeof v === 'number' ? fmt(v) : v}</strong></span>
                        ))}
                      </div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <p style={{ fontSize: 16, fontWeight: 900, color, margin: 0 }}>{fmt(outstanding)}</p>
                      <StatusTag label={group.status_label} />
                    </div>
                  </div>
                  {isOpen && group.rows?.length > 0 && (
                    <div style={{ padding: '10px 14px', background: `${color}04`, borderRadius: '0 0 12px 12px', border: `1px solid ${color}12`, borderTop: 'none' }}>
                      {/* Flow visualization: Opening → Bills → Paid → Outstanding */}
                      {group.rows.map((row, ri) => (
                        <div key={ri} onClick={() => h.setDrill(row)} style={{ display: 'flex', justifyContent: 'space-between', gap: 4, cursor: 'pointer', flexWrap: 'wrap', marginBottom: 6 }}>
                          {row.site && <p data-testid={`dues-type-site-${gi}-${ri}`} style={{ flexBasis: '100%', fontSize: 12, fontWeight: 800, color: '#475569', margin: '0 0 2px' }}>{row.site}</p>}
                          {flow.map(col => (
                            <div key={col.k} style={{ flex: 1, minWidth: 88, textAlign: 'center', padding: '8px 4px', background: col.k === 'outstanding' ? `${color}10` : '#fff', borderRadius: 8, border: `1px solid ${col.k === 'outstanding' ? color + '30' : '#f1f5f9'}` }}>
                              <p style={{ fontSize: 12, color: '#94a3b8', margin: '0 0 2px', textTransform: 'uppercase', letterSpacing: '0.06em' }}>{col.l}</p>
                              <p style={{ fontSize: 13, fontWeight: 900, color: col.k === 'outstanding' ? color : '#475569', margin: 0 }}>{fmt(row[col.k] || 0)}</p>
                            </div>
                          ))}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
            <div style={{ borderRadius: 14, background: '#fef2f2', border: '2px solid #fecaca', padding: '14px 16px', marginTop: 8 }}>
              <p style={{ fontSize: 13, fontWeight: 800, color: '#991b1b', margin: '0 0 4px', textTransform: 'uppercase', letterSpacing: '0.08em' }}>Outstanding Formula</p>
              <p data-testid="dues-type-formula" style={{ fontFamily: '"SF Mono","Fira Code",monospace', fontSize: 13, color: '#dc2626', margin: 0 }}>{h.data?.has_tds ? 'Outstanding = Bill − TDS (to Govt) − Paid' : 'Outstanding = Bill − Paid'}</p>
              {h.data?.lender && <p data-testid="dues-type-loan-formula" style={{ fontFamily: '"SF Mono","Fira Code",monospace', fontSize: 13, color: '#0891b2', margin: '4px 0 0' }}>Lender: Outstanding = Loan principal due + Loan interest due (+ other)</p>}
              <p data-testid="dues-type-note" style={{ fontSize: 13, color: '#475569', margin: '6px 0 0' }}>Every figure is the party's own ledger, from the beginning to today — same as his Ledger, the card and the Dues &amp; Advance Book. Bill = bills + opening due + salary earned + loan principal + loan interest. Total Dues adds only the parties we owe; an advance is shown apart, never netted.</p>
              {h.data?.has_tds && <p data-testid="dues-type-tds-note" style={{ fontSize: 13, color: '#475569', margin: '6px 0 0' }}>TDS (to Govt) = Individual TDS cut on a bill, a payment or a salary. It goes to the Govt, not to the party, so it is not owed to him.</p>}
              {h.data?.unread?.length > 0 && <p data-testid="dues-type-unread" style={{ fontSize: 13, color: '#dc2626', margin: '6px 0 0' }}>Not counted, ledger could not be read: {h.data.unread.map(u => u.party_name).join(', ')}</p>}
            </div>
          </>
        )}
      </div>
      {h.drill && <DrillPanel row={h.drill} columns={h.columns} gradient={g} onClose={() => h.setDrill(null)} />}
    </ModalShell>
  );
};
