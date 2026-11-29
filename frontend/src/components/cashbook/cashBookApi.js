import { reportApi } from '../insights/insightModalKit';
import { exportSummaryDetail } from '../reports/rangeExportKit';

const API = process.env.REACT_APP_BACKEND_URL;

// All Time from the universal filter = every recorded day.
export const fetchCashBook = (from, to, siteIds = []) => {
  const params = new URLSearchParams({ date_from: from || '0001-01-01', ...(to ? { date_to: to } : {}) });
  if (siteIds.length) params.set('site_ids', siteIds.join(','));
  return reportApi.get(`${API}/api/reports/cash-day-book?${params}`).then(r => r.data);
};

export const errorText = (err, fallback) => {
  const detail = err?.response?.data?.detail;
  return typeof detail === 'string' ? detail : fallback;
};

const periodText = p => (p.from === p.to ? p.from : `${p.from === '0001-01-01' ? 'Shuru se' : p.from} se ${p.to}`);

export const exportCashBook = (format, data) => {
  const s = data.summary;
  const detail = data.segments.flatMap(seg => seg.rows.map(r => [r.date, seg.site, r.wallet, r.mode, r.kind, r.whom, r.purpose,
    r.direction === 'in' ? r.amount : '', r.direction === 'out' ? r.amount : '', r.ref || '']));
  data.transfers.forEach(t => detail.push([t.date, t.site, `${t.from_wallet} -> ${t.to_wallet}`, 'Transfer', 'Transfer', t.to_wallet, t.narration, '', '', t.entry_no || '']));
  return exportSummaryDetail(format, {
    filename: data.period.from === '0001-01-01' ? `Cash_Day_Book_All_Time_to_${data.period.to}` : `Cash_Day_Book_${data.period.from}_${data.period.to}`, title: 'Cash Day Book', period: periodText(data.period),
    summary: {
      totals: [['Cash aaya', s.cash_in], ['Cash gaya', s.cash_out], ['Net cash', s.net_cash], ['Cheque / bank aaya', s.cheque_in],
        ['Transfers (wallet se wallet)', s.transfers], ['Opening (wallets)', s.opening ?? '—'], ['Closing (wallets)', s.closing ?? '—'],
        ...(s.disabled_closing != null ? [['Disabled wallets at opening (not in total)', s.disabled_opening], ['Disabled wallets (not in total)', s.disabled_closing]] : [])],
      head: ['Site', 'Cash aaya', 'Cash gaya', 'Net cash', 'Cheque / bank aaya', 'Entries'],
      rows: data.segments.map(seg => [seg.site, seg.cash_in, seg.cash_out, seg.net_cash, seg.cheque_in, seg.entries]),
    },
    detail: { head: ['Date', 'Site', 'Wallet / Bank', 'Mode', 'Kya', 'Kisko / Kisse', 'Kis kaam ke liye', 'Aaya', 'Gaya', 'Ref'], rows: detail },
  });
};
