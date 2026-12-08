import React, { useCallback, useEffect, useRef, useState } from 'react';
import { BookOpenCheck, Loader2 } from 'lucide-react';
import { useSite } from '../context/SiteContext';
import { PageWrapperWide } from '../components/Theme.jsx';
import { ReportFilterPanel } from '../components/ReportFilterPanel.jsx';
import { ExportButtons } from '../components/reports/rangeExportKit';
import { CashBookTiles } from '../components/cashbook/CashBookTiles';
import { CashBookSegment } from '../components/cashbook/CashBookSegment';
import { CashBookWallets, CashBookTransfers } from '../components/cashbook/CashBookWallets';
import { OneDayDownload } from '../components/cashbook/OneDayDownload';
import { fetchCashBook, exportCashBook, errorText } from '../components/cashbook/cashBookApi';
import { todayIST } from '../utils/istDate';
import { recentOrder, useRecentFirst } from '../hooks/useRecentFirst';
import { RecentFirstButton } from '../components/RecentFirstButton';

const ScopeNote = ({ scope }) => (!scope.all_wallets || !scope.cheques || !scope.p2_bank) ? (
  <p className="text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-xl px-3 py-2" data-testid="cash-book-scope-note">
    Aapko sirf wahi dikh raha hai jo aapko diya gaya hai{!scope.all_wallets ? ': aapke wallet' : ''}{!scope.cheques ? ', Govt receipt cheque nahi' : ''}{!scope.p2_bank ? ', P2 bank collection nahi' : ''}.
  </p>
) : null;

export default function CashDayBookPage() {
  const { sites } = useSite();
  const [from, setFrom] = useState(todayIST());
  const [to, setTo] = useState(todayIST());
  const [siteIds, setSiteIds] = useState([]);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const latest = useRef(0);
  const [newest, toggleNewest] = useRecentFirst('cash_day_book');

  const load = useCallback(async (f, t, s) => {
    const ticket = ++latest.current;
    setLoading(true); setError('');
    try { const d = await fetchCashBook(f, t, s); if (ticket === latest.current) setData(d); }
    catch (e) { if (ticket === latest.current) setError(errorText(e, 'Day Book load nahi hua')); }
    finally { if (ticket === latest.current) setLoading(false); }
  }, []);
  useEffect(() => { load(todayIST(), todayIST(), []); }, [load]);
  const reset = () => { setFrom(todayIST()); setTo(todayIST()); setSiteIds([]); load(todayIST(), todayIST(), []); };

  return (
    <PageWrapperWide wide>
      <div className="space-y-5" data-testid="cash-day-book-page">
        <header className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h1 className="text-2xl sm:text-3xl font-black tracking-tight text-slate-900 flex items-center gap-2"><BookOpenCheck className="text-teal-600" />Cash Day Book</h1>
            <p className="text-sm text-slate-500 mt-1">Din bhar ka saara cash: kis wallet se, kisko, kis kaam ke liye — site-wise. Transfer alag, kharch nahi.</p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <OneDayDownload siteIds={siteIds} />
            <div className="flex items-center gap-2"><span className="text-xs font-bold text-slate-500">Upar ki date ka poora</span>
              <ExportButtons onExport={f => exportCashBook(f, data)} disabled={!data || loading} testId="cash-book-export" /></div>
          </div>
        </header>
        <ReportFilterPanel sites={sites} selectedSites={siteIds} onSitesChange={setSiteIds} dateFrom={from} dateTo={to}
          onDateFromChange={setFrom} onDateToChange={setTo} onApply={() => load(from, to, siteIds)} onReset={reset} testId="cash-book-filter" />
        {error && <p role="alert" className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-xl px-3 py-2" data-testid="cash-book-error">{error}</p>}
        {loading && !data && <p className="flex items-center gap-2 text-sm text-slate-500" data-testid="cash-book-loading"><Loader2 className="animate-spin" size={16} />Load ho raha hai…</p>}
        {data && (
          <div className={`space-y-5 transition-opacity ${loading ? 'opacity-60' : ''}`}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="text-xs font-semibold text-slate-500" data-testid="cash-book-period">{data.period.from === '0001-01-01' ? 'Shuru se' : data.period.from} — {data.period.to}</p>
              <RecentFirstButton on={newest} onToggle={toggleNewest} testId="cash-book-recent-first" />
            </div>
            <ScopeNote scope={data.scope} />
            <CashBookTiles summary={data.summary} />
            {data.segments.length === 0 && data.transfers.length === 0 && (
              <p className="text-sm text-slate-500 bg-white border rounded-xl px-4 py-6 text-center" data-testid="cash-book-empty">Is samay mein koi cash entry nahi hai.</p>
            )}
            {data.segments.map((seg, i) => <CashBookSegment key={seg.site_id || 'company'} seg={seg} index={i} recent={newest} />)}
            {data.transfers.length > 0 && <CashBookTransfers transfers={recentOrder(data.transfers, newest, 'date')} />}
            {data.wallets.length > 0 && <CashBookWallets wallets={data.wallets} siteFilter={data.scope.site_filter.length > 0} />}
          </div>
        )}
      </div>
    </PageWrapperWide>
  );
}
