import { saveAs } from 'file-saver';
import { loadXlsx } from './exportLibs';

// A rupee cell: a real number in Excel, shown with two decimals.
export const money = value => ({ v: Number(value) || 0, t: 'n', z: '#,##0.00' });

const text = cell => String(cell && typeof cell === 'object' ? cell.v : cell ?? '');
const width = (rows, i) => Math.min(60, Math.max(10, ...rows.slice(0, 500).map(row => text(row[i]).length + 2)));

// Excel in the order the screen shows it. sheets = [{ name, rows: [[cell, ...], ...] }]
export const exportScreenExcel = async (filename, sheets) => {
  const XLSX = await loadXlsx();
  const book = XLSX.utils.book_new();
  sheets.forEach(({ name, rows }) => {
    const sheet = XLSX.utils.aoa_to_sheet(rows);
    sheet['!cols'] = Array.from({ length: Math.max(...rows.map(row => row.length)) }, (_, i) => ({ wch: width(rows, i) }));
    XLSX.utils.book_append_sheet(book, sheet, name.slice(0, 31));
  });
  saveAs(new Blob([XLSX.write(book, { bookType: 'xlsx', type: 'array' })], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }),
    `${String(filename).replace(/[^a-zA-Z0-9_-]+/g, '_')}.xlsx`);
};
