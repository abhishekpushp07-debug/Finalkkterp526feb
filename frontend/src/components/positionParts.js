/**
 * Shared pieces for the Current Status comparisons (#33–#36).
 * Custom formula kept: Status = Paid − Bill. Bill/Paid parts come from each party's own ledger rows.
 */
import React from 'react';
import { X } from 'lucide-react';
import { exportSummaryDetail } from './reports/rangeExportKit';
import { FullscreenToggle } from './ui/fullscreen-toggle';
import { useDrillPage } from '../hooks/useDrillPage';
import { DrillBack, DrillStyleSwitch, drillPageProps } from './DrillPageParts';

const paise = v => Math.round((v || 0) * 100);
const plain = v => (Math.abs(paise(v)) / 100).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const r2 = v => paise(v) / 100;
export const fmt = v => (paise(v) < 0 ? `-₹${plain(v)}` : `₹${plain(v)}`);
const fmtPdf = v => (paise(v) < 0 ? `-${plain(v)}` : plain(v));

export const BILL_LABELS = { bills: 'Bills', challans: 'Bina-bill challan', opening: 'Opening due', salary: 'Salary earned', loan: 'Loan principal', interest: 'Interest', other: 'Other' };
export const PAY_LABELS = { cash: 'Cash/Bank paid', tds: 'Individual TDS (your entry)', advance: 'Advance (net)', recovery: 'Salary recovery', opening_advance: 'Opening advance', other: 'Other' };
export const POS_GRID = 'var(--dd-no) minmax(var(--dd-first),1.3fr) repeat(4,minmax(var(--dd-col),1fr)) var(--dd-tag)';
export const POS_MIN_WIDTH = 'calc(var(--dd-no) + var(--dd-first) + 4 * var(--dd-col) + var(--dd-tag) + 60px)';

export const remarkOf = v => { const r = Math.round(v || 0); return r < 0 ? 'DUE' : r > 0 ? 'ADVANCE' : 'SETTLED'; };
export const statusColor = v => (Math.round(v || 0) < 0 ? '#dc2626' : Math.round(v || 0) > 0 ? '#059669' : '#94a3b8');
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
  return <span data-testid={testId} style={{ fontSize: 12, fontWeight: 800, padding: '3px 9px', borderRadius: 20, background: bg, color: txt, border: `1px solid ${bdr}`, letterSpacing: '0.05em', whiteSpace: 'nowrap' }}>{r}</span>;
};

// Kharcha Pocket 2: one short line wherever a yellow (un-billed challan) part shows.
export const ChallanNote = ({ parts, testId }) => (paise(parts?.challans || 0) !== 0
  ? <p style={{ fontSize: 11, color: '#64748b', margin: 0, padding: '6px 14px' }} data-testid={testId}>
    <b style={{ background: '#fef9c3', color: '#854d0e', padding: '0 4px', borderRadius: 4 }}>Peela</b> = challan jiska bill abhi nahi bana (baaki mein juda) · Final Rejected = ginti mein nahi</p> : null);

export const PartsList = ({ parts, labels, testId }) => {
  const items = Object.entries(parts || {}).filter(([, v]) => paise(v) !== 0);
  if (!items.length) return null;
  return (
    <div data-testid={testId} style={{ marginTop: 3 }}>
      {items.map(([k, v]) => (
        <p key={k} style={{ fontSize: 12, color: k === 'challans' ? '#a16207' : '#94a3b8', background: k === 'challans' ? '#fef9c3' : undefined, margin: 0, lineHeight: 1.4, fontWeight: 600 }}>{labels[k] || k} {fmt(v)}</p>
      ))}
    </div>
  );
};

export const PosHeader = ({ color, name, testId }) => (
  <div data-testid={testId} style={{ position: 'sticky', top: 0, zIndex: 10, background: color, borderRadius: 10, padding: '11px 8px', display: 'grid', gridTemplateColumns: POS_GRID, marginBottom: 10 }}>
    {['#', name, 'Bill Value', 'Paid', 'Period Status', 'Balance till end', 'Remark'].map((h, i) => (
      <div key={h} style={{ fontSize: 12, fontWeight: 800, color: 'rgba(255,255,255,0.9)', textTransform: 'uppercase', letterSpacing: '0.07em', textAlign: i > 1 && i < 6 ? 'right' : 'left', padding: '0 6px' }}>{h}</div>
    ))}
  </div>
);

const NUM = { margin: 0, fontWeight: 800, fontVariantNumeric: 'tabular-nums' };

