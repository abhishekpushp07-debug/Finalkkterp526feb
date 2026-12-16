import React, { useEffect, useState } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';
import { sumPositions, PosHeader, PosCells, FinalSummary, PositionDrill, IncompleteNote, exportPositions, POS_GRID, POS_MIN_WIDTH } from '../positionParts';
import { DateRow, ModalHeader, ModalShell, SearchBar } from '../DrilldownShared';
import { ExportButtons } from '../reports/rangeExportKit';
import { BillPartsNote } from './BillPartsNote';
import { BodyNote, PickList, Spinner, periodQuery, useReport } from './insightModalKit';

const TEAL = '#0f766e';
const TYPE_COLORS = { supplier: '#0f766e', staff: '#7c3aed', lender: '#ca8a04', contractor: '#0891b2', labour: '#ea580c' };
const typeColor = type => TYPE_COLORS[type?.toLowerCase()] || '#475569';
const typeName = type => String(type || 'party').replace(/_/g, ' ');
const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`, has = (text, q) => !q || String(text || '').toLowerCase().includes(q);
const toggleIn = setter => id => setter(p => (p.includes(id) ? p.filter(x => x !== id) : [...p, id]));
const flip = (setter, key) => () => setter(p => ({ ...p, [key]: !p[key] }));
const sitesOf = rows => [...new Map(rows.map(r => [r.site_id, { id: r.site_id, name: r.site_name }])).values()];
const LOAD_ERROR = 'Report load nahi hui. Sites ya taarikh kam karke dobara dekhiye.';
const FOOT = { textAlign: 'center', fontSize: 12, color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.1em', padding: '12px 0 4px', margin: 0 };
const SMALL_BTN = { fontSize: 12, fontWeight: 700, background: 'none', border: 'none', padding: 0, cursor: 'pointer' };

const usePeriod = period => {
  const [dateFrom, setDateFrom] = useState(period?.from || '');
  const [dateTo, setDateTo] = useState(period?.to || '');
  return { dateFrom, dateTo, setDateFrom, setDateTo };
};

const PosRow = ({ no, name, pos, tone = '#fff', size = 13, onClick, testId, rowTestId }) => (
  <div data-testid={rowTestId} onClick={onClick} className={onClick ? 'dd-hover' : undefined}
    style={{ display: 'grid', gridTemplateColumns: POS_GRID, padding: '10px 8px', alignItems: 'start', background: tone, borderTop: '1px solid #eef2f7', cursor: onClick ? 'pointer' : 'default' }}>
    <div style={{ fontSize: 12, color: '#94a3b8', padding: '0 6px' }}>{no}</div>
    <div style={{ padding: '0 6px', fontSize: size, fontWeight: 700, color: '#334155' }}>{name}</div>
    <PosCells pos={pos} testId={testId} size={size} />
  </div>
);

const GrandCard = ({ prefix, color, tone, title = 'Grand Total', caption, pos, period }) => (
  <div data-testid={`${prefix}-grand-total`} style={{ borderRadius: 12, overflow: 'clip', border: `2px solid ${color}`, marginBottom: 12 }}>
    <div style={{ background: color, padding: '8px 14px' }}><p className="dd-pin" style={{ fontSize: 13, fontWeight: 900, color: '#fff', margin: 0, textTransform: 'uppercase', letterSpacing: '0.08em' }}>{title}</p></div>
    <PosRow no="" name={caption} pos={pos} tone={tone} size={15} testId={`${prefix}-grand`} />
    <FinalSummary pos={pos} period={period} testId={`${prefix}-final`} />
  </div>
);

const ExportRow = ({ prefix, count, noun, onExport }) => (
  <div className="dd-pin" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10, flexWrap: 'wrap', marginBottom: 12 }}>
    <p data-testid={`${prefix}-count`} style={{ fontSize: 14, fontWeight: 700, color: '#475569', margin: 0 }}>{plural(count, noun)}</p>
    <ExportButtons testId={`${prefix}-export`} disabled={!count} onExport={onExport} />
  </div>
);

const Group = ({ testId, color, title, tag, note, open, onToggle, totalName, total, totalTestId, children }) => (
  <div data-testid={testId} style={{ marginBottom: 14 }}>
    <div className="dd-pin dd-hover" data-testid={`${testId}-toggle`} role="button" aria-expanded={open} onClick={onToggle}
      style={{ background: `color-mix(in srgb, ${color} 7%, #fff)`, border: `2px solid color-mix(in srgb, ${color} 30%, #fff)`, borderRadius: 12, padding: '11px 14px', display: 'flex', alignItems: 'center', gap: 12, cursor: 'pointer' }}>
      <div style={{ width: 32, height: 32, borderRadius: 9, background: color, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 15, fontWeight: 900, color: '#fff', flexShrink: 0 }}>{String(title).charAt(0).toUpperCase()}</div>
      <div style={{ flex: 1, minWidth: 0 }}>
        <p style={{ fontSize: 15, fontWeight: 900, color, margin: 0, overflowWrap: 'anywhere', textTransform: 'capitalize' }}>
          {title}{tag && <span style={{ fontSize: 12, fontWeight: 700, color: '#64748b', marginLeft: 8, textTransform: 'uppercase' }}>{tag}</span>}
        </p>
        <p style={{ fontSize: 12, color: '#64748b', margin: '2px 0 0' }}>{note} · {open ? 'tap to hide' : 'tap to open'}</p>
      </div>
      {open ? <ChevronUp size={18} color={color} /> : <ChevronDown size={18} color={color} />}
    </div>
    <div style={{ border: '1px solid #e2e8f0', borderRadius: 10, overflow: 'clip', marginTop: 6 }}>
      <PosRow no="∑" name={totalName} pos={total} tone={`color-mix(in srgb, ${color} 5%, #fff)`} testId={totalTestId} />
      {open && children}
    </div>
  </div>
);

