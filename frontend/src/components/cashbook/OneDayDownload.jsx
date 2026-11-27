import React, { useState } from 'react';
import { Download } from 'lucide-react';
import { toast } from 'sonner';
import { ExportButtons } from '../reports/rangeExportKit';
import { todayIST } from '../../utils/istDate';
import { fetchCashBook, exportCashBook, errorText } from './cashBookApi';

// Separate link: one chosen day's Day Book straight to PDF / Excel, whatever range is on screen.
export const OneDayDownload = ({ siteIds }) => {
  const [day, setDay] = useState(todayIST());
  const [busy, setBusy] = useState(false);
  const download = async format => {
    if (!day) { toast.error('Din chuniye'); return; }
    setBusy(true);
    try { await exportCashBook(format, await fetchCashBook(day, day, siteIds)); }
    catch (e) { toast.error(errorText(e, 'Download nahi hua')); }
    finally { setBusy(false); }
  };
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-teal-200 bg-teal-50/60 px-3 py-2" data-testid="cash-book-one-day">
      <Download size={15} className="text-teal-700" />
      <span className="text-xs font-bold text-teal-900">Ek din ka download</span>
      <input type="date" value={day} onChange={e => setDay(e.target.value)} data-testid="cash-book-one-day-date"
        className="h-8 rounded-lg border border-teal-200 bg-white px-2 text-xs" />
      <ExportButtons onExport={download} disabled={busy} testId="cash-book-one-day-export" />
    </div>
  );
};
