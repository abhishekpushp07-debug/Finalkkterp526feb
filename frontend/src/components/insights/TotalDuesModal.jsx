import React, { useState } from 'react';
import { X, ChevronDown, ChevronUp } from 'lucide-react';
import { fmt, RemarkTag, statusColor } from '../positionParts';
import { DateRow, ModalHeader, ModalShell, OVERLAY, SearchBar } from '../DrilldownShared';
import { ExportButtons, exportSummaryDetail } from '../reports/rangeExportKit';
import { BodyNote, PickList, Spinner, periodQuery, useReport } from './insightModalKit';
import { FullscreenToggle } from '../ui/fullscreen-toggle';

const GRADIENT = ['#7c2d12', '#c2410c'];
const COLOR = '#c2410c';
const TYPE_COLORS = { supplier: '#dc2626', subcontractor: '#ea580c', staff: '#2563eb', 'staff (salary)': '#7c3aed', lender: '#0891b2', labour_contractor: '#d97706' };
const typeName = t => t.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
const remarkOf = status => (status < 0 ? 'DUE' : status > 0 ? 'ADVANCE' : 'SETTLED');
// Bill TDS (Individual TDS cut on a bill) goes to the Govt, not to the party: Status = Paid − (Bill − Bill TDS), same as his ledger.
const totalOf = list => {
  const bill_total = list.reduce((a, x) => a + x.bill_total, 0);
  const tds_total = list.reduce((a, x) => a + (x.tds_total || 0), 0);
  const pay_total = list.reduce((a, x) => a + x.pay_total, 0);
  const status = Math.round((pay_total - (bill_total - tds_total)) * 100) / 100;
  return { bill_total, tds_total, pay_total, status, remarks: remarkOf(status) };
};
const COL = 'max(var(--dd-col), 140px)';   // four money columns: a whole amount fits on a phone
const GRID = `var(--dd-no) minmax(var(--dd-first),1.4fr) repeat(4,minmax(${COL},1fr)) var(--dd-tag)`;
const GRID_MIN = `calc(var(--dd-no) + var(--dd-first) + 4 * ${COL} + var(--dd-tag) + 28px)`;
const TDS_COLOR = '#b45309';

// What is on screen: party types → parties → their site rows, after the type, site and search filters.
const applyFilters = (types, { search, selTypes, selSites }) => types
  .filter(pt => !selTypes.length || selTypes.includes(pt.party_type))
  .map(pt => {
    const individuals = pt.individuals
      .filter(ind => !search || ind.party_name.toLowerCase().includes(search.toLowerCase()))
      .map(ind => {
        if (!selSites.length) return ind;
        const rows = ind.rows.filter(r => selSites.includes(r.site_id));
        return rows.length === 0 && ind.rows.length > 0 ? null : { ...ind, rows, subtotal: totalOf(rows) };
      })
      .filter(Boolean);
    if (!individuals.length && (search || selSites.length)) return null;
    return { ...pt, individuals, subtotal: totalOf(individuals.map(i => i.subtotal)) };
  })
  .filter(Boolean);

const duesExport = (types, grand, period, no) => {
  const parties = types.flatMap(pt => pt.individuals.map(ind => ({ type: typeName(pt.party_type), ind })));
  const line = v => [v.bill_total, v.tds_total || 0, v.pay_total, v.status, v.remarks];
  return {
    filename: `total_party_dues_${period.from}_to_${period.to}`, title: `Total Party Dues — All Types (KPI #${no})`, period: `${period.from} to ${period.to}`,
    summary: { totals: [['Bill Value', grand.bill_total], ['Bill TDS (to Govt)', grand.tds_total], ['Paid', grand.pay_total], ['Status (Paid − (Bill − Bill TDS))', grand.status], ['Parties', parties.length]],
      head: ['Party type', 'Party', 'Bill Value', 'Bill TDS', 'Paid', 'Status', 'Remark'],
      rows: [...parties.map(({ type, ind }) => [type, ind.party_name, ...line(ind.subtotal)]), ['GRAND TOTAL', '', ...line(grand)]], bold: new Set([parties.length]) },
    detail: { head: ['Party type', 'Party', 'Site', 'Bill Value', 'Bill TDS', 'Paid', 'Status', 'Remark'],
      rows: parties.flatMap(({ type, ind }) => ind.rows.map(r => [type, ind.party_name, r.site_name, ...line(r)])) },
  };
};

