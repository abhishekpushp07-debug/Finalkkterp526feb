import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import axios from '../../services/managedAxios';
import { formatCurrency } from '../../services/api';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';

// GST month drilldown: the exact receipts, bills or GST payments behind one month amount (same rule as the month table).
export const GstMonthDialog = ({ pick, onClose }) => {
  const [data, setData] = useState(null);
  useEffect(() => {
    if (!pick) return undefined;
    let live = true;
    setData(null);
    axios.get('/api/tax-office/gst-month', { params: { month: pick.month, part: pick.part } }).then(r => live && setData(r.data)).catch(() => live && setData({ items: [], total: 0, failed: true }));
    return () => { live = false; };
  }, [pick]);
  return (
    <Dialog open={!!pick} onOpenChange={open => !open && onClose()}>
      <DialogContent className="max-w-3xl" data-testid="gst-month-dialog">
        <DialogHeader><DialogTitle>{pick?.title}{data ? ` (${data.items.length})` : ''}</DialogTitle></DialogHeader>
        {!data ? <p className="text-sm text-slate-500" data-testid="gst-month-loading">Loading…</p> : data.failed ? <p className="text-sm text-rose-600" data-testid="gst-month-error">List load nahi hui, dobara kholiye</p> : (
          <div className="max-h-[60vh] overflow-auto"><table className="w-full text-xs" data-testid="gst-month-table">
            <thead><tr className="text-left text-slate-500">{['Date', 'Entry', 'No', 'Party / RA bill / challan', 'GST'].map(h => <th key={h} className="p-2">{h}</th>)}</tr></thead>
            <tbody>{data.items.map((i, n) => (
              <tr key={`${i.ref}-${n}`} className="border-t" data-testid={`gst-month-item-${n}`}>
                <td className="p-2 whitespace-nowrap">{i.date}</td><td className="p-2">{i.kind}</td>
                <td className="p-2">{i.link ? <Link to={i.link} className="underline decoration-dotted" data-testid={`gst-month-item-link-${n}`}>{i.ref || 'Open'}</Link> : i.ref}</td>
                <td className="p-2">{[i.party, i.site].filter(Boolean).join(' · ') || '-'}</td><td className="p-2 text-right font-bold tabular-nums">{formatCurrency(i.amount)}</td>
              </tr>))}</tbody>
            <tfoot><tr className="border-t font-bold"><td className="p-2" colSpan={4}>Total</td>
              <td className="p-2 text-right tabular-nums" data-testid="gst-month-total">{formatCurrency(data.total)}</td></tr></tfoot>
          </table></div>)}
      </DialogContent>
    </Dialog>
  );
};
