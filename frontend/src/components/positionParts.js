/**
 * Shared pieces for the Current Status comparisons (#33–#36).
 * Custom formula kept: Status = Paid − Bill. Bill/Paid parts come from each party's own ledger rows.
 */
import React from 'react';
import { X } from 'lucide-react';
import { saveAs } from 'file-saver';
import { loadXlsx, loadPdf } from '../utils/exportLibs';

const paise = v => Math.round((v || 0) * 100);
const plain = v => (Math.abs(paise(v)) / 100).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const r2 = v => paise(v) / 100;
export const fmt = v => (paise(v) < 0 ? `-₹${plain(v)}` : `₹${plain(v)}`);
const fmtPdf = v => (paise(v) < 0 ? `-${plain(v)}` : plain(v));

export const BILL_LABELS = { bills: 'Bills', opening: 'Opening due', salary: 'Salary earned', loan: 'Loan principal', interest: 'Interest', other: 'Other' };
export const PAY_LABELS = { cash: 'Cash/Bank paid', tds: 'TDS (your entry)', advance: 'Advance (net)', recovery: 'Salary recovery', opening_advance: 'Opening advance', other: 'Other' };
export const POS_GRID = '28px minmax(130px,1fr) 108px 108px 92px 100px 66px';
export const POS_MIN_WIDTH = 640;

export const remarkOf = v => { const r = Math.round(v || 0); return r < 0 ? 'DUE' : r > 0 ? 'ADVANCE' : 'SETTLED'; };
const statusColor = v => (Math.round(v || 0) < 0 ? '#dc2626' : Math.round(v || 0) > 0 ? '#059669' : '#94a3b8');
const addParts = (a, b) => { const o = { ...a }; Object.entries(b || {}).forEach(([k, v]) => { o[k] = (o[k] || 0) + v; }); return o; };
const ZERO = { bill_total: 0, pay_total: 0, before_balance: 0, bill_parts: {}, pay_parts: {} };

export const sumPositions = list => {
  const t = (list || []).reduce((acc, p) => ({
    bill_total: acc.bill_total + (p.bill_total || 0), pay_total: acc.pay_total + (p.pay_total || 0),
    before_balance: acc.before_balance + (p.before_balance || 0),
    bill_parts: addParts(acc.bill_parts, p.bill_parts), pay_parts: addParts(acc.pay_parts, p.pay_parts),
  }), ZERO);
  const status = t.pay_total - t.bill_total;
  const balance = t.before_balance + status;
  return { ...t, status, balance, remarks: remarkOf(status), balance_remarks: remarkOf(balance) };
};

export const RemarkTag = ({ r, testId }) => {
  const m = { DUE: ['#fef2f2', '#dc2626', '#fecaca'], ADVANCE: ['#f0fdf4', '#059669', '#bbf7d0'], SETTLED: ['#f8fafc', '#64748b', '#e2e8f0'] };
  const [bg, txt, bdr] = m[r] || m.SETTLED;
  return <span data-testid={testId} style={{ fontSize: 9, fontWeight: 800, padding: '2px 7px', borderRadius: 20, background: bg, color: txt, border: `1px solid ${bdr}`, letterSpacing: '0.06em' }}>{r}</span>;
};

export const PartsList = ({ parts, labels, testId }) => {
  const items = Object.entries(parts || {}).filter(([, v]) => paise(v) !== 0);
  if (!items.length) return null;
  return (
    <div data-testid={testId} style={{ marginTop: 2 }}>
      {items.map(([k, v]) => (
        <p key={k} style={{ fontSize: 8, color: '#94a3b8', margin: 0, lineHeight: 1.35, fontWeight: 600 }}>{labels[k] || k} {fmt(v)}</p>
      ))}
    </div>
  );
};

export const PosHeader = ({ color, name, testId }) => (
  <div data-testid={testId} style={{ position: 'sticky', top: 0, zIndex: 10, background: color, borderRadius: 10, padding: '8px', display: 'grid', gridTemplateColumns: POS_GRID, gap: 2, marginBottom: 8 }}>
    {['#', name, 'Bill Value', 'Paid', 'Period Status', 'Balance till end', 'Remark'].map((h, i) => (
      <div key={h} style={{ fontSize: 8, fontWeight: 800, color: 'rgba(255,255,255,0.85)', textTransform: 'uppercase', letterSpacing: '0.08em', textAlign: i > 1 && i < 6 ? 'right' : 'left', padding: '0 4px' }}>{h}</div>
    ))}
  </div>
);