// One wide sheet for the four Current Status comparisons: header, period, filters, then the scrolling table.
const Sheet = ({ prefix, icon, title, subtitle, gradient, color, onClose, dates, filters, report, drill, children }) => (
  <ModalShell onClose={onClose} testId={`${prefix}-modal`} after={drill}>
    <ModalHeader icon={icon} title={title} subtitle={subtitle} gradient={gradient} onClose={onClose} closeTestId="modal-close-btn">
      <DateRow {...dates} testId={prefix} updating={report.updating} />
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>{filters}</div>
    </ModalHeader>
    <div className="dd-scroll">
      {report.loading && !report.data && <Spinner color={color} testId={`${prefix}-loading`} />}
      {!report.loading && !report.data && <BodyNote testId={`${prefix}-error`} color="#dc2626">{LOAD_ERROR}</BodyNote>}
      {report.data && <div className="dd-body" style={{ minWidth: POS_MIN_WIDTH, ...(report.updating ? { opacity: 0.6, pointerEvents: 'none' } : {}) }}>{children()}</div>}
    </div>
  </ModalShell>
);

const Empty = ({ testId, children }) => <div className="dd-pin"><BodyNote testId={testId}>{children}</BodyNote></div>;
const periodText = (data, dates) => `${data?.period?.from || dates.dateFrom} → ${data?.period?.to || dates.dateTo}`;

