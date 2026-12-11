import React, { useState } from 'react';
import { X, ChevronDown, ChevronUp } from 'lucide-react';
import { ChallanNote, fmt, RemarkTag, statusColor } from '../positionParts';
import { ModalHeader, ModalShell, OVERLAY, SearchBar } from '../DrilldownShared';
import { ExportButtons, exportSummaryDetail } from '../reports/rangeExportKit';
import { BodyNote, PickList, Spinner, useReport } from './insightModalKit';
import { FullscreenToggle } from '../ui/fullscreen-toggle';
import { useDrillPage } from '../../hooks/useDrillPage';
import { DrillBack, DrillStyleSwitch, drillPageProps } from '../DrillPageParts';

const GRADIENT = ['#7c2d12', '#c2410c'];
const COLOR = '#c2410c';
const TYPE_COLORS = { supplier: '#dc2626', subcontractor: '#ea580c', staff: '#2563eb', lender: '#0891b2', labour_contractor: '#d97706' };
const typeName = t => t.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
const LOAN = ['principal_due', 'interest_due', 'other_due'];
const round2 = v => Math.round(v * 100) / 100;
// Same rupee rule as the ledger: within 50 paise is SETTLED; minus = DUE (we have to pay), plus = ADVANCE.
const remarkOf = status => (Math.abs(status) <= 0.5 ? 'SETTLED' : status < 0 ? 'DUE' : 'ADVANCE');
const add = (list, key) => round2(list.reduce((a, x) => a + (x[key] || 0), 0));
// One party on the chosen sites: his site rows added (his own ledger), Status = Paid − (Bill − TDS).
const partyOf = rows => {
  const status = add(rows, 'status');
  const out = { bill_total: add(rows, 'bill_total'), tds_total: add(rows, 'tds_total'), pay_total: add(rows, 'pay_total'), status, remarks: remarkOf(status) };
  if (rows.some(r => 'principal_due' in r)) LOAN.forEach(k => { out[k] = add(rows, k); });
  return out;
};
// Many parties, the Dues & Advance Book way: dues and advance are two figures, never netted.
const groupOf = parties => {
  const dues = parties.filter(p => p.remarks === 'DUE');
  const advance = parties.filter(p => p.remarks === 'ADVANCE');
  const out = { bill_total: add(parties, 'bill_total'), tds_total: add(parties, 'tds_total'), pay_total: add(parties, 'pay_total'),
    dues: round2(-dues.reduce((a, p) => a + p.status, 0)), advance: round2(advance.reduce((a, p) => a + p.status, 0)), dues_count: dues.length, advance_count: advance.length };
  // Loan split of the lenders we owe, so principal + interest + other = their dues.
  if (parties.some(p => 'principal_due' in p)) LOAN.forEach(k => { out[k] = add(dues.filter(p => 'principal_due' in p), k); });
  return out;
};
const COL = 'max(var(--dd-col), 140px)';   // four money columns: a whole amount fits on a phone
const GRID = `var(--dd-no) minmax(var(--dd-first),1.4fr) repeat(4,minmax(${COL},1fr)) var(--dd-tag)`;
const GRID_MIN = `calc(var(--dd-no) + var(--dd-first) + 4 * ${COL} + var(--dd-tag) + 28px)`;
const TDS_COLOR = '#b45309';
const many = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;
const partyWord = (n, p = 'p') => `${n} ${p}art${n === 1 ? 'y' : 'ies'}`;

// What is on screen: party types → parties → their site rows, after the type, site and search filters.
const applyFilters = (types, { search, selTypes, selSites }) => types
  .filter(pt => !selTypes.length || selTypes.includes(pt.party_type))
  .map(pt => {
    const individuals = pt.individuals
      .filter(ind => !search || ind.party_name.toLowerCase().includes(search.toLowerCase()))
      .map(ind => {
        if (!selSites.length) return ind;
        const rows = ind.rows.filter(r => selSites.includes(r.site_id));
        return rows.length === 0 && ind.rows.length > 0 ? null : { ...ind, rows, subtotal: partyOf(rows) };
      })
      .filter(Boolean);
    if (!individuals.length && (search || selSites.length)) return null;
    return { ...pt, individuals, subtotal: groupOf(individuals.map(i => i.subtotal)) };
  })
  .filter(Boolean);