export const PosCells = ({ pos, testId, parts = true, size = 10 }) => (
  <>
    <div style={{ textAlign: 'right', padding: '0 4px' }}>
      <p data-testid={`${testId}-bill`} style={{ fontSize: size, fontWeight: 800, color: '#7c3aed', margin: 0 }}>{fmt(pos.bill_total)}</p>
      {parts && <PartsList parts={pos.bill_parts} labels={BILL_LABELS} testId={`${testId}-bill-parts`} />}
    </div>
    <div style={{ textAlign: 'right', padding: '0 4px' }}>
      <p data-testid={`${testId}-paid`} style={{ fontSize: size, fontWeight: 800, color: '#0891b2', margin: 0 }}>{fmt(pos.pay_total)}</p>
      {parts && <PartsList parts={pos.pay_parts} labels={PAY_LABELS} testId={`${testId}-paid-parts`} />}
    </div>
    <p data-testid={`${testId}-status`} style={{ fontSize: size, fontWeight: 800, color: statusColor(pos.status), margin: 0, textAlign: 'right', padding: '0 4px' }}>{fmt(pos.status)}</p>
    <div style={{ textAlign: 'right', padding: '0 4px' }}>
      <p data-testid={`${testId}-balance`} style={{ fontSize: size + 1, fontWeight: 900, color: statusColor(pos.balance), margin: 0 }}>{fmt(pos.balance)}</p>
      {paise(pos.before_balance) !== 0 && <p data-testid={`${testId}-before`} style={{ fontSize: 8, color: '#94a3b8', margin: 0, fontWeight: 600 }}>incl. earlier {fmt(pos.before_balance)}</p>}
    </div>
    <div style={{ padding: '0 4px' }}><RemarkTag r={pos.balance_remarks || remarkOf(pos.balance)} testId={`${testId}-remark`} /></div>
  </>
);

export const FinalSummary = ({ pos, period, testId }) => (
  <div data-testid={testId} style={{ padding: '10px 12px', borderTop: '1px dashed #cbd5e1', background: '#fff', position: 'sticky', left: 0, maxWidth: 'calc(100vw - 32px)', boxSizing: 'border-box', overflowWrap: 'anywhere' }}>
    <p style={{ fontSize: 10, color: '#475569', margin: '0 0 3px', fontFamily: 'monospace' }}>
      This period ({period?.from} → {period?.to}): Paid {fmt(pos.pay_total)} − Bill {fmt(pos.bill_total)} = <b style={{ color: statusColor(pos.status) }}>{fmt(pos.status)} {remarkOf(pos.status)}</b>
    </p>
    <p style={{ fontSize: 10, color: '#475569', margin: '0 0 3px', fontFamily: 'monospace' }}>Carried from before {period?.from}: {fmt(pos.before_balance)}</p>
    <p style={{ fontSize: 11, color: '#0f172a', margin: 0, fontWeight: 900 }}>
      Final balance till {period?.to}: <span data-testid={`${testId}-balance`} style={{ color: statusColor(pos.balance) }}>{fmt(pos.balance)} {remarkOf(pos.balance)}</span>
    </p>
  </div>
);

const DrillLines = ({ title, parts, labels, total, color, testId }) => (
  <div data-testid={testId} style={{ borderRadius: 10, border: '1px solid #e2e8f0', marginBottom: 8, overflow: 'hidden' }}>
    <p style={{ fontSize: 9, fontWeight: 800, color, margin: 0, padding: '6px 10px', background: '#f8fafc', textTransform: 'uppercase', letterSpacing: '0.08em' }}>{title}</p>
    {Object.entries(parts || {}).filter(([, v]) => paise(v) !== 0).map(([k, v]) => (
      <div key={k} style={{ display: 'flex', justifyContent: 'space-between', padding: '5px 10px' }}>
        <p style={{ fontSize: 10, color: '#64748b', margin: 0 }}>{labels[k] || k}</p><p style={{ fontSize: 10, fontWeight: 700, color: '#334155', margin: 0 }}>{fmt(v)}</p>
      </div>
    ))}
    <div style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 10px', borderTop: '1px solid #f1f5f9' }}>
      <p style={{ fontSize: 10, fontWeight: 800, color, margin: 0 }}>Total</p><p style={{ fontSize: 11, fontWeight: 900, color, margin: 0 }}>{fmt(total)}</p>
    </div>
  </div>
);