export const PosCells = ({ pos, testId, parts = true, size = 13 }) => (
  <>
    <div style={{ textAlign: 'right', padding: '0 6px' }}>
      <p data-testid={`${testId}-bill`} style={{ ...NUM, fontSize: size, color: '#7c3aed' }}>{fmt(pos.bill_total)}</p>
      {parts && <PartsList parts={pos.bill_parts} labels={BILL_LABELS} testId={`${testId}-bill-parts`} />}
    </div>
    <div style={{ textAlign: 'right', padding: '0 6px' }}>
      <p data-testid={`${testId}-paid`} style={{ ...NUM, fontSize: size, color: '#0891b2' }}>{fmt(pos.pay_total)}</p>
      {parts && <PartsList parts={pos.pay_parts} labels={PAY_LABELS} testId={`${testId}-paid-parts`} />}
    </div>
    <p data-testid={`${testId}-status`} style={{ ...NUM, fontSize: size, color: statusColor(pos.status), textAlign: 'right', padding: '0 6px' }}>{fmt(pos.status)}</p>
    <div style={{ textAlign: 'right', padding: '0 6px' }}>
      <p data-testid={`${testId}-balance`} style={{ ...NUM, fontSize: size + 1, fontWeight: 900, color: statusColor(pos.balance) }}>{fmt(pos.balance)}</p>
      {paise(pos.before_balance) !== 0 && <p data-testid={`${testId}-before`} style={{ fontSize: 12, color: '#94a3b8', margin: 0, fontWeight: 600 }}>incl. earlier {fmt(pos.before_balance)}</p>}
    </div>
    <div style={{ padding: '0 6px' }}><RemarkTag r={pos.balance_remarks || remarkOf(pos.balance)} testId={`${testId}-remark`} /></div>
  </>
);

export const FinalSummary = ({ pos, period, testId }) => (
  <div data-testid={testId} className="dd-pin" style={{ padding: '12px 14px', borderTop: '1px dashed #cbd5e1', background: '#fff', overflowWrap: 'anywhere' }}>
    <p style={{ fontSize: 13, color: '#475569', margin: '0 0 4px', fontFamily: 'monospace' }}>
      This period ({period?.from} → {period?.to}): Paid {fmt(pos.pay_total)} − Bill {fmt(pos.bill_total)} = <b style={{ color: statusColor(pos.status) }}>{fmt(pos.status)} {remarkOf(pos.status)}</b>
    </p>
    <p style={{ fontSize: 13, color: '#475569', margin: '0 0 4px', fontFamily: 'monospace' }}>Carried from before {period?.from}: {fmt(pos.before_balance)}</p>
    <p style={{ fontSize: 15, color: '#0f172a', margin: 0, fontWeight: 900 }}>
      Final balance till {period?.to}: <span data-testid={`${testId}-balance`} style={{ color: statusColor(pos.balance) }}>{fmt(pos.balance)} {remarkOf(pos.balance)}</span>
    </p>
  </div>
);

const DrillLines = ({ title, parts, labels, total, color, testId }) => (
  <div data-testid={testId} style={{ borderRadius: 12, border: '1px solid #e2e8f0', marginBottom: 10, overflow: 'hidden' }}>
    <p style={{ fontSize: 12, fontWeight: 800, color, margin: 0, padding: '9px 14px', background: '#f8fafc', textTransform: 'uppercase', letterSpacing: '0.07em' }}>{title}</p>
    {Object.entries(parts || {}).filter(([, v]) => paise(v) !== 0).map(([k, v]) => (
      <div key={k} style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 14px', background: k === 'challans' ? '#fef9c3' : undefined }} data-testid={k === 'challans' ? `${testId}-challans` : undefined}>
        <p style={{ fontSize: 13, color: '#64748b', margin: 0 }}>{labels[k] || k}</p><p style={{ fontSize: 13, fontWeight: 700, color: '#334155', margin: 0 }}>{fmt(v)}</p>
      </div>
    ))}
    <ChallanNote parts={parts} testId={`${testId}-colours`} />
    <div style={{ display: 'flex', justifyContent: 'space-between', padding: '9px 14px', borderTop: '1px solid #f1f5f9' }}>
      <p style={{ fontSize: 13, fontWeight: 800, color, margin: 0 }}>Total</p><p style={{ fontSize: 15, fontWeight: 900, color, margin: 0 }}>{fmt(total)}</p>
    </div>
  </div>
);