// Concurrent Supplier Report: each supplier with its sites.
export const SupplierAggModal = ({ onClose, period }) => {
  const dates = usePeriod(period);
  const report = useReport(`/api/simple-reports/company/supplier-aggregate?${periodQuery(dates.dateFrom, dates.dateTo)}`);
  const [search, setSearch] = useState('');
  const [selSuppliers, setSelSuppliers] = useState([]);
  const [selSites, setSelSites] = useState([]);
  const [menu, setMenu] = useState('');
  const [open, setOpen] = useState({});
  const [drill, setDrill] = useState(null);
  const menuOf = name => ({ open: menu === name, onOpen: () => setMenu(m => (m === name ? '' : name)) });

  const suppliers = report.data?.suppliers || [];
  const q = search.trim().toLowerCase();
  const shown = suppliers
    .filter(s => has(s.supplier_name, q) && (!selSuppliers.length || selSuppliers.includes(s.supplier_id)))
    .map(s => {
      if (!selSites.length) return s;
      const rows = (s.rows || []).filter(r => selSites.includes(r.site_id));
      return rows.length ? { ...s, rows, subtotal: sumPositions(rows) } : null;
    })
    .filter(Boolean);
  const grand = sumPositions(shown.map(s => s.subtotal));
  const exportFile = format => exportPositions(format, shown.map(s => ({ title: s.supplier_name, rows: (s.rows || []).map(r => ({ b: r.site_name, pos: r })), subtotal: { pos: s.subtotal } })), grand,
    { filename: 'concurrent_supplier_report', title: 'Concurrent Supplier Report', period: report.data.period, cols: ['Supplier', 'Site'] });

  return (
    <Sheet prefix="supplier-agg" icon="🏭" title="Concurrent Supplier Report" subtitle={`${plural(shown.length, 'supplier')} with entries · ${periodText(report.data, dates)}`}
      gradient={[TEAL, '#0891b2']} color={TEAL} onClose={onClose} dates={dates} report={report}
      drill={drill && <PositionDrill title={drill.supplierName} subtitle={`${drill.site_name} · Row #${drill.serial}`} pos={drill} period={report.data?.period} color={TEAL} onClose={() => setDrill(null)} />}
      filters={<>
        <SearchBar search={search} setSearch={setSearch} placeholder="Search supplier…" testId="supplier-agg-search" />
        <PickList noun="Suppliers" testId="supplier-agg-supplier-filter" color={TEAL} {...menuOf('supplier')} options={suppliers.map(s => ({ id: s.supplier_id, name: s.supplier_name }))}
          selected={selSuppliers} onToggle={toggleIn(setSelSuppliers)} onClear={() => setSelSuppliers([])} />
        <PickList noun="Sites" testId="supplier-agg-site-filter" color={TEAL} {...menuOf('site')} options={sitesOf(suppliers.flatMap(s => s.rows || []))}
          selected={selSites} onToggle={toggleIn(setSelSites)} onClear={() => setSelSites([])} />
      </>}>
      {() => <>
        <GrandCard prefix="supplier-agg" color={TEAL} tone="#f0fdfa" caption="All Selected Suppliers · All Selected Sites" pos={grand} period={report.data.period} /><BillPartsNote parts={grand.bill_parts} />
        <ExportRow prefix="supplier-agg" count={shown.length} noun="supplier" onExport={exportFile} />
        <PosHeader color={TEAL} name="Supplier / Site" testId="supplier-agg-header" />
        {!shown.length && <Empty testId="supplier-agg-empty">No suppliers found</Empty>}
        {shown.map(sup => (
          <Group key={sup.supplier_id} testId={`supplier-agg-supplier-${sup.supplier_id}`} color={TEAL} title={sup.supplier_name} tag={sup.party_type && typeName(sup.party_type)}
            note={plural((sup.rows || []).length, 'site')} open={open[sup.supplier_id] === true} onToggle={flip(setOpen, sup.supplier_id)}
            totalName="Subtotal" total={sup.subtotal} totalTestId={`supplier-agg-subtotal-${sup.supplier_id}`}>
            {(sup.rows || []).map((row, i) => (
              <PosRow key={row.site_id || 'unassigned'} no={row.serial} name={row.site_name} pos={row} tone={i % 2 ? '#f8fafc' : '#fff'} testId={`supplier-agg-row-${row.serial}`}
                onClick={() => setDrill({ supplierName: sup.supplier_name, ...row })} />
            ))}
          </Group>
        ))}
        <p className="dd-pin" style={FOOT}>Status = Paid − Bill · Balance till end = party ledger closing · Excludes internal transfers</p>
      </>}
    </Sheet>
  );
};

