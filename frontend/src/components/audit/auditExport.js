import { saveAs } from 'file-saver';
import { loadPdf, loadXlsx } from '../../utils/exportLibs';
import { EXTRA_LABELS } from './auditKit';

const SHEETS = { bills: 'Bills GST', challans: 'Challans GST', supplier: 'Supplier payments', subcontractor: 'Subcontractor', labour: 'Labour', salary: 'Salary',
  expenses: 'Daily Kharch', loan: 'Loan', bg: 'BG', p2: 'P2 sent', other_out: 'FD and Individual TDS', govt: 'Govt receipts', received: 'Other received' };
const STATUS = { checked: 'Checked', rejected: 'Rejected', flagged: '2nd Opinion', unchecked: 'Unchecked' };
const value = (row, [field, , type]) => (type === 'money' ? Number(row[field]) || 0 : field === 'status' ? STATUS[row[field]] || '' : row[field] ?? '');
const clean = v => String(v ?? '').replace(/₹/g, 'Rs ').replace(/[−–]/g, '-').trim();
const pdfCell = v => (typeof v === 'number' ? v.toLocaleString('en-IN', { maximumFractionDigits: 2 }) : clean(v));
const pdfMoney = v => (typeof v === 'number' ? v.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : clean(v));
const widths = (head, rows) => head.map((h, i) => ({ wch: Math.min(48, Math.max(10, String(h).length + 2, ...rows.slice(0, 400).map(r => String(r[i] ?? '').length + 2))) }));

const summaryRows = data => {
  const s = data.summary;
  return [['Money paid (in Audit)', s.paid], ['  from bank', s.paid_bank], ['  in cash', s.paid_cash], ['  from wallet', s.paid_wallet],
    ['Money received (in Audit)', s.received], ['Bills with GST', s.bills], ['  GST on these bills', s.bills_gst], ['Interest paid from account', s.interest],
    ['Govt receipts: gross', s.govt_gross], ['  Govt TDS deducted', s.govt_tds], ['  GST deducted', s.govt_gst], ['  Retention held', s.govt_retention],
    ['  Other deduction', s.govt_other]];
};
const sectionTable = data => ({
  head: ['Section', 'Entries', 'Total', 'Details'],
  rows: data.sections.map(s => [s.title, s.in.count, s.in.total, Object.keys(EXTRA_LABELS).filter(k => s.in[k] !== undefined).map(k => `${EXTRA_LABELS[k]} ${s.in[k]}`).join(' · ')]),
});

// The In Audit rows only: one Summary sheet, then one sheet per section. The left-out entries are never part of this file.
export const exportAuditBook = async (format, data, siteText) => {
  const { date_from: from, date_to: to } = data.filters;
  const title = 'Audit (CA)';
  const stamp = `Period: ${from} to ${to} · Sites: ${siteText}`;
  const file = `Audit_CA_${from}_to_${to}`;
  const table = sectionTable(data);
  if (format === 'excel') {
    const XLSX = await loadXlsx();
    const wb = XLSX.utils.book_new();
    const top = XLSX.utils.aoa_to_sheet([[title], [stamp], [], ...summaryRows(data), [], table.head, ...table.rows, [], [data.basis]]);
    top['!cols'] = [{ wch: 44 }, { wch: 14 }, { wch: 16 }, { wch: 60 }];
    XLSX.utils.book_append_sheet(wb, top, 'Summary');
    data.sections.forEach(s => {
      const head = s.columns.map(c => c[1]);
      const rows = s.rows.map(r => s.columns.map(c => value(r, c)));
      const ws = XLSX.utils.aoa_to_sheet([[s.title], [stamp], [s.rule], [], head, ...rows, [], ['Total', ...s.columns.slice(1).map(c => (c[0] === 'amount' ? s.in.total : s.in[c[0]] ?? ''))]]);
      ws['!cols'] = widths(head, rows);
      XLSX.utils.book_append_sheet(wb, ws, SHEETS[s.key] || s.key);
    });
    saveAs(new Blob([XLSX.write(wb, { bookType: 'xlsx', type: 'array' })], { type: 'application/octet-stream' }), `${file}.xlsx`);
    return;
  }
  const { jsPDF, autoTable } = await loadPdf();
  const doc = new jsPDF({ orientation: 'landscape', unit: 'mm', format: 'a4' });
  const teal = [15, 118, 110];
  doc.setFontSize(15); doc.setTextColor(...teal); doc.text(title, 14, 14);
  doc.setFontSize(9); doc.setTextColor(100, 116, 139); doc.text(clean(stamp), 14, 20);
  autoTable(doc, { body: summaryRows(data).map(r => r.map((v, i) => (i && v != null ? pdfMoney(Number(v)) : pdfCell(v)))), startY: 24, theme: 'plain', tableWidth: 130, styles: { fontSize: 9, cellPadding: 1.2 }, columnStyles: { 1: { halign: 'right', fontStyle: 'bold' } } });
  autoTable(doc, { head: [table.head], body: table.rows.map(r => r.map((v, i) => (i === 2 ? pdfMoney(v) : pdfCell(v)))), startY: doc.lastAutoTable.finalY + 5, styles: { fontSize: 8, cellPadding: 1.8 },
    headStyles: { fillColor: teal, textColor: [255, 255, 255] }, columnStyles: { 1: { halign: 'right' }, 2: { halign: 'right' } } });
  data.sections.filter(s => s.rows.length).forEach(s => {
    doc.addPage();
    doc.setFontSize(12); doc.setTextColor(15, 23, 42); doc.text(clean(s.title), 14, 14);
    doc.setFontSize(8); doc.setTextColor(100, 116, 139); doc.text(clean(`${s.rule}  ${stamp}`), 14, 19);
    const cols = s.columns.filter(c => !['status', 'site', 'gstin'].includes(c[0]) || s.columns.length <= 9);
    autoTable(doc, { head: [cols.map(c => c[1])], body: s.rows.map(r => cols.map(c => (c[2] === 'money' ? pdfMoney : pdfCell)(value(r, c)))), startY: 23, styles: { fontSize: 7.5, cellPadding: 1.5, overflow: 'linebreak' },
      headStyles: { fillColor: teal, textColor: [255, 255, 255], fontStyle: 'bold' }, columnStyles: Object.fromEntries(cols.map((c, i) => [i, c[2] === 'money' ? { halign: 'right' } : {}])),
      foot: [cols.map((c, i) => (i === 0 ? 'Total' : c[0] === 'amount' ? pdfMoney(s.in.total) : s.in[c[0]] !== undefined && c[2] === 'money' ? pdfMoney(s.in[c[0]]) : ''))],
      footStyles: { fillColor: [240, 253, 250], textColor: [15, 23, 42], fontStyle: 'bold', halign: 'right' } });
  });
  doc.save(`${file}.pdf`);
};