export const PositionDrill = ({ title, subtitle, pos, period, color, onClose }) => {
  const page = useDrillPage('insights', onClose);
  return (
  <div data-testid="position-drill" style={{ position: 'fixed', inset: 0, zIndex: 10000, background: 'rgba(15,23,42,0.6)', backdropFilter: 'blur(4px)', display: 'flex', alignItems: 'flex-end' }} onClick={e => { e.stopPropagation(); onClose(); }}>
    <div className="dd-panel" data-fs-panel="" {...drillPageProps(page)} onClick={e => e.stopPropagation()}>
      <div style={{ padding: '16px 20px 14px', background: '#f8fafc', borderBottom: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12 }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10 }}>
          <DrillBack page={page} onClose={onClose} tone="dark" testId="position-drill-back" />
          <div>
            <p data-testid="position-drill-title" style={{ fontSize: 16, fontWeight: 900, color, margin: '0 0 3px' }}>{title}</p>
            <p style={{ fontSize: 13, color: '#64748b', margin: 0, textTransform: 'capitalize' }}>{subtitle}</p>
          </div>
        </div>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><DrillStyleSwitch area="insights" page={page} tone="dark" testId="position-drill-style" /><FullscreenToggle tone="dark" testId="position-drill-fullscreen" /><button data-testid="position-drill-close" onClick={onClose} aria-label="Close" className="drill-x" style={{ width: 32, height: 32, borderRadius: '50%', background: 'rgba(0,0,0,0.06)', border: 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}><X style={{ width: 15, height: 15, color: '#64748b' }} /></button></div>
      </div>
      <div style={{ overflowY: 'auto', padding: 16 }}>
        <DrillLines title="Bill side · what the party earned" parts={pos.bill_parts} labels={BILL_LABELS} total={pos.bill_total} color="#7c3aed" testId="position-drill-bill" />
        <DrillLines title="Paid side · what the party received" parts={pos.pay_parts} labels={PAY_LABELS} total={pos.pay_total} color="#0891b2" testId="position-drill-paid" />
        <div style={{ borderRadius: 12, border: `1px solid ${color}33`, overflow: 'hidden' }}>
          <FinalSummary pos={pos} period={period} testId="position-drill-final" />
        </div>
        <p style={{ fontSize: 12, color: '#94a3b8', margin: '10px 2px 0' }}>Same as the party ledger closing. Individual TDS is counted where you entered it on a bill ("Individual TDS withheld") or a payment (Payment + Individual TDS / Only Individual TDS).</p>
      </div>
    </div>
  </div>
  );
};

export const IncompleteNote = ({ list, testId }) => (list || []).length > 0 && (
  <div data-testid={testId} className="dd-pin" style={{ borderRadius: 10, background: '#fef2f2', border: '1px solid #fecaca', padding: '10px 14px', marginBottom: 12 }}>
    <p style={{ fontSize: 13, fontWeight: 800, color: '#b91c1c', margin: '0 0 3px' }}>{list.length} party ledger(s) could not be built — not included in totals</p>
    {list.map(p => <p key={p.party_id} style={{ fontSize: 12, color: '#7f1d1d', margin: 0 }}>{p.party_name}: {p.reason}</p>)}
  </div>
);

const BILL_KEYS = Object.keys(BILL_LABELS);
const PAY_KEYS = Object.keys(PAY_LABELS);
const partsText = (parts, labels) => Object.entries(parts || {}).filter(([, v]) => paise(v) !== 0).map(([k, v]) => `${labels[k] || k} ${fmtPdf(v)}`).join(' · ');
const remark = p => p.balance_remarks || remarkOf(p.balance);
const EXCEL_HEAD = [...BILL_KEYS.map(k => BILL_LABELS[k]), 'Bill Value', ...PAY_KEYS.map(k => PAY_LABELS[k]), 'Paid', 'Period Status', 'Carried before', 'Balance till end', 'Remark'];
const PDF_HEAD = ['Bill Value', 'Bill parts', 'Paid', 'Paid parts', 'Period Status', 'Carried before', 'Balance till end', 'Remark'];
const excelLine = p => [...BILL_KEYS.map(k => r2(p.bill_parts?.[k])), r2(p.bill_total), ...PAY_KEYS.map(k => r2(p.pay_parts?.[k])), r2(p.pay_total), r2(p.status), r2(p.before_balance), r2(p.balance), remark(p)];
const pdfLine = p => [r2(p.bill_total), partsText(p.bill_parts, BILL_LABELS), r2(p.pay_total), partsText(p.pay_parts, PAY_LABELS), r2(p.status), r2(p.before_balance), r2(p.balance), remark(p)];

// groups: [{ title, rows: [{ b, pos }], subtotal: { pos } }]. Summary = one line per group, Detail = every row on screen.
export const exportPositions = (format, groups, grand, { filename, title, period, cols }) => {
  const sums = groups.map(g => ({ name: g.title, count: g.rows.length, pos: g.subtotal?.pos || sumPositions(g.rows.map(r => r.pos)) }));
  const entries = sums.reduce((s, g) => s + g.count, 0);
  const build = (line, head) => ({
    summary: { head: [cols[0], 'Entries', ...head], rows: [...sums.map(s => [s.name, s.count, ...line(s.pos)]), ['GRAND TOTAL', entries, ...line(grand)]] },
    detail: { head: [cols[0], cols[1], ...head], rows: groups.flatMap(g => g.rows.map(r => [g.title, r.b, ...line(r.pos)])) },
  });
  const excel = build(excelLine, EXCEL_HEAD);
  const pdf = build(pdfLine, PDF_HEAD);
  return exportSummaryDetail(format, {
    filename: `${filename}_${period?.from}_to_${period?.to}`, title, period: `${period?.from} to ${period?.to}`,
    summary: { ...excel.summary, pdf: pdf.summary, bold: new Set([sums.length]),
      totals: [['Bill Value', r2(grand.bill_total)], ['Paid', r2(grand.pay_total)], ['Period Status (Paid − Bill)', r2(grand.status)], ['Balance till end', r2(grand.balance)], ['Sign', '+ advance, − due · Balance till end = party ledger closing']] },
    detail: { ...excel.detail, pdf: pdf.detail },
  });
};
