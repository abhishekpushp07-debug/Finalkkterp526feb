import React, { useEffect, useState } from 'react';
import { FileSpreadsheet, FileText } from 'lucide-react';
import { toast } from 'sonner';
import { downloadFile, errorMessage } from '../../services/fileDownload';
import { useAuth } from '../../context/AuthContext';
import { canPermission } from '../../services/pagePolicies';
import { todayIST } from '../../utils/istDate';

const MONTH = m => new Date(`${m}-01T00:00:00`).toLocaleString('en-IN', { month: 'short', year: 'numeric' });
// G4: every month of the FY up to this month, even one with only RA bill GST or nothing at all.
const fyMonths = (start, end) => {
  const last = [end.slice(0, 7), todayIST().slice(0, 7)].sort()[0], out = [];
  let [y, m] = start.split('-').map(Number);
  while (`${y}-${String(m).padStart(2, '0')}` <= last) {
    out.push(`${y}-${String(m).padStart(2, '0')}`);
    y += m === 12 ? 1 : 0;
    m = m === 12 ? 1 : m + 1;
  }
  return out.length ? out : [start.slice(0, 7)];
};

// Owner 1M.2: Tax Office > GST > month > GST Return Sheet (Excel / PDF) for the CA. Only information; download needs the Export right.
export const GstSheetButtons = ({ months, fyStart, fyEnd }) => {
  const { user } = useAuth();
  const list = fyStart && fyEnd ? fyMonths(fyStart, fyEnd) : months.map(m => m.month);
  const filled = new Set(months.map(m => m.month));
  const pickDefault = () => [...list].reverse().find(m => filled.has(m)) || list[list.length - 1] || '';
  const [month, setMonth] = useState(pickDefault);
  const [busy, setBusy] = useState('');
  useEffect(() => { if (!list.includes(month)) setMonth(pickDefault()); }, [list.join(',')]); // eslint-disable-line react-hooks/exhaustive-deps
  const get = async fmt => {
    setBusy(fmt);
    try { await downloadFile(`/api/tax-office/gst-sheet/${fmt}`, { month }, `GST-Return-Sheet-${month}.${fmt === 'pdf' ? 'pdf' : 'xlsx'}`); }
    catch (e) { toast.error(await errorMessage(e, 'GST sheet nahi bani')); } finally { setBusy(''); }
  };
  if (!list.length || !canPermission(user, 'reports.export.export')) return null;
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50/60 p-3" data-testid="gst-sheet-box">
      <span className="text-sm font-bold text-slate-700">GST Return Sheet</span>
      <select value={month} onChange={e => setMonth(e.target.value)} className="rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm" data-testid="gst-sheet-month">
        {list.map(m => <option key={m} value={m}>{MONTH(m)}{filled.has(m) ? '' : ' (koi GST entry nahi)'}</option>)}</select>
      <button type="button" onClick={() => get('excel')} disabled={!!busy} data-testid="gst-sheet-excel"
        className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-sm font-bold text-white transition-colors hover:bg-emerald-700 disabled:opacity-50"><FileSpreadsheet size={15} />{busy === 'excel' ? 'Ban rahi…' : 'Excel'}</button>
      <button type="button" onClick={() => get('pdf')} disabled={!!busy} data-testid="gst-sheet-pdf"
        className="inline-flex items-center gap-1 rounded-lg border border-emerald-600 px-3 py-1.5 text-sm font-bold text-emerald-700 transition-colors hover:bg-emerald-50 disabled:opacity-50"><FileText size={15} />{busy === 'pdf' ? 'Ban rahi…' : 'PDF'}</button>
      <span className="text-xs text-slate-500">Sirf jaankari: asli return CA bharega.</span>
    </div>
  );
};