const duesExport = (types, grand, asOf, no) => {
  const parties = types.flatMap(pt => pt.individuals.map(ind => ({ type: pt.label || typeName(pt.party_type), ind })));
  const line = v => [v.bill_total, v.tds_total || 0, v.pay_total, v.status, v.remarks, v.principal_due ?? '', v.interest_due ?? ''];
  return {
    filename: `total_party_dues_as_of_${asOf}`, title: `Total Party Dues — All Types (KPI #${no})`, period: `From the beginning to ${asOf}`,
    summary: { totals: [['Total Dues (we have to pay)', grand.dues], ['Advance with them (not netted)', grand.advance], ['Bill', grand.bill_total], ['TDS (to Govt)', grand.tds_total], ['Paid', grand.pay_total], ['Parties', parties.length]],
      head: ['Party type', 'Party', 'Bill', 'TDS (to Govt)', 'Paid', 'Status', 'Remark', 'Loan principal due', 'Loan interest due'],
      rows: parties.map(({ type, ind }) => [type, ind.party_name, ...line(ind.subtotal)]) },
    detail: { head: ['Party type', 'Party', 'Site', 'Bill', 'TDS (to Govt)', 'Paid', 'Status', 'Remark', 'Loan principal due', 'Loan interest due'],
      rows: parties.flatMap(({ type, ind }) => ind.rows.map(r => [type, ind.party_name, r.site_name, ...line(r)])) },
  };
};

