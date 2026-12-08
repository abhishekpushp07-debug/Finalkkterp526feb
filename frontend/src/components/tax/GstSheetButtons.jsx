import React, { useEffect, useState } from 'react';
import { FileSpreadsheet, FileText } from 'lucide-react';
import { toast } from 'sonner';
import { downloadFile, errorMessage } from '../../services/fileDownload';

const MONTH = m => new Date(`${m}-01T00:00:00`).toLocaleString('en-IN', { month: 'short', year: 'numeric' });

// Owner 1M.2: Tax Office > GST > month > GST Return Sheet (Excel / PDF) for the CA. Only information.
export const GstSheetButtons = ({ months }) => {
  const list = months.map(m => m.month);
  const [month, setMonth] = useState(list[list.length - 1] || '');
  const [busy, setBusy] = useState('');
  useEffect(() => { if (!list.includes(month)) setMonth(list[list.length - 1] || ''); }, [list.join(',')]); // eslint-disable-line react-hooks/exhaustive-deps
  const get = async fmt => {
    setBusy(fmt);
    try { await downloadFile(`/api/tax-office/gst-sheet/${fmt}`, { month }, `GST-Return-Sheet-${month}.${fmt === 'pdf' ? 'pdf' : 'xlsx'}`); }
    catch (e) { toast.error(await errorMessage(e, 'GST sheet nahi bani')); } finally { setBusy(''); }
  };
  if (!list.length) return null;
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50/60 p-3" data-testid="gst-sheet-box">
      <span className="text-sm font-bold text-slate-700">GST Return Sheet</span>
      <select value={month} onChange={e => setMonth(e.target.value)} className="rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm" data-testid="gst-sheet-month">
        {list.map(m => <option key={m} value={m}>{MONTH(m)}</option>)}</select>
      <button type="button" onClick={() => get('excel')} disabled={!!busy} data-testid="gst-sheet-excel"
        className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-sm font-bold text-white transition-colors hover:bg-emerald-700 disabled:opacity-50"><FileSpreadsheet size={15} />{busy === 'excel' ? 'Ban rahi…' : 'Excel'}</button>
      <button type="button" onClick={() => get('pdf')} disabled={!!busy} data-testid="gst-sheet-pdf"
        className="inline-flex items-center gap-1 rounded-lg border border-emerald-600 px-3 py-1.5 text-sm font-bold text-emerald-700 transition-colors hover:bg-emerald-50 disabled:opacity-50"><FileText size={15} />{busy === 'pdf' ? 'Ban rahi…' : 'PDF'}</button>
      <span className="text-xs text-slate-500">Sirf jaankari: asli return CA bharega.</span>
    </div>
  );
};