const CELL = { padding: '0 6px', margin: 0, textAlign: 'right', fontWeight: 800, fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap' };

const DuesRow = ({ no, name, value, size = 13, tone = '#fff', onClick, testId }) => (
  <div data-testid={testId} onClick={onClick} className={onClick ? 'dd-hover' : undefined}
    style={{ display: 'grid', gridTemplateColumns: GRID, padding: '10px 8px', alignItems: 'center', background: tone, borderBottom: '1px solid #eef2f7', cursor: onClick ? 'pointer' : 'default' }}>
    <div style={{ fontSize: 12, color: '#94a3b8', padding: '0 6px' }}>{no}</div>
    <div style={{ padding: '0 6px', fontSize: size, fontWeight: size > 13 ? 800 : 600, color: size > 13 ? '#0f172a' : '#475569' }}>{name}</div>
    <p data-testid={testId && `${testId}-bill`} style={{ ...CELL, fontSize: size, color: '#7c3aed' }}>{fmt(value.bill_total)}</p>
    <p data-testid={testId && `${testId}-tds`} style={{ ...CELL, fontSize: size, color: value.tds_total ? TDS_COLOR : '#cbd5e1' }}>{fmt(value.tds_total || 0)}</p>
    <p data-testid={testId && `${testId}-paid`} style={{ ...CELL, fontSize: size, color: '#0891b2' }}>{fmt(value.pay_total)}</p>
    <p data-testid={testId && `${testId}-status`} style={{ ...CELL, fontSize: size, color: statusColor(value.status) }}>{fmt(value.status)}</p>
    <div style={{ padding: '0 6px' }}><RemarkTag r={value.remarks} /></div>
  </div>
);

const RowDetail = ({ drill, onClose }) => (
  <div data-testid="dues-row-detail" style={{ ...OVERLAY, zIndex: 10000, background: 'rgba(15,23,42,0.6)' }} onClick={e => { e.stopPropagation(); onClose(); }}>
    <div className="dd-panel" data-fs-panel="" onClick={e => e.stopPropagation()}>
      <div style={{ padding: '16px 20px 14px', background: 'linear-gradient(135deg,#fff7ed,#fed7aa)', borderBottom: '1px solid #fdba74', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12 }}>
        <div><p style={{ fontSize: 16, fontWeight: 900, color: COLOR, margin: '0 0 3px' }}>{drill.partyName}</p><p style={{ fontSize: 13, color: '#64748b', margin: 0 }}>{drill.site_name} · {typeName(drill.partyType)}</p></div>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><FullscreenToggle testId="dues-row-detail-fullscreen" /><button data-testid="dues-row-detail-close" onClick={onClose} aria-label="Close" style={{ width: 32, height: 32, borderRadius: 9, background: 'rgba(0,0,0,0.06)', border: 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}><X style={{ width: 15, height: 15, color: '#64748b' }} /></button></div>
      </div>
      <div style={{ overflowY: 'auto', padding: 16 }}>
        {[['party', 'Party', drill.partyName, COLOR], ['type', 'Type', typeName(drill.partyType), '#475569'], ['site', 'Site', drill.site_name, '#475569'], ['bill', 'Bill Value', fmt(drill.bill_total), '#7c3aed'],
          ['tds', 'Bill TDS (to Govt)', fmt(drill.tds_total || 0), TDS_COLOR], ['share', "Party's share (Bill − Bill TDS)", fmt(drill.bill_total - (drill.tds_total || 0)), '#7c3aed'],
          ['paid', 'Payments', fmt(drill.pay_total), '#0891b2'], ['status', 'Status', fmt(drill.status), statusColor(drill.status)], ['remark', 'Remark', drill.remarks, drill.remarks === 'DUE' ? '#dc2626' : '#059669']].map(([id, label, value, color], i) => (
          <div key={id} data-testid={`dues-row-detail-${id}`} style={{ display: 'flex', justifyContent: 'space-between', gap: 16, padding: '11px 14px', borderRadius: 10, background: i % 2 === 0 ? '#f8fafc' : '#fff', marginBottom: 4 }}>
            <p style={{ fontSize: 13, color: '#64748b', fontWeight: 600, margin: 0 }}>{label}</p><p style={{ fontSize: 14, fontWeight: 800, color, margin: 0, textAlign: 'right' }}>{value}</p>
          </div>
        ))}
        <div style={{ padding: '12px 14px', borderRadius: 10, background: '#fff7ed', border: '1px solid #fed7aa', marginTop: 6 }}>
          <p style={{ fontSize: 12, color: COLOR, fontWeight: 800, margin: '0 0 4px', textTransform: 'uppercase', letterSpacing: '0.07em' }}>Reconciliation</p>
          <p data-testid="dues-row-detail-formula" style={{ fontFamily: 'monospace', fontSize: 13, color: '#475569', margin: 0 }}>Status = Paid − (Bill − Bill TDS) = {fmt(drill.pay_total)} − ({fmt(drill.bill_total)} − {fmt(drill.tds_total || 0)}) = {fmt(drill.status)}</p>
          {drill.tds_total > 0 && <p data-testid="dues-row-detail-tds-note" style={{ fontSize: 12, color: TDS_COLOR, margin: '6px 0 0' }}>{fmt(drill.tds_total)} TDS was cut on this party's bills at this site. It goes to the Govt (TDS deposit), not to the party.</p>}
        </div>
      </div>
    </div>
  </div>
);

const TdsNote = ({ tds }) => (
  <div className="dd-pin" data-testid="dues-tds-note" style={{ marginTop: 6, padding: '12px 14px', borderRadius: 10, background: '#fffbeb', border: '1px solid #fde68a' }}>
    <p style={{ fontSize: 12, fontWeight: 800, color: TDS_COLOR, margin: '0 0 4px', textTransform: 'uppercase', letterSpacing: '0.07em' }}>How Status is counted</p>
    <p style={{ fontFamily: 'monospace', fontSize: 13, color: '#475569', margin: '0 0 6px' }}>Status = Paid − (Bill − Bill TDS)</p>
    <p style={{ fontSize: 13, color: '#475569', margin: 0 }}>
      Bill TDS = Individual TDS cut on a bill. It goes to the Govt (TDS deposit), not to the party, so it is not owed to him — same as his ledger, the Dues &amp; Advance Book and Outstanding Payables.
      {' '}Bill TDS in this view: <strong data-testid="dues-tds-note-total" style={{ color: TDS_COLOR }}>{fmt(tds || 0)}</strong>.
    </p>
    <p style={{ fontSize: 11, color: '#94a3b8', margin: '6px 0 0', textTransform: 'uppercase', letterSpacing: '0.1em' }}>All Party Types · Dynamic from Party Master</p>
  </div>
);

// Total Party Dues: what every party is owed or holds in advance, by party type, party and site.
export const TotalDuesModal = ({ onClose, period, kpi }) => {
  const [search, setSearch] = useState('');
  const [drill, setDrill] = useState(null);
  const [openParty, setOpenParty] = useState({});
  const [closedType, setClosedType] = useState({});
  const [selTypes, setSelTypes] = useState([]);
  const [selSites, setSelSites] = useState([]);
  const [menu, setMenu] = useState('');
  const [dateFrom, setDateFrom] = useState(period?.from || '');
  const [dateTo, setDateTo] = useState(period?.to || '');
  const query = periodQuery(dateFrom, dateTo);
  const { data, loading } = useReport(`/api/simple-reports/company/total-party-dues${query ? `?${query}` : ''}`);

  const filtered = applyFilters(data?.party_types || [], { search, selTypes, selSites });
  const grand = totalOf(filtered.map(pt => pt.subtotal));
  const partyCount = filtered.reduce((a, pt) => a + pt.individuals.length, 0);
  const toggleIn = setter => id => setter(p => (p.includes(id) ? p.filter(x => x !== id) : [...p, id]));

  return (
    <ModalShell onClose={onClose} testId="total-dues-modal" after={drill && <RowDetail drill={drill} onClose={() => setDrill(null)} />}>
      <ModalHeader icon="📊" title="Total Party Dues — All Types" subtitle={`KPI #${kpi?.no} · ${partyCount} parties across ${filtered.length} types`} gradient={GRADIENT} onClose={onClose} closeTestId="dues-modal-close-btn">
        <DateRow dateFrom={dateFrom} dateTo={dateTo} setDateFrom={setDateFrom} setDateTo={setDateTo} testId="dues" />
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <SearchBar search={search} setSearch={setSearch} placeholder="Search party…" testId="dues-search" />
          <PickList noun="Types" testId="dues-type-filter" color={COLOR} open={menu === 'type'} onOpen={() => setMenu(m => (m === 'type' ? '' : 'type'))}
            options={(data?.party_types || []).map(pt => ({ id: pt.party_type, name: typeName(pt.party_type) }))} selected={selTypes} onToggle={toggleIn(setSelTypes)} onClear={() => setSelTypes([])} />
          <PickList noun="Sites" testId="dues-site-filter" color={COLOR} open={menu === 'site'} onOpen={() => setMenu(m => (m === 'site' ? '' : 'site'))}
            options={data?.sites || []} selected={selSites} onToggle={toggleIn(setSelSites)} onClear={() => setSelSites([])} />
        </div>
      </ModalHeader>
      <div className="dd-scroll">
        {loading && <Spinner color={COLOR} testId="dues-loading" />}
        {!loading && !data && <BodyNote testId="dues-error" color="#dc2626">Report load nahi hui. Taarikh badal kar dobara dekhiye.</BodyNote>}
        {!loading && data && (
          <div className="dd-body" style={{ minWidth: GRID_MIN }}>
            <div data-testid="dues-grand-total" style={{ borderRadius: 12, overflow: 'clip', border: `2px solid ${COLOR}`, marginBottom: 12 }}>
              <div style={{ background: COLOR, padding: '8px 14px' }}><p className="dd-pin" style={{ fontSize: 13, fontWeight: 900, color: '#fff', margin: 0, textTransform: 'uppercase', letterSpacing: '0.08em' }}>Grand Total — All Party Types</p></div>
              <DuesRow no="" name={`${filtered.length} Types · ${partyCount} Parties`} value={grand} size={15} tone="#fff7ed" testId="dues-grand" />
            </div>
            <div className="dd-pin" style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 12 }}>
              <ExportButtons testId="dues-export" disabled={!partyCount} onExport={format => exportSummaryDetail(format, duesExport(filtered, grand, data.period || { from: dateFrom, to: dateTo }, kpi?.no))} />
            </div>
            <div data-testid="dues-header" style={{ position: 'sticky', top: 0, zIndex: 10, background: '#7c2d12', borderRadius: 10, padding: '11px 8px', display: 'grid', gridTemplateColumns: GRID, marginBottom: 10 }}>
              {['#', 'Party Type / Party / Site', 'Bill Value', 'Bill TDS', 'Paid', 'Status', 'Remark'].map((h, i) => (
                <div key={h} style={{ fontSize: 12, fontWeight: 800, color: 'rgba(255,255,255,0.9)', textTransform: 'uppercase', letterSpacing: '0.07em', textAlign: i > 1 && i < 6 ? 'right' : 'left', padding: '0 6px' }}>{h}</div>
              ))}
            </div>
            {filtered.length === 0 && <BodyNote testId="dues-empty">No data found</BodyNote>}
            {filtered.map(pt => {
              const color = TYPE_COLORS[pt.party_type] || '#6366f1';
              const open = !closedType[pt.party_type];
              return (
                <div key={pt.party_type} data-testid={`dues-type-${pt.party_type}`} style={{ marginBottom: 14 }}>
                  <div className="dd-pin dd-hover" onClick={() => setClosedType(p => ({ ...p, [pt.party_type]: open }))} style={{ background: `color-mix(in srgb, ${color} 7%, #fff)`, border: `2px solid color-mix(in srgb, ${color} 30%, #fff)`, borderRadius: 12, padding: '11px 14px', display: 'flex', alignItems: 'center', gap: 12, cursor: 'pointer' }}>
                    <div style={{ width: 32, height: 32, borderRadius: 9, background: color, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 15, fontWeight: 900, color: '#fff', flexShrink: 0 }}>{typeName(pt.party_type).charAt(0)}</div>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <p style={{ fontSize: 15, fontWeight: 900, color, margin: 0 }}>{typeName(pt.party_type)}</p>
                      <p style={{ fontSize: 12, color: '#64748b', margin: '2px 0 0' }}>{pt.individuals.length} parties · Net {fmt(pt.subtotal.status)}</p>
                    </div>
                    <RemarkTag r={pt.subtotal.remarks} />
                    {open ? <ChevronUp size={18} color={color} /> : <ChevronDown size={18} color={color} />}
                  </div>
                  {open && (
                    <div style={{ border: '1px solid #e2e8f0', borderRadius: 10, overflow: 'clip', marginTop: 6 }}>
                      {pt.individuals.map((ind, i) => {
                        const showSites = openParty[ind.party_id] === true;
                        return (
                          <React.Fragment key={ind.party_id}>
                            <DuesRow no={i + 1} value={ind.subtotal} size={14} tone="#fff" testId={`dues-party-${ind.party_id}`}
                              name={<>{ind.party_name}{ind.rows.length > 0 && (
                                <button type="button" data-testid={`dues-party-sites-${ind.party_id}`} onClick={() => setOpenParty(p => ({ ...p, [ind.party_id]: !showSites }))}
                                  style={{ display: 'block', marginTop: 3, fontSize: 12, fontWeight: 700, color, background: 'none', border: 'none', padding: 0, cursor: 'pointer' }}>
                                  {showSites ? '▲ Hide sites' : `▼ ${ind.rows.length} site${ind.rows.length !== 1 ? 's' : ''}`}
                                </button>
                              )}</>} />
                            {showSites && ind.rows.map((row, ri) => (
                              <DuesRow key={`${row.site_id}-${ri}`} no="↳" name={row.site_name} value={row} tone="#f8fafc" testId={`dues-site-${ind.party_id}-${ri}`}
                                onClick={() => setDrill({ partyName: ind.party_name, partyType: pt.party_type, ...row })} />
                            ))}
                          </React.Fragment>
                        );
                      })}
                    </div>
                  )}
                </div>
              );
            })}
            <TdsNote tds={grand.tds_total} />
          </div>
        )}
      </div>
    </ModalShell>
  );
};