const CELL = { padding: '0 6px', margin: 0, textAlign: 'right', fontWeight: 800, fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap' };

// A party / site row shows its Status; a type or the grand total shows dues and advance apart.
const StatusCell = ({ value, size, testId }) => ('dues' in value ? (
  <div data-testid={testId && `${testId}-status`} style={{ ...CELL, fontSize: size - 1, lineHeight: 1.35 }}>
    <p data-testid={testId && `${testId}-dues`} style={{ margin: 0, color: '#dc2626' }}>Dues {fmt(value.dues)}</p>
    <p data-testid={testId && `${testId}-advance`} style={{ margin: 0, color: '#059669' }}>Adv {fmt(value.advance)}</p>
  </div>
) : <p data-testid={testId && `${testId}-status`} style={{ ...CELL, fontSize: size, color: statusColor(value.status) }}>{fmt(value.status)}</p>);

const DuesRow = ({ no, name, value, size = 13, tone = '#fff', onClick, testId }) => (
  <div data-testid={testId} onClick={onClick} className={onClick ? 'dd-hover' : undefined}
    style={{ display: 'grid', gridTemplateColumns: GRID, padding: '10px 8px', alignItems: 'center', background: tone, borderBottom: '1px solid #eef2f7', cursor: onClick ? 'pointer' : 'default' }}>
    <div style={{ fontSize: 12, color: '#94a3b8', padding: '0 6px' }}>{no}</div>
    <div style={{ padding: '0 6px', fontSize: size, fontWeight: size > 13 ? 800 : 600, color: size > 13 ? '#0f172a' : '#475569' }}>{name}</div>
    <p data-testid={testId && `${testId}-bill`} style={{ ...CELL, fontSize: size, color: '#7c3aed' }}>{fmt(value.bill_total)}</p>
    <p data-testid={testId && `${testId}-tds`} style={{ ...CELL, fontSize: size, color: value.tds_total ? TDS_COLOR : '#cbd5e1' }}>{fmt(value.tds_total || 0)}</p>
    <p data-testid={testId && `${testId}-paid`} style={{ ...CELL, fontSize: size, color: '#0891b2' }}>{fmt(value.pay_total)}</p>
    <StatusCell value={value} size={size} testId={testId} />
    <div style={{ padding: '0 6px' }}>{value.remarks && <RemarkTag r={value.remarks} />}</div>
  </div>
);

// A lender's due, split: loan principal and interest (and other, when there is any).
const LoanSplit = ({ value, testId }) => ('principal_due' in value ? (
  <span data-testid={testId} style={{ display: 'block', marginTop: 3, fontSize: 12, fontWeight: 700, color: '#0891b2' }}>
    Principal due {fmt(value.principal_due)} · Interest due {fmt(value.interest_due)}{value.other_due ? ` · Other ${fmt(value.other_due)}` : ''}
  </span>
) : null);

const Line = ({ id, label, value, color, shade, yellow }) => (
  <div data-testid={`dues-row-detail-${id}`} style={{ display: 'flex', justifyContent: 'space-between', gap: 16, padding: '10px 14px', borderRadius: 10, background: yellow ? '#fef9c3' : shade ? '#f8fafc' : '#fff', marginBottom: 4 }}>
    <p style={{ fontSize: 13, color: '#64748b', fontWeight: 600, margin: 0 }}>{label}</p><p style={{ fontSize: 14, fontWeight: 800, color, margin: 0, textAlign: 'right' }}>{value}</p>
  </div>
);

const Parts = ({ title, parts, labels, color, id }) => (Object.keys(parts || {}).length > 0 && (
  <div style={{ marginBottom: 8 }}>
    <p style={{ fontSize: 12, fontWeight: 800, color, margin: '8px 0 4px', textTransform: 'uppercase', letterSpacing: '0.07em' }}>{title}</p>
    {Object.entries(parts).map(([k, v], i) => <Line key={k} id={`${id}-${k}`} label={labels?.[k] || typeName(k)} value={fmt(v)} color={k === 'challans' ? '#a16207' : color} shade={i % 2 === 0} yellow={k === 'challans'} />)}
    <ChallanNote parts={parts} testId={`${id}-colours`} />
  </div>
));

const RowDetail = ({ drill, onClose, billLabels, paidLabels }) => {
  const page = useDrillPage('insights', onClose);
  return (
  <div data-testid="dues-row-detail" style={{ ...OVERLAY, zIndex: 10000, background: 'rgba(15,23,42,0.6)' }} onClick={e => { e.stopPropagation(); onClose(); }}>
    <div className="dd-panel" data-fs-panel="" {...drillPageProps(page)} onClick={e => e.stopPropagation()}>
      <div style={{ padding: '16px 20px 14px', background: 'linear-gradient(135deg,#fff7ed,#fed7aa)', borderBottom: '1px solid #fdba74', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12 }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10 }}><DrillBack page={page} onClose={onClose} tone="dark" testId="dues-row-detail-back" /><div><p style={{ fontSize: 16, fontWeight: 900, color: COLOR, margin: '0 0 3px' }}>{drill.partyName}</p><p style={{ fontSize: 13, color: '#64748b', margin: 0 }}>{drill.site_name} · {typeName(drill.partyType)}</p></div></div>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><DrillStyleSwitch area="insights" page={page} tone="dark" testId="dues-row-detail-style" /><FullscreenToggle testId="dues-row-detail-fullscreen" /><button data-testid="dues-row-detail-close" onClick={onClose} aria-label="Close" className="drill-x" style={{ width: 32, height: 32, borderRadius: 9, background: 'rgba(0,0,0,0.06)', border: 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}><X style={{ width: 15, height: 15, color: '#64748b' }} /></button></div>
      </div>
      <div style={{ overflowY: 'auto', padding: 16 }}>
        <Line id="bill" label="Bill (ledger bill side)" value={fmt(drill.bill_total)} color="#7c3aed" shade />
        <Line id="tds" label="TDS (to Govt)" value={fmt(drill.tds_total || 0)} color={TDS_COLOR} />
        <Line id="paid" label="Paid" value={fmt(drill.pay_total)} color="#0891b2" shade />
        <Line id="status" label="Status" value={fmt(drill.status)} color={statusColor(drill.status)} />
        <Line id="remark" label="Remark" value={drill.remarks} color={drill.remarks === 'DUE' ? '#dc2626' : '#059669'} shade />
        {'principal_due' in drill && (<>
          <Line id="principal" label="Loan principal due" value={fmt(drill.principal_due)} color="#0891b2" />
          <Line id="interest" label="Loan interest due" value={fmt(drill.interest_due)} color="#0891b2" shade />
          <Line id="other" label="Other due (opening / other payments)" value={fmt(drill.other_due)} color="#64748b" />
        </>)}
        <Parts title="Bill side, from his ledger" parts={drill.bill_parts} labels={billLabels} color="#7c3aed" id="bill-part" />
        <Parts title="Paid side, from his ledger" parts={drill.pay_parts} labels={paidLabels} color="#0891b2" id="paid-part" />
        <div style={{ padding: '12px 14px', borderRadius: 10, background: '#fff7ed', border: '1px solid #fed7aa', marginTop: 6 }}>
          <p style={{ fontSize: 12, color: COLOR, fontWeight: 800, margin: '0 0 4px', textTransform: 'uppercase', letterSpacing: '0.07em' }}>Reconciliation</p>
          <p data-testid="dues-row-detail-formula" style={{ fontFamily: 'monospace', fontSize: 13, color: '#475569', margin: 0 }}>Status = Paid − (Bill − TDS) = {fmt(drill.pay_total)} − ({fmt(drill.bill_total)} − {fmt(drill.tds_total || 0)}) = {fmt(drill.status)}</p>
          {'principal_due' in drill && <p data-testid="dues-row-detail-loan-formula" style={{ fontFamily: 'monospace', fontSize: 13, color: '#475569', margin: '4px 0 0' }}>Due = Principal {fmt(drill.principal_due)} + Interest {fmt(drill.interest_due)} + Other {fmt(drill.other_due)} = {fmt(-drill.status)}</p>}
          {drill.tds_total > 0 && <p data-testid="dues-row-detail-tds-note" style={{ fontSize: 12, color: TDS_COLOR, margin: '6px 0 0' }}>{fmt(drill.tds_total)} TDS was cut for this party at this site. It goes to the Govt (TDS deposit), not to the party.</p>}
        </div>
      </div>
    </div>
  </div>
  );
};

const Tile = ({ label, value, color, testId }) => (
  <div style={{ flex: '1 1 160px', padding: '10px 14px', borderRadius: 10, background: '#fff', border: `1px solid color-mix(in srgb, ${color} 25%, #fff)` }}>
    <p style={{ fontSize: 11, fontWeight: 800, color: '#64748b', margin: 0, textTransform: 'uppercase', letterSpacing: '0.07em' }}>{label}</p>
    <p data-testid={testId} style={{ fontSize: 18, fontWeight: 900, color, margin: '2px 0 0', fontVariantNumeric: 'tabular-nums' }}>{value}</p>
  </div>
);

const GrandTiles = ({ grand }) => (
  <div className="dd-pin" data-testid="dues-kul" style={{ display: 'flex', flexWrap: 'wrap', gap: 8, padding: 10, background: '#fff7ed' }}>
    <Tile label={`Total Dues · ${partyWord(grand.dues_count)}`} value={fmt(grand.dues)} color="#dc2626" testId="dues-kul-dues" />
    <Tile label={`Advance with them · ${grand.advance_count} (not netted)`} value={fmt(grand.advance)} color="#059669" testId="dues-kul-advance" />
    <Tile label="TDS (to Govt)" value={fmt(grand.tds_total)} color={TDS_COLOR} testId="dues-kul-tds" />
    {'principal_due' in grand && <Tile label="Loan principal due" value={fmt(grand.principal_due)} color="#0891b2" testId="dues-kul-principal" />}
    {'interest_due' in grand && <Tile label="Loan interest due" value={fmt(grand.interest_due)} color="#0891b2" testId="dues-kul-interest" />}
  </div>
);

const TdsNote = ({ tds, asOf, unread }) => (
  <div className="dd-pin" data-testid="dues-tds-note" style={{ marginTop: 6, padding: '12px 14px', borderRadius: 10, background: '#fffbeb', border: '1px solid #fde68a' }}>
    <p style={{ fontSize: 12, fontWeight: 800, color: TDS_COLOR, margin: '0 0 4px', textTransform: 'uppercase', letterSpacing: '0.07em' }}>How this is counted</p>
    <p style={{ fontSize: 13, color: '#475569', margin: '0 0 6px' }}>Every figure is the party's own ledger, from the beginning to today ({asOf}) — same as his Ledger and the Dues &amp; Advance Book.</p>
    <p style={{ fontFamily: 'monospace', fontSize: 13, color: '#475569', margin: '0 0 6px' }}>Status = Paid − (Bill − TDS) · minus = DUE (we have to pay) · plus = ADVANCE (they hold our money)</p>
    <p style={{ fontSize: 13, color: '#475569', margin: '0 0 6px' }}>Bill = bills + opening due + salary earned + loan principal + loan interest. Paid = money paid + advance + salary recovery + opening advance.</p>
    <p style={{ fontSize: 13, color: '#475569', margin: '0 0 6px' }}>TDS (to Govt) = Individual TDS cut on a bill, a payment or a salary. It goes to the Govt, not to the party, so it is not owed to him. TDS in this view: <strong data-testid="dues-tds-note-total" style={{ color: TDS_COLOR }}>{fmt(tds || 0)}</strong>.</p>
    <p style={{ fontSize: 13, color: '#475569', margin: '0 0 6px' }}>Lender: Due = loan principal due + loan interest due (+ other). Totals add dues and advance separately, never netted — Total Dues is the card.</p>
    {unread?.length > 0 && <p data-testid="dues-unread" style={{ fontSize: 13, color: '#dc2626', margin: '0 0 6px' }}>Not counted, ledger could not be read: {unread.map(u => u.party_name).join(', ')}</p>}
    <p style={{ fontSize: 11, color: '#94a3b8', margin: '6px 0 0', textTransform: 'uppercase', letterSpacing: '0.1em' }}>All Party Types · Dynamic from Party Master</p>
  </div>
);

// Total Party Dues: where every party stands by his own ledger, by party type, party and site.
export const TotalDuesModal = ({ onClose, kpi }) => {
  const [search, setSearch] = useState('');
  const [drill, setDrill] = useState(null);
  const [openParty, setOpenParty] = useState({});
  const [closedType, setClosedType] = useState({});
  const [selTypes, setSelTypes] = useState([]);
  const [selSites, setSelSites] = useState([]);
  const [menu, setMenu] = useState('');
  const { data, loading } = useReport('/api/simple-reports/company/total-party-dues');

  const filtered = applyFilters(data?.party_types || [], { search, selTypes, selSites });
  const grand = groupOf(filtered.flatMap(pt => pt.individuals.map(i => i.subtotal)));
  const partyCount = filtered.reduce((a, pt) => a + pt.individuals.length, 0);
  const toggleIn = setter => id => setter(p => (p.includes(id) ? p.filter(x => x !== id) : [...p, id]));
  const asOf = data?.as_of || '';
  const shownTypes = filtered.map(pt => pt.label || typeName(pt.party_type)).join(', ');
  const grandTitle = `Grand Total — ${selTypes.length ? shownTypes : 'All Party Types'}${selSites.length ? ` · ${many(selSites.length, 'site')}` : ''}${search ? ` · "${search}"` : ''}`;

  return (
    <ModalShell onClose={onClose} testId="total-dues-modal" after={drill && <RowDetail drill={drill} billLabels={data?.bill_labels} paidLabels={data?.paid_labels} onClose={() => setDrill(null)} />}>
      <ModalHeader icon="📊" title="Total Party Dues — All Types" subtitle={`KPI #${kpi?.no} · ${partyWord(partyCount)} across ${many(filtered.length, 'type')} · as of ${asOf || 'today'}, from the beginning`} subtitleTestId="dues-as-of" gradient={GRADIENT} onClose={onClose} closeTestId="dues-modal-close-btn">
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <SearchBar search={search} setSearch={setSearch} placeholder="Search party…" testId="dues-search" />
          <PickList noun="Types" testId="dues-type-filter" color={COLOR} open={menu === 'type'} onOpen={() => setMenu(m => (m === 'type' ? '' : 'type'))}
            options={(data?.party_types || []).map(pt => ({ id: pt.party_type, name: pt.label || typeName(pt.party_type) }))} selected={selTypes} onToggle={toggleIn(setSelTypes)} onClear={() => setSelTypes([])} />
          <PickList noun="Sites" testId="dues-site-filter" color={COLOR} open={menu === 'site'} onOpen={() => setMenu(m => (m === 'site' ? '' : 'site'))}
            options={data?.sites || []} selected={selSites} onToggle={toggleIn(setSelSites)} onClear={() => setSelSites([])} />
        </div>
      </ModalHeader>
      <div className="dd-scroll">
        {loading && <Spinner color={COLOR} testId="dues-loading" />}
        {!loading && !data && <BodyNote testId="dues-error" color="#dc2626">Report load nahi hui. Dobara kholiye.</BodyNote>}
        {!loading && data && (
          <div className="dd-body" style={{ minWidth: GRID_MIN }}>
            <div data-testid="dues-grand-total" style={{ borderRadius: 12, overflow: 'clip', border: `2px solid ${COLOR}`, marginBottom: 12 }}>
              <div style={{ background: COLOR, padding: '8px 14px' }}><p className="dd-pin" data-testid="dues-grand-title" style={{ fontSize: 13, fontWeight: 900, color: '#fff', margin: 0, textTransform: 'uppercase', letterSpacing: '0.08em' }}>{grandTitle}</p></div>
              <GrandTiles grand={grand} />
              <DuesRow no="" name={`${many(filtered.length, 'Type')} · ${partyWord(partyCount, 'P')}`} value={grand} size={15} tone="#fff7ed" testId="dues-grand" />
            </div>
            <div className="dd-pin" style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 12 }}>
              <ExportButtons testId="dues-export" disabled={!partyCount} onExport={format => exportSummaryDetail(format, duesExport(filtered, grand, asOf, kpi?.no))} />
            </div>
            <div data-testid="dues-header" style={{ position: 'sticky', top: 0, zIndex: 10, background: '#7c2d12', borderRadius: 10, padding: '11px 8px', display: 'grid', gridTemplateColumns: GRID, marginBottom: 10 }}>
              {['#', 'Party Type / Party / Site', 'Bill', 'TDS (to Govt)', 'Paid', 'Status', 'Remark'].map((h, i) => (
                <div key={h} style={{ fontSize: 12, fontWeight: 800, color: 'rgba(255,255,255,0.9)', textTransform: 'uppercase', letterSpacing: '0.07em', textAlign: i > 1 && i < 6 ? 'right' : 'left', padding: '0 6px' }}>{h}</div>
              ))}
            </div>
            {filtered.length === 0 && <BodyNote testId="dues-empty">No data found</BodyNote>}
            {filtered.map(pt => {
              const color = TYPE_COLORS[pt.party_type] || '#6366f1';
              const open = !closedType[pt.party_type];
              const label = pt.label || typeName(pt.party_type);
              return (
                <div key={pt.party_type} data-testid={`dues-type-${pt.party_type}`} style={{ marginBottom: 14 }}>
                  <div className="dd-pin dd-hover" onClick={() => setClosedType(p => ({ ...p, [pt.party_type]: open }))} style={{ background: `color-mix(in srgb, ${color} 7%, #fff)`, border: `2px solid color-mix(in srgb, ${color} 30%, #fff)`, borderRadius: 12, padding: '11px 14px', display: 'flex', alignItems: 'center', gap: 12, cursor: 'pointer' }}>
                    <div style={{ width: 32, height: 32, borderRadius: 9, background: color, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 15, fontWeight: 900, color: '#fff', flexShrink: 0 }}>{label.charAt(0)}</div>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <p style={{ fontSize: 15, fontWeight: 900, color, margin: 0 }}>{label}</p>
                      <p data-testid={`dues-type-${pt.party_type}-position`} style={{ fontSize: 12, color: '#64748b', margin: '2px 0 0' }}>
                        {partyWord(pt.individuals.length)} · <span style={{ color: '#dc2626', fontWeight: 700 }}>Dues {fmt(pt.subtotal.dues)}</span> · <span style={{ color: '#059669', fontWeight: 700 }}>Advance {fmt(pt.subtotal.advance)}</span>
                        {'principal_due' in pt.subtotal && <> · <span style={{ color: '#0891b2', fontWeight: 700 }}>Principal due {fmt(pt.subtotal.principal_due)} · Interest due {fmt(pt.subtotal.interest_due)}</span></>}
                      </p>
                    </div>
                    {open ? <ChevronUp size={18} color={color} /> : <ChevronDown size={18} color={color} />}
                  </div>
                  {open && (
                    <div style={{ border: '1px solid #e2e8f0', borderRadius: 10, overflow: 'clip', marginTop: 6 }}>
                      {pt.individuals.map((ind, i) => {
                        const showSites = openParty[ind.party_id] === true;
                        return (
                          <React.Fragment key={ind.party_id}>
                            <DuesRow no={i + 1} value={ind.subtotal} size={14} tone="#fff" testId={`dues-party-${ind.party_id}`}
                              name={<>{ind.party_name}<LoanSplit value={ind.subtotal} testId={`dues-party-${ind.party_id}-loan`} />{ind.rows.length > 0 && (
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
            <TdsNote tds={grand.tds_total} asOf={asOf} unread={data.unread} />
          </div>
        )}
      </div>
    </ModalShell>
  );
};