// Concurrent Party (except suppliers): every non-supplier party, grouped by party type.
export const PartyAggModal = ({ onClose, period }) => {
  const COLOR = '#312e81';
  const dates = usePeriod(period);
  const report = useReport(`/api/simple-reports/company/party-individual-aggregate?${periodQuery(dates.dateFrom, dates.dateTo)}`);
  const [search, setSearch] = useState('');
  const [selTypes, setSelTypes] = useState([]);
  const [selInds, setSelInds] = useState([]);
  const [selSites, setSelSites] = useState([]);
  const [menu, setMenu] = useState('');
  const [open, setOpen] = useState({});
  const [drill, setDrill] = useState(null);
  const menuOf = name => ({ open: menu === name, onOpen: () => setMenu(m => (m === name ? '' : name)) });

  const types = (report.data?.party_types || []).filter(pt => pt.party_type !== 'supplier');   // Phase 2.7: only the Supplier type stays out
  const label = pt => pt.label || typeName(pt.party_type);
  const inType = types.filter(pt => !selTypes.length || selTypes.includes(pt.party_type));
  const q = search.trim().toLowerCase();
  const shown = inType.map(pt => {
    const individuals = pt.individuals
      .filter(ind => has(ind.party_name, q) && (!selInds.length || selInds.includes(ind.party_id)))
      .map(ind => {
        if (!selSites.length) return ind;
        const rows = (ind.rows || []).filter(r => selSites.includes(r.site_id));
        return rows.length ? { ...ind, rows, subtotal: sumPositions(rows) } : null;
      })
      .filter(Boolean);
    return individuals.length ? { ...pt, individuals, type_subtotal: sumPositions(individuals.map(i => i.subtotal)) } : null;
  }).filter(Boolean);
  const grand = sumPositions(shown.map(pt => pt.type_subtotal));
  const exportFile = format => exportPositions(format, shown.map(pt => ({ title: `${label(pt)} (${pt.individuals.length})`, rows: pt.individuals.map(ind => ({ b: ind.party_name, pos: ind.subtotal })), subtotal: { pos: pt.type_subtotal } })), grand,
    { filename: 'concurrent_party_report', title: 'Concurrent Party (Except Suppliers)', period: report.data.period, cols: ['Party Type', 'Individual'] });

  return (
    <Sheet prefix="party-agg" icon="👥" title="Concurrent Party (Except Suppliers)" subtitle={`${plural(shown.length, 'type')} · ${periodText(report.data, dates)}`}
      gradient={['#1e1b4b', COLOR]} color={COLOR} onClose={onClose} dates={dates} report={report}
      drill={drill && <PositionDrill title={drill.partyName} subtitle={typeName(drill.partyType)} pos={drill} period={report.data?.period} color={COLOR} onClose={() => setDrill(null)} />}
      filters={<>
        <SearchBar search={search} setSearch={setSearch} placeholder="Search individual…" testId="party-agg-search" />
        <PickList noun="Party Types" testId="party-agg-type-filter" color={COLOR} {...menuOf('type')} options={types.map(pt => ({ id: pt.party_type, name: label(pt) }))}
          selected={selTypes} onToggle={id => { toggleIn(setSelTypes)(id); setSelInds([]); }} onClear={() => { setSelTypes([]); setSelInds([]); }} />
        <PickList noun="Individuals" testId="party-agg-individual-filter" color={COLOR} {...menuOf('individual')} options={inType.flatMap(pt => pt.individuals.map(ind => ({ id: ind.party_id, name: ind.party_name })))}
          selected={selInds} onToggle={toggleIn(setSelInds)} onClear={() => setSelInds([])} />
        <PickList noun="Sites" testId="party-agg-site-filter" color={COLOR} {...menuOf('site')} options={sitesOf(types.flatMap(pt => pt.individuals.flatMap(ind => ind.rows || [])))}
          selected={selSites} onToggle={toggleIn(setSelSites)} onClear={() => setSelSites([])} />
      </>}>
      {() => <>
        <IncompleteNote list={report.data.incomplete_parties} testId="party-agg-incomplete" />
        <GrandCard prefix="party-agg" color={COLOR} tone="#f5f3ff" caption="All Selected Types · All Individuals" pos={grand} period={report.data.period} />
        <ExportRow prefix="party-agg" count={shown.reduce((n, pt) => n + pt.individuals.length, 0)} noun="individual" onExport={exportFile} />
        <PosHeader color={COLOR} name="Individual" testId="party-agg-header" />
        {!shown.length && <Empty testId="party-agg-empty">No matching parties</Empty>}
        {shown.map(pt => (
          <Group key={pt.party_type} testId={`party-agg-type-${pt.party_type}`} color={typeColor(pt.party_type)} title={label(pt)} note={plural(pt.individuals.length, 'individual')}
            open={open[pt.party_type] === true} onToggle={flip(setOpen, pt.party_type)} totalName={`${label(pt)} Total`} total={pt.type_subtotal} totalTestId={`party-agg-type-total-${pt.party_type}`}>
            {pt.individuals.map((ind, i) => (
              <PosRow key={ind.party_id} no={i + 1} pos={ind.subtotal} tone={i % 2 ? '#f8fafc' : '#fff'} testId={`party-agg-ind-${ind.party_id}`}
                onClick={() => setDrill({ partyName: ind.party_name, partyType: pt.party_type, ...ind.subtotal })}
                name={<>{ind.party_name}{ind.ledger_error && <span data-testid={`party-agg-ledger-error-${ind.party_id}`} style={{ display: 'block', fontSize: 12, color: '#dc2626', fontWeight: 700 }}>Ledger error: {ind.ledger_error}</span>}</>} />
            ))}
          </Group>
        ))}
        <p className="dd-pin" style={FOOT}>Status = Paid − Bill · Lender: loan principal + interest vs repayments · Staff: salary earned vs salary paid + advance</p>
      </>}
    </Sheet>
  );
};

