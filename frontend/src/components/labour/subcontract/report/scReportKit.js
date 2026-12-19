import axios from '../../../../services/managedAxios';
import { exportSummaryDetail } from '../../../reports/rangeExportKit';

// S7 Subcontract report: server numbers, and the screen's own filters (search / only-with) re-added to the paisa.
export const loadScReport = params => axios.get('/api/labour-register/subcontracts/report', { params }).then(r => r.data);

export const STATUS = { active: 'Chalu', closed: 'Band' };
export const PARTY_TYPE = { labour_contractor: 'Labour Contractor', subcontractor: 'Subcontractor' };
export const MONEY = ['billed_gross', 'billed_gross_to_date', 'katauti', 'gst', 'bill_net', 'retention_kept', 'retention_held'];
export const LEDGER = ['billed', 'paid', 'retention_held', 'payable_now', 'advance', 'balance'];

const paise = v => Math.round((Number(v) || 0) * 100);
export const sum = (rows, get) => rows.reduce((t, r) => t + paise(get(r)), 0) / 100;

export const thekaTotals = thekas => ({
  ...Object.fromEntries(MONEY.map(k => [k, sum(thekas, t => t.money[k])])),
  kimat: sum(thekas, t => t.kimat.total), baaki: sum(thekas.filter(t => t.money.baaki != null), t => t.money.baaki),
  unbilled: sum(thekas, t => t.unbilled.amount), unbilled_count: thekas.reduce((n, t) => n + t.unbilled.count, 0),
});
export const ledgerTotals = contractors => Object.fromEntries(LEDGER.map(k => [k, sum(contractors, c => c.ledger?.[k])]));

const SORTS = {
  name: (a, b) => a.party_name.localeCompare(b.party_name),
  balance: (a, b) => (b.ledger?.balance || 0) - (a.ledger?.balance || 0),
  retention: (a, b) => b.totals.retention_held - a.totals.retention_held,
  bill: (a, b) => b.totals.bill_net - a.totals.bill_net,
  baaki: (a, b) => b.totals.baaki - a.totals.baaki,
};
export const SORT_LABELS = { name: 'Naam (A-Z)', balance: 'Balance (zyada pehle)', retention: 'Retention roka (zyada pehle)', bill: 'Bill (zyada pehle)', baaki: 'Baaki (zyada pehle)' };

// view = { q, retention, unbilled, sort }: a contractor stays when any of its thekas stays; totals are of what is shown.
export const shownContractors = (data, view) => {
  const q = view.q.trim().toLowerCase();
  const hit = s => (s || '').toLowerCase().includes(q);
  return data.contractors.map(c => {
    const thekas = c.thekas.filter(t => (!view.retention || t.money.retention_held > 0) && (!view.unbilled || t.unbilled.count > 0)
      && (!q || hit(c.party_name) || hit(t.work_name) || hit(t.site_name)));
    return { ...c, thekas, hidden: c.thekas.length - thekas.length, totals: thekaTotals(thekas) };
  }).filter(c => c.thekas.length).sort(SORTS[view.sort] || SORTS.name);
};

export const kaamText = t => t.kaam.map(k => `${k.item_name} ${k.qty} ${k.unit}${k.plan_pct != null ? ` (${k.plan_pct}%)` : ''}`).join('; ');
export const haazriText = t => t.haazri.map(h => `${h.item_name} ${h.days} din${h.overtime ? ` + OT ${h.overtime}` : ''}`).join('; ');

export const exportScReport = (format, contractors, period, note) => {
  const all = contractors.flatMap(c => c.thekas);
  const tt = thekaTotals(all);
  const lt = ledgerTotals(contractors);
  return exportSummaryDetail(format, {
    filename: `Subcontract_Report_${period.replace(/\s+/g, '_')}`, title: 'Subcontract Report (subcontract-wise + subcontractor ledger)', period, note: note && `Period: ${period} · ${note}`,
    summary: {
      totals: [['Subcontractors', contractors.length], ['Subcontracts', all.length], ['Subcontract ki kimat', tt.kimat], ['Bill (net)', tt.bill_net], ['Retention roka', tt.retention_held],
        ['Baaki (kimat - ab tak gross bill)', tt.baaki], ['Subcontractor paid', lt.paid], ['Subcontractor balance', lt.balance]],
      head: ['Subcontractor', 'Subcontracts', 'Subcontract ki kimat', 'Bill (kaam + Fixed)', 'Katauti', 'GST', 'Bill (net)', 'Retention roka', 'Baaki (kimat - bill)', 'Bina-bill rakam',
        'Sab bills (ledger)', 'Paid', 'Payable now', 'Advance', 'Balance'],
      rows: contractors.map(c => [c.party_name, c.thekas.length, c.totals.kimat, c.totals.billed_gross, c.totals.katauti, c.totals.gst, c.totals.bill_net, c.totals.retention_held,
        c.totals.baaki, c.totals.unbilled, c.ledger?.billed ?? '', c.ledger?.paid ?? '', c.ledger?.payable_now ?? '', c.ledger?.advance ?? '', c.ledger?.balance ?? '']),
    },
    detail: {
      title: 'Subcontract-wise detail',
      head: ['Subcontractor', 'Site', 'Work', 'Status', 'Kimat', 'Fixed', 'Kaam matra', 'Haazri', 'Entries ki rakam', 'Bill (kaam + Fixed)', 'Katauti', 'GST', 'Bill (net)',
        'Retention rakha', 'Retention roka', 'Ab tak bill', 'Baaki', 'Bina-bill entries', 'Bina-bill rakam'],
      rows: contractors.flatMap(c => c.thekas.map(t => [c.party_name, t.site_name, t.work_name, STATUS[t.status] || t.status, t.kimat.total, t.kimat.fixed, kaamText(t), haazriText(t),
        t.entry_amount.total, t.money.billed_gross, t.money.katauti, t.money.gst, t.money.bill_net, t.money.retention_kept, t.money.retention_held, t.money.billed_gross_to_date,
        t.money.baaki ?? '', t.unbilled.count, t.unbilled.amount])),
      pdf: {
        head: ['Subcontractor', 'Site', 'Work', 'Kimat', 'Bill (net)', 'Katauti', 'Retention roka', 'Ab tak bill', 'Baaki', 'Bina-bill rakam'],
        rows: contractors.flatMap(c => c.thekas.map(t => [c.party_name, t.site_name, t.work_name, t.kimat.total, t.money.bill_net, t.money.katauti, t.money.retention_held,
          t.money.billed_gross_to_date, t.money.baaki ?? '', t.unbilled.amount])),
      },
    },
  });
};
