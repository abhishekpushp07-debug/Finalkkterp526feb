import React from 'react';
import { saveAs } from 'file-saver';
import { FileSpreadsheet, FileText } from 'lucide-react';
import { loadXlsx, loadPdf } from '../../utils/exportLibs';

const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

// Quick periods end today. "Is saal" is the financial year (1 April), the year the reports open with.
export const RANGE_PRESETS = [
  { key: 'today', label: 'Aaj', hint: 'Sirf aaj', start: t => t },
  { key: 'week', label: 'Is hafte', hint: 'Somvaar se aaj tak', start: t => new Date(t.getFullYear(), t.getMonth(), t.getDate() - ((t.getDay() + 6) % 7)) },
  { key: 'month', label: 'Is mahine', hint: '1 taarikh se aaj tak', start: t => new Date(t.getFullYear(), t.getMonth(), 1) },
  { key: 'year', label: 'Is saal', hint: '1 April se aaj tak (financial year)', start: t => new Date(t.getMonth() >= 3 ? t.getFullYear() : t.getFullYear() - 1, 3, 1) },
];
export const presetRange = preset => { const t = new Date(); return [iso(preset.start(t)), iso(t)]; };
export const todayText = () => new Date().toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });

const ON_DARK = {
  on: { background: '#fff', color: '#0f172a', borderColor: '#fff' },
  off: { background: 'rgba(255,255,255,0.10)', color: '#fff', borderColor: 'rgba(255,255,255,0.3)' },
};

export const QuickRange = ({ from, to, onRange, look = ON_DARK, testId = 'quick-range' }) => (
  <div data-testid={testId} style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
    {RANGE_PRESETS.map(preset => {
      const [start, end] = presetRange(preset);
      const on = from === start && to === end;
      return (
        <button key={preset.key} type="button" title={preset.hint} aria-pressed={on} data-testid={`${testId}-${preset.key}`} onClick={() => onRange(start, end)}
          style={{ fontSize: 13, fontWeight: 700, padding: '6px 14px', borderRadius: 999, border: '1px solid', cursor: 'pointer', whiteSpace: 'nowrap', transition: 'background-color .15s ease, color .15s ease', ...(on ? look.on : look.off) }}>
          {preset.label}
        </button>
      );
    })}
  </div>
);

const BTN = { fontSize: 13, fontWeight: 700, padding: '7px 14px', borderRadius: 9, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 6, transition: 'opacity .15s ease' };

export const ExportButtons = ({ onExport, disabled = false, testId = 'export' }) => (
  <div data-testid={testId} style={{ display: 'flex', gap: 8, flexShrink: 0 }}>
    <button type="button" disabled={disabled} data-testid={`${testId}-pdf`} onClick={() => onExport('pdf')}
      style={{ ...BTN, border: '1px solid #dc2626', background: '#fef2f2', color: '#dc2626', opacity: disabled ? 0.5 : 1 }}><FileText size={15} />PDF</button>
    <button type="button" disabled={disabled} data-testid={`${testId}-excel`} onClick={() => onExport('excel')}
      style={{ ...BTN, border: '1px solid #059669', background: '#f0fdf4', color: '#059669', opacity: disabled ? 0.5 : 1 }}><FileSpreadsheet size={15} />Excel</button>
  </div>
);

