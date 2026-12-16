// Owner 2026-12-16: the Wallet ledger as Excel / PDF: every line of the chosen days (all pages, oldest first), the name over its narration in one cell.
import api from '../../services/managedAxios';
import { exportSummaryDetail } from '../reports/rangeExportKit';
export { ExportButtons } from '../reports/rangeExportKit';
import { payeeParts } from './PayeeNarration';

const kind = (e, k = (e.sub_type || e.entry_type || '').replace(/_/g, ' ').toLowerCase().replace(/^\w/, c => c.toUpperCase())) => (e.source_rejected ? `${k} · Rejected: cash wapas (Rs ${e.amount} total me nahi)` : k);

const allLines = async (walletId, filters) => {
  const lines = [];
  let page = 1, body = null;
  do {
    const params = { page, limit: 200, ...(filters.date_from ? { date_from: filters.date_from } : {}), ...(filters.date_to ? { date_to: filters.date_to } : {}) };
    body = (await api.get(`/api/roznamcha/ledger/${walletId}`, { params })).data;
    lines.push(...(body.entries || []));
    page += 1;
  } while (page <= (body.pages || 1) && page <= 200);
  return { body, lines };
};

const lineRow = (e, hidden, off = e.source_rejected) => [e.entry_date, e.entry_no || '', payeeParts(e.payee, e.remarks || e.narration).filter(Boolean).join('\n'),
  kind(e), e.entry_type === 'CREDIT' && !off ? e.amount : '', e.entry_type === 'DEBIT' && !off ? e.amount : '', ...(hidden ? [] : [e.running_balance ?? ''])];

const periodOf = ({ date_from: from, date_to: to }) => ({ words: from || to ? `${from || 'Shuru se'} se ${to || 'aaj'}` : 'Shuru se aaj tak',
  file: `${from || 'start'}_${to || 'today'}` });

export const exportLedger = async (format, walletId, filters) => {
  const { body, lines } = await allLines(walletId, filters);
  const hidden = Boolean(body.balance_hidden), s = body.summary || {}, name = body.wallet?.name || 'Wallet', period = periodOf(filters);
  return exportSummaryDetail(format, {
    filename: `Wallet_Ledger_${name}_${period.file}`, title: `Wallet ledger · ${name}`, period: period.words,
    summary: {
      totals: hidden ? [] : [['Opening', s.opening_balance], ['Total credit', s.total_credit], ['Total debit', s.total_debit], ['Expenses', s.total_expenses], ['Balance', s.current_balance]],
      head: ['Wallet', 'Lines'], rows: [[name, lines.length]],
    },
    detail: { head: ['Date', 'Entry #', 'Kisko / kisse · Narration', 'Type', 'Credit (+)', 'Debit (-)', ...(hidden ? [] : ['Balance'])], rows: lines.map(e => lineRow(e, hidden)) },
  });
};