// Concurrent Site Report: each site with the suppliers working on it.
export const ConcurrentSupplierModal = ({ onClose, period }) => {
  const dates = usePeriod(period);
  const report = useReport(`/api/simple-reports/company/concurrent-suppliers?${periodQuery(dates.dateFrom, dates.dateTo)}`);
  const [search, setSearch] = useState('');
  const [selSuppliers, setSelSuppliers] = useState([]);
  const [selSites, setSelSites] = useState([]);
  const [menu, setMenu] = useState('');
  const [open, setOpen] = useState({});
  const [drill, setDrill] = useState(null);
  const menuOf = name => ({ open: menu === name, onOpen: () => setMenu(m => (m === name ? '' : name)) });

  const suppliers = report.data?.suppliers || [];
  const unassigned = suppliers.some(s => (s.site_breakdown || []).some(sb => !sb.site_id));
  const sites = [...(report.data?.all_sites || []), ...(unassigned ? [{ id: null, name: 'Unassigned' }] : [])];
  const q = search.trim().toLowerCase();
  const shown = sites
    .filter(site => (!selSites.length || selSites.includes(site.id)) && has(site.name, q))
    .map(site => {
      const rows = suppliers
        .filter(s => !selSuppliers.length || selSuppliers.includes(s.supplier_id))
        .flatMap(s => (s.site_breakdown || []).filter(sb => (sb.site_id || null) === site.id).slice(0, 1).map(sb => ({ ...sb, supplier_id: s.supplier_id, supplier_name: s.supplier_name })));
      return rows.length ? { ...site, key: site.id || 'unassigned', suppliers: rows, subtotal: sumPositions(rows) } : null;
    })
    .filter(Boolean);
  const grand = sumPositions(shown.map(s => s.subtotal));
  const exportFile = format => exportPositions(format, shown.map(site => ({ title: site.name, rows: site.suppliers.map(s => ({ b: s.supplier_name, pos: s })), subtotal: { pos: site.subtotal } })), grand,
    { filename: 'concurrent_site_report', title: 'Concurrent Site Report', period: report.data.period, cols: ['Site', 'Supplier'] });

  return (
    <Sheet prefix="site-report" icon="🏗️" title="Concurrent Site Report" subtitle={`Site-wise · ${plural(shown.length, 'site')} · ${periodText(report.data, dates)}`}
      gradient={[TEAL, '#0891b2']} color={TEAL} onClose={onClose} dates={dates} report={report}
      drill={drill && <PositionDrill title={drill.supplier_name} subtitle={drill.siteName} pos={drill} period={report.data?.period} color={TEAL} onClose={() => setDrill(null)} />}
      filters={<>
        <SearchBar search={search} setSearch={setSearch} placeholder="Search site…" testId="site-report-search" />
        <PickList noun="Suppliers" testId="site-report-supplier-filter" color={TEAL} {...menuOf('supplier')} options={suppliers.map(s => ({ id: s.supplier_id, name: s.supplier_name }))}
          selected={selSuppliers} onToggle={toggleIn(setSelSuppliers)} onClear={() => setSelSuppliers([])} />
        <PickList noun="Sites" testId="site-report-site-filter" color={TEAL} {...menuOf('site')} options={sites} selected={selSites} onToggle={toggleIn(setSelSites)} onClear={() => setSelSites([])} />
      </>}>
      {() => <>
        <GrandCard prefix="site-report" color={TEAL} tone="#f0fdfa" caption="All Selected Sites · All Selected Suppliers" pos={grand} period={report.data.period} />
        <ExportRow prefix="site-report" count={shown.length} noun="site" onExport={exportFile} />
        <PosHeader color={TEAL} name="Supplier" testId="site-report-header" />
        {!shown.length && <Empty testId="site-report-empty">No data found</Empty>}
        {shown.map(site => (
          <Group key={site.key} testId={`site-report-site-${site.key}`} color={TEAL} title={site.name} tag={site.status && site.status !== 'active' ? site.status : null}
            note={plural(site.suppliers.length, 'supplier')} open={open[site.key] === true} onToggle={flip(setOpen, site.key)}
            totalName={`${site.name} Total`} total={site.subtotal} totalTestId={`site-report-site-total-${site.key}`}>
            {site.suppliers.map((sup, i) => (
              <PosRow key={sup.supplier_id} no={i + 1} name={sup.supplier_name} pos={sup} tone={i % 2 ? '#f8fafc' : '#fff'} testId={`site-report-row-${site.key}-${sup.supplier_id}`}
                onClick={() => setDrill({ siteName: site.name, ...sup })} />
            ))}
          </Group>
        ))}
        <p className="dd-pin" style={FOOT}>Status = Paid − Bill · Balance till end = party ledger closing · Excludes transfer bills</p>
      </>}
    </Sheet>
  );
};