export const PositionDrill = ({ title, subtitle, pos, period, color, onClose }) => (
  <div data-testid="position-drill" style={{ position: 'fixed', inset: 0, zIndex: 10000, background: 'rgba(15,23,42,0.6)', backdropFilter: 'blur(4px)', display: 'flex', alignItems: 'flex-end' }} onClick={onClose}>
    <div onClick={e => e.stopPropagation()} style={{ width: '100%', maxWidth: 440, margin: '0 auto', maxHeight: '80vh', background: '#fff', borderRadius: '18px 18px 0 0', overflow: 'hidden', display: 'flex', flexDirection: 'column', animation: 'slideUp 0.22s cubic-bezier(.4,0,.2,1)' }}>
      <div style={{ padding: '12px 16px 10px', background: '#f8fafc', borderBottom: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <p data-testid="position-drill-title" style={{ fontSize: 12, fontWeight: 900, color, margin: '0 0 2px' }}>{title}</p>
          <p style={{ fontSize: 9, color: '#64748b', margin: 0, textTransform: 'capitalize' }}>{subtitle}</p>
        </div>
        <button data-testid="position-drill-close" onClick={onClose} style={{ width: 26, height: 26, borderRadius: '50%', background: 'rgba(0,0,0,0.06)', border: 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center' }}><X style={{ width: 12, height: 12, color: '#64748b' }} /></button>
      </div>
      <div style={{ overflowY: 'auto', padding: 14 }}>
        <DrillLines title="Bill side · what the party earned" parts={pos.bill_parts} labels={BILL_LABELS} total={pos.bill_total} color="#7c3aed" testId="position-drill-bill" />
        <DrillLines title="Paid side · what the party received" parts={pos.pay_parts} labels={PAY_LABELS} total={pos.pay_total} color="#0891b2" testId="position-drill-paid" />
        <div style={{ borderRadius: 10, border: `1px solid ${color}33`, overflow: 'hidden' }}>
          <FinalSummary pos={pos} period={period} testId="position-drill-final" />
        </div>
        <p style={{ fontSize: 9, color: '#94a3b8', margin: '8px 2px 0' }}>Same as the party ledger closing. TDS is counted only where you entered "Tax withheld" on a bill.</p>
      </div>
    </div>
  </div>
);

export const IncompleteNote = ({ list, testId }) => (list || []).length > 0 && (
  <div data-testid={testId} style={{ borderRadius: 10, background: '#fef2f2', border: '1px solid #fecaca', padding: '8px 12px', marginBottom: 10 }}>
    <p style={{ fontSize: 10, fontWeight: 800, color: '#b91c1c', margin: '0 0 3px' }}>{list.length} party ledger(s) could not be built — not included in totals</p>
    {list.map(p => <p key={p.party_id} style={{ fontSize: 9, color: '#7f1d1d', margin: 0 }}>{p.party_name}: {p.reason}</p>)}
  </div>
);

const BILL_KEYS = Object.keys(BILL_LABELS);
const PAY_KEYS = Object.keys(PAY_LABELS);
const partsText = (parts, labels) => Object.entries(parts || {}).filter(([, v]) => paise(v) !== 0).map(([k, v]) => `${labels[k] || k} ${fmtPdf(v)}`).join(' · ');
const excelLine = (a, b, p) => [a, b, ...BILL_KEYS.map(k => r2(p.bill_parts?.[k])), r2(p.bill_total), ...PAY_KEYS.map(k => r2(p.pay_parts?.[k])), r2(p.pay_total), r2(p.status), r2(p.before_balance), r2(p.balance), p.balance_remarks || remarkOf(p.balance)];
const pdfLine = (a, b, p) => [a, b, fmtPdf(p.bill_total), partsText(p.bill_parts, BILL_LABELS), fmtPdf(p.pay_total), partsText(p.pay_parts, PAY_LABELS), fmtPdf(p.status), fmtPdf(p.before_balance), fmtPdf(p.balance), p.balance_remarks || remarkOf(p.balance)];

// groups: [{ title, rows: [{ a, b, pos }], subtotal: { a, pos } }]
export const exportPositions = async (format, groups, grand, { filename, title, period, cols }) => {
  const periodText = `${period?.from} to ${period?.to}`;
  if (format === 'excel') {
    const head = [cols[0], cols[1], ...BILL_KEYS.map(k => BILL_LABELS[k]), 'Bill Value', ...PAY_KEYS.map(k => PAY_LABELS[k]), 'Paid', 'Period Status', 'Carried before', 'Balance till end', 'Remark'];
    const rows = [[title], [`Period: ${periodText}`], ['Status = Paid − Bill · Balance till end = party ledger closing (sign: + advance, − due)'], [], head];
    groups.forEach(g => {
      rows.push([g.title]);
      g.rows.forEach(r => rows.push(excelLine(r.a, r.b, r.pos)));
      if (g.subtotal) rows.push(excelLine(g.subtotal.a, '', g.subtotal.pos));
    });
    rows.push(excelLine('GRAND TOTAL', 'All selected', grand));
    const XLSX = await loadXlsx();
    const ws = XLSX.utils.aoa_to_sheet(rows);
    ws['!cols'] = head.map((h, i) => ({ wch: i < 2 ? 26 : 14 }));
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, 'Report');
    saveAs(new Blob([XLSX.write(wb, { bookType: 'xlsx', type: 'array' })], { type: 'application/octet-stream' }), `${filename}.xlsx`);
    return;
  }
  const { jsPDF, autoTable } = await loadPdf();
  const doc = new jsPDF({ orientation: 'landscape', unit: 'mm', format: 'a4' });
  doc.setFontSize(15); doc.setTextColor(15, 118, 110); doc.text(title, 14, 14);
  doc.setFontSize(8); doc.setTextColor(100, 116, 139);
  doc.text(`Period: ${periodText} · Status = Paid − Bill · Balance till end = party ledger closing`, 14, 20);
  const body = [], kinds = [];
  groups.forEach(g => {
    body.push([g.title, '', '', '', '', '', '', '', '', '']); kinds.push('group');
    g.rows.forEach(r => { body.push(pdfLine(r.a, r.b, r.pos)); kinds.push('row'); });
    if (g.subtotal) { body.push(pdfLine(g.subtotal.a, '', g.subtotal.pos)); kinds.push('subtotal'); }
  });
  body.push(pdfLine('GRAND TOTAL', 'All selected', grand)); kinds.push('grand');
  autoTable(doc, {
    head: [[cols[0], cols[1], 'Bill Value', 'Bill parts', 'Paid', 'Paid parts', 'Period Status', 'Carried before', 'Balance till end', 'Remark']],
    body, startY: 24, styles: { fontSize: 7, cellPadding: 1.6 },
    headStyles: { fillColor: [15, 118, 110], textColor: [255, 255, 255], fontStyle: 'bold' },
    columnStyles: { 2: { halign: 'right' }, 4: { halign: 'right' }, 6: { halign: 'right' }, 7: { halign: 'right' }, 8: { halign: 'right' }, 9: { halign: 'center' } },
    didParseCell: data => {
      if (data.section !== 'body') return;
      const kind = kinds[data.row.index];
      if (kind === 'group') { data.cell.styles.fillColor = [240, 253, 250]; data.cell.styles.textColor = [15, 118, 110]; data.cell.styles.fontStyle = 'bold'; }
      if (kind === 'subtotal') { data.cell.styles.fillColor = [240, 253, 244]; data.cell.styles.fontStyle = 'bold'; }
      if (kind === 'grand') { data.cell.styles.fillColor = [15, 118, 110]; data.cell.styles.textColor = [255, 255, 255]; data.cell.styles.fontStyle = 'bold'; }
      if (data.column.index === 9 && kind !== 'grand') {
        if (data.cell.raw === 'DUE') data.cell.styles.textColor = [220, 38, 38];
        if (data.cell.raw === 'ADVANCE') data.cell.styles.textColor = [5, 150, 105];
      }
    },
  });
  doc.save(`${filename}.pdf`);
};
