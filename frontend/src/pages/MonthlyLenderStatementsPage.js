import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, FileSpreadsheet, FileText, Landmark, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import api from '../services/managedAxios';
import { downloadFile, errorMessage } from '../services/fileDownload';
import { ScopedControl } from '../components/access/ScopedControl';
import { LenderMonthBar } from '../components/lender/LenderMonthBar';
import { LenderStatusBanner } from '../components/lender/LenderStatusBanner';
import { LenderKpiStrip } from '../components/lender/LenderKpiStrip';
import { LenderStatementTable } from '../components/lender/LenderStatementTable';
import { LenderPreviewDialog } from '../components/lender/LenderPreviewDialog';

const AllButton = ({ kind, disabled, busy, onClick }) => {
  const pdf = kind === 'pdf';
  const Icon = busy ? Loader2 : pdf ? FileText : FileSpreadsheet;
  return (
    <ScopedControl as="button" resource="finance.loan" action="export" type="button" onClick={onClick} disabled={disabled || busy}
      data-testid={`lender-all-loans-${pdf ? 'pdf' : 'excel'}-button`}
      className={`inline-flex items-center gap-2 rounded-xl border bg-white px-4 py-2 text-sm font-bold shadow-sm transition-colors disabled:opacity-50 ${pdf ? 'border-rose-200 text-rose-700 hover:bg-rose-50' : 'border-emerald-200 text-emerald-700 hover:bg-emerald-50'}`}>
      <Icon className={`h-4 w-4 ${busy ? 'animate-spin' : ''}`} />All loans {pdf ? 'PDF' : 'Excel'}
    </ScopedControl>
  );
};

export default function MonthlyLenderStatementsPage() {
  const navigate = useNavigate();
  const [meta, setMeta] = useState(null);
  const [month, setMonth] = useState('');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState('');
  const [preview, setPreview] = useState(null);

  const loadMonths = useCallback(async () => {
    try {
      const r = await api.get('/api/lender-statements/months');
      setMeta(r.data);
      setMonth(m => m || (r.data.months.some(x => x.month === r.data.auto_month) ? r.data.auto_month : r.data.months[0]?.month || ''));
    } catch (e) { toast.error(await errorMessage(e, 'Statements could not be loaded')); setMeta({ months: [] }); }
  }, []);
  const loadMonth = useCallback(async m => {
    if (!m) return;
    setLoading(true);
    try { setData((await api.get(`/api/lender-statements/${m}`)).data); }
    catch (e) { toast.error(await errorMessage(e, 'This month could not be loaded')); setData(null); } finally { setLoading(false); }
  }, []);
  useEffect(() => { loadMonths(); }, [loadMonths]);
  useEffect(() => { loadMonth(month); }, [month, loadMonth]);

  const download = async (kind, loan, asMade = false) => {
    const key = `${kind}-${loan?.loan_id || 'all'}`;
    setBusy(key);
    try {
      const params = { ...(loan ? { loan_id: loan.loan_id } : {}), ...(asMade ? { as_made: true } : {}) };
      await downloadFile(`/api/lender-statements/${month}/${kind}`, params, `Lender_Statement_${month}.${kind === 'pdf' ? 'pdf' : 'xlsx'}`);
      toast.success(`${kind === 'pdf' ? 'PDF' : 'Excel'} downloaded`);
    } catch (e) { toast.error(await errorMessage(e, 'File could not be made')); } finally { setBusy(''); }
  };
  const regenerate = async () => {
    setBusy('regen');
    try {
      await api.post(`/api/lender-statements/${month}/regenerate`, {}, { timeout: 300000 });
      toast.success('Statement made and saved (PDF + Excel)');
      await Promise.all([loadMonth(month), loadMonths()]);
    } catch (e) { toast.error(await errorMessage(e, 'Statement could not be made')); } finally { setBusy(''); }
  };

  const noLoans = data && !data.loans.length;
  return (
    <div className="min-h-screen min-w-0 bg-gradient-to-br from-slate-50 via-teal-50/30 to-slate-100" data-testid="lender-statements-page">
      <div className="mx-auto w-full max-w-7xl space-y-5 px-4 py-6 sm:px-6">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div className="flex min-w-0 items-center gap-3">
            <button type="button" onClick={() => navigate('/loans')} data-testid="lender-back-btn" aria-label="Back to loans" className="rounded-xl border border-slate-200 bg-white p-2 text-slate-600 hover:bg-slate-50"><ArrowLeft className="h-4 w-4" /></button>
            <span className="hidden h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-teal-600 to-cyan-600 shadow-[0_6px_16px_rgba(13,148,136,0.3)] sm:flex"><Landmark className="h-5 w-5 text-white" /></span>
            <div className="min-w-0">
              <h1 className="text-2xl font-black tracking-tight text-slate-900 sm:text-3xl" data-testid="lender-title">Monthly Lender Statements</h1>
              <p className="text-sm text-slate-500" data-testid="lender-subtitle">Every loan’s money in, money out and day-wise interest · made automatically on the 1st of every month</p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <AllButton kind="pdf" disabled={!data || noLoans} busy={busy === 'pdf-all'} onClick={() => download('pdf')} />
            <AllButton kind="excel" disabled={!data || noLoans} busy={busy === 'excel-all'} onClick={() => download('excel')} />
          </div>
        </header>
        {meta && !meta.months.length && <p className="rounded-2xl border border-dashed border-slate-300 bg-white px-4 py-10 text-center text-sm text-slate-500" data-testid="lender-no-loans">No loans yet. Statements appear here from the month of your first loan.</p>}
        {meta?.months.length > 0 && <LenderMonthBar months={meta.months} month={month} onChange={setMonth} />}
        {loading && <p className="flex items-center gap-2 text-sm text-slate-500" data-testid="lender-loading"><Loader2 className="h-4 w-4 animate-spin" />Working out the month…</p>}
        {data && !loading && <>
          <LenderStatusBanner data={data} schedule={meta?.schedule} fullCompany={meta?.full_company !== false} busy={busy === 'regen'} onRegenerate={regenerate} onAsMade={() => download('pdf', null, true)} />
          {noLoans ? <p className="rounded-2xl border border-dashed border-slate-300 bg-white px-4 py-8 text-center text-sm text-slate-500" data-testid="lender-month-empty">No loan was running in {data.label}.</p> : <>
            <LenderKpiStrip totals={data.totals} />
            <LenderStatementTable loans={data.loans} onView={setPreview} onDownload={download} />
            <p className="text-xs text-slate-500" data-testid="lender-footnote">Minus = paid off (reduces what you owe). Owed = principal + unpaid interest − prepaid interest credit.{meta?.full_company ? '' : ' You see only the loans of your sites.'}</p>
          </>}
        </>}
      </div>
      <LenderPreviewDialog loan={preview} month={data} onClose={() => setPreview(null)} onDownload={download} />
    </div>
  );
}