// Concurrent Party (site-wise): every party with its site-wise position; the site filter is applied by the server.
export const ConcurrentPartyModal = ({ onClose, period }) => {
  const COLOR = '#4f46e5';
  const dates = usePeriod(period);
  const [selSites, setSelSites] = useState([]);
  const [siteOptions, setSiteOptions] = useState([]);
  const report = useReport(`/api/simple-reports/company/concurrent-parties?site_ids=${selSites.join(',') || 'all'}&${periodQuery(dates.dateFrom, dates.dateTo)}`);
  const [search, setSearch] = useState('');
  const [menu, setMenu] = useState(false);
  const [open, setOpen] = useState({});
  const [drill, setDrill] = useState(null);
  const data = report.data;
  useEffect(() => {
    if (data?.all_sites) setSiteOptions(prev => [...new Map([...prev, ...data.all_sites].map(x => [x.id, x])).values()]);
  }, [data]);

  const q = search.trim().toLowerCase();
  const shown = (data?.parties || []).filter(p => has(p.party_name, q));
  const grand = q ? sumPositions(shown) : data?.grand_total;
  const exportFile = format => exportPositions(format, shown.map(p => ({ title: `${p.party_name} (${typeName(p.party_type)})`, rows: (p.site_breakdown || []).map(sr => ({ b: sr.site_name, pos: sr })), subtotal: { pos: p } })), grand,
    { filename: 'concurrent_party_sitewise_report', title: 'Concurrent Party Report', period: data.period, cols: ['Party', 'Site'] });

  return (
    <Sheet prefix="concurrent-party" icon="👥" title="Concurrent Party" subtitle={`Site-wise · ${periodText(data, dates)} · ${plural(shown.length, 'party').replace('partys', 'parties')}`}
      gradient={[COLOR, '#7c3aed']} color={COLOR} onClose={onClose} dates={dates} report={report}
      drill={drill && <PositionDrill title={drill.party_name} subtitle={typeName(drill.party_type)} pos={drill} period={data?.period} color={COLOR} onClose={() => setDrill(null)} />}
      filters={<>
        <SearchBar search={search} setSearch={setSearch} placeholder="Search party name…" testId="concurrent-party-search" />
        <PickList noun="Sites" testId="concurrent-party-site-filter" color={COLOR} open={menu} onOpen={() => setMenu(m => !m)} options={siteOptions}
          selected={selSites} onToggle={toggleIn(setSelSites)} onClear={() => setSelSites([])} />
      </>}>
      {() => <>
        <IncompleteNote list={data.incomplete_parties} testId="concurrent-party-incomplete" />
        <GrandCard prefix="concurrent-party" color={COLOR} tone="#f8fafc" title={q ? 'Grand Total — Search Result' : 'Grand Total — All Parties'}
          caption={`${q ? `Matching “${search.trim()}”` : 'All'} · ${selSites.length ? plural(selSites.length, 'site') : 'All Sites'}`} pos={grand} period={data.period} />
        <ExportRow prefix="concurrent-party" count={shown.length} noun="row" onExport={exportFile} />
        <PosHeader color={COLOR} name="Name / Site" testId="concurrent-party-header" />
        {!shown.length && <Empty testId="concurrent-party-empty">No parties found</Empty>}
        {shown.map((pty, i) => {
          const siteRows = pty.site_breakdown || [];
          const showSites = open[pty.party_id] === true;
          const color = typeColor(pty.party_type);
          return (
            <div key={pty.party_id} data-testid={`concurrent-party-${pty.party_id}`} style={{ marginBottom: 8, borderRadius: 10, overflow: 'clip', border: '1px solid #e2e8f0' }}>
              <PosRow no={i + 1} pos={pty} size={14} testId={`concurrent-party-row-${pty.party_id}`} onClick={() => setDrill(pty)}
                name={<>
                  {pty.party_name}
                  <span style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 4, flexWrap: 'wrap' }}>
                    <span style={{ fontSize: 12, fontWeight: 800, padding: '2px 8px', borderRadius: 12, background: `color-mix(in srgb, ${color} 12%, #fff)`, color, textTransform: 'uppercase' }}>{typeName(pty.party_type)}</span>
                    <button type="button" data-testid={`concurrent-party-sites-${pty.party_id}`} onClick={e => { e.stopPropagation(); setOpen(p => ({ ...p, [pty.party_id]: !showSites })); }} style={{ ...SMALL_BTN, color: COLOR }}>
                      {showSites ? '▲ Hide sites' : `▼ ${plural(siteRows.length, 'site')}`}
                    </button>
                  </span>
                  {pty.ledger_error && <span data-testid={`concurrent-party-ledger-error-${pty.party_id}`} style={{ display: 'block', fontSize: 12, color: '#dc2626', fontWeight: 700 }}>Ledger error: {pty.ledger_error}</span>}
                </>} />
              {showSites && siteRows.map((sr, ri) => (
                <PosRow key={sr.site_id || 'unassigned'} no="↳" name={sr.site_name} pos={sr} tone={ri % 2 ? '#fff' : '#f8fafc'} testId={`concurrent-party-site-${pty.party_id}-${sr.site_id || 'unassigned'}`} />
              ))}
            </div>
          );
        })}
        <p className="dd-pin" style={FOOT}>Status = Paid − Bill · Balance till end = party ledger closing · Excludes transfer bills</p>
      </>}
    </Sheet>
  );
};