// The PDF font has no rupee sign, arrows or emoji.
const clean = v => String(v ?? '').replace(/₹/g, 'Rs ').replace(/→/g, 'to').replace(/[−–]/g, '-').replace(/↳/g, '-').replace(/[\u{1F000}-\u{1FFFF}\u{2600}-\u{27BF}\uFE0F]/gu, '').trim();
// A money column (by its heading) prints to the paisa; counts, hours and percentages stay as they are.
const COUNT_HEAD = /(entries|deals|ginti|employees|laal|checks|edits|photos|minutes|hours|days|\bdin\b|baar|count|loans|heads|%|rate|frequency|qty|quantity|litre|#|working|present|absent)/i;
const MONEY_HEAD = /(amount|amt|total|paid|due|balance|bill|tds|commission|received|outstanding|principal|disbursed|interest|budget|kharch|spend|spent|expense|cash|cheque|bank|aaya|gaya|pending|value|status|advance|charge|income|cost|net|special|bacha|salary|payment)/i;
const moneyHead = h => MONEY_HEAD.test(String(h ?? '')) && !COUNT_HEAD.test(String(h ?? ''));
const pdfCell = (v, money = false) => (typeof v === 'number' ? v.toLocaleString('en-IN', money ? { minimumFractionDigits: 2, maximumFractionDigits: 2 } : { maximumFractionDigits: 2 }) : clean(v));
const width = (part, i) => Math.min(60, Math.max(10, String(part.head[i]).length + 2, ...part.rows.slice(0, 500).map(r => String(r[i] ?? '').length + 2)));

// One file, two parts: Summary first, then the entry-wise detail. Excel = two sheets, PDF = two tables.
// part = { totals?: [[label, value]], head: [..], rows: [[..]], bold?: Set(row index), pdf?: { head, rows } for a narrower PDF table }
export const exportSummaryDetail = async (format, { filename, title, period, note, summary, detail }) => {
  const stamp = note || (period ? `Period: ${period}` : '');
  const file = String(filename).replace(/[^a-zA-Z0-9_-]+/g, '_');
  if (format === 'excel') {
    const XLSX = await loadXlsx();
    const wb = XLSX.utils.book_new();
    [['Summary', summary], ['Detail', detail]].forEach(([name, part]) => {
      const ws = XLSX.utils.aoa_to_sheet([[title], ...(stamp ? [[stamp]] : []), [], ...(part.totals?.length ? [...part.totals, []] : []), part.head, ...part.rows]);
      ws['!cols'] = part.head.map((_, i) => ({ wch: width(part, i) }));
      XLSX.utils.book_append_sheet(wb, ws, name);
    });
    saveAs(new Blob([XLSX.write(wb, { bookType: 'xlsx', type: 'array' })], { type: 'application/octet-stream' }), `${file}.xlsx`);
    return;
  }
  const { jsPDF, autoTable } = await loadPdf();
  const doc = new jsPDF({ orientation: 'landscape', unit: 'mm', format: 'a4' });
  doc.setFontSize(15); doc.setTextColor(15, 118, 110); doc.text(clean(title), 14, 14);
  let y = 19;
  if (stamp) { doc.setFontSize(9); doc.setTextColor(100, 116, 139); doc.text(clean(stamp), 14, y + 1); y += 6; }
  [['Summary', summary], [detail.title || 'Entry-wise detail', detail]].forEach(([label, part]) => {
    const table = part.pdf || part;
    if (y > 170) { doc.addPage(); y = 14; }
    doc.setFontSize(11); doc.setTextColor(15, 23, 42); doc.text(label, 14, y + 4);
    y += 7;
    if (part.totals?.length) {
      autoTable(doc, { body: part.totals.map(r => r.map((v, i) => pdfCell(v, i > 0 && moneyHead(r[0])))), startY: y, theme: 'plain', tableWidth: 150, styles: { fontSize: 9, cellPadding: 1.2 }, columnStyles: { 0: { fontStyle: 'bold' } } });
      y = doc.lastAutoTable.finalY + 3;
    }
    autoTable(doc, {
      head: [table.head], body: table.rows.map(r => r.map((v, i) => pdfCell(v, moneyHead(table.head[i])))), startY: y, styles: { fontSize: 8, cellPadding: 1.8, overflow: 'linebreak' },
      headStyles: { fillColor: [15, 118, 110], textColor: [255, 255, 255], fontStyle: 'bold' },
      columnStyles: Object.fromEntries(table.head.map((_, i) => [i, table.rows.some(r => typeof r[i] === 'number') ? { halign: 'right' } : {}])),
      didParseCell: data => {
        if (data.section === 'body' && part.bold?.has(data.row.index)) { data.cell.styles.fontStyle = 'bold'; data.cell.styles.fillColor = [240, 253, 250]; }
      },
    });
    y = doc.lastAutoTable.finalY + 10;
  });
  doc.save(`${file}.pdf`);
};
