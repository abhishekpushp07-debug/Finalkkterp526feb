// TDS Register: quarter-wise, individual-wise. Individual TDS (we cut, on bills, payments and salary slips) and Govt TDS (Govt cut from our receipts) in tabs.
import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { FileSpreadsheet, Landmark, Loader2, ShieldAlert } from 'lucide-react';
import { toast } from 'sonner';
import { useAuth } from '../context/AuthContext';
import { useSite, siteLabel } from '../context/SiteContext';
import { apiError } from '../services/driveApi';
import { canPermission } from '../services/pagePolicies';
import { ScopedControl } from '../components/access/ScopedControl';
import { todayIST } from '../utils/istDate';
import { formatReportMoney } from '../services/reportMoney';
import { fyChoices, fyOf, quarterOf, tdsRegisterApi } from '../services/tdsRegister';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { SortableTable } from '../components/reports/SortableTable';
import { TdsRegisterFilters, TdsTiles } from '../components/tds/TdsRegisterFilters';
import { BILL_COLS, DEPOSIT_COLS, GOVT_COLS, INDIVIDUAL_COLS, PAYMENT_COLS } from '../components/tds/tdsColumns';
import { SalaryTdsPanel } from '../components/tds/SalaryTdsPanel';
import { RejectedBadges } from '../components/RejectedBadge';

const NoRight = () => (
  <div className="mx-auto mt-10 flex max-w-md flex-col items-center gap-3 rounded-3xl border border-slate-200 bg-white px-6 py-10 text-center" data-testid="tds-register-denied">
    <ShieldAlert className="h-8 w-8 text-slate-400" />
    <p className="text-lg font-bold text-slate-900">TDS Register ka haq nahi mila</p>
    <p className="text-sm text-slate-600">Jo Tax report dekh sakta hai, wahi yeh register dekh sakta hai.</p>
  </div>
);

const Tab = ({ value, label, count }) => (
  <TabsTrigger value={value} data-testid={`tds-tab-${value}`} className="gap-1.5 rounded-full px-4 py-2 text-xs font-bold data-[state=active]:bg-[#0B3B4A] data-[state=active]:text-white">
    {label}<span className="rounded-full bg-black/10 px-1.5 text-[10px]">{count}</span>
  </TabsTrigger>
);

const Body = ({ data, onChanged }) => (
  <Tabs defaultValue="individuals" className="space-y-4" data-testid="tds-register-tabs">
    <TabsList className="flex h-auto flex-wrap justify-start gap-1 rounded-2xl bg-slate-100 p-1">
      <Tab value="individuals" label="All individuals" count={data.individuals.length} />
      <Tab value="bills" label="From bills" count={data.from_bills.length} />
      <Tab value="payments" label="From payments" count={data.from_payments.length} />
      <Tab value="salary" label="Salary TDS" count={data.from_salary.length} />
      <Tab value="govt" label="Govt TDS" count={data.govt.length} />
    </TabsList>
    <TabsContent value="individuals" data-testid="tds-panel-individuals">
      <SortableTable id="tds-individuals" rows={data.individuals} columns={INDIVIDUAL_COLS} emptyText="Is period me koi Individual TDS nahi." />
    </TabsContent>
    <TabsContent value="bills" className="space-y-5" data-testid="tds-panel-bills">
      {data.tiles.not_in_audit_bills > 0 && <p className="rounded-2xl bg-amber-50 px-4 py-3 text-xs font-semibold text-amber-900" data-testid="tds-not-in-audit">
        {data.tiles.not_in_audit_bills} bill ka Individual TDS {formatReportMoney(data.tiles.not_in_audit_tds)} In Audit nahi hai: CA ki TDS sheet use chhodti hai, register me woh bhi hai. Bill par Audit switch ON karein.</p>}
      <SortableTable id="tds-bills" rows={data.from_bills} columns={BILL_COLS} emptyText="Is period ke kisi bill par Individual TDS nahi kata." />
      <h3 className="pt-2 text-sm font-bold text-slate-800">Deposits in this period (challan-wise)</h3>
      <SortableTable id="tds-deposits" rows={data.deposits} columns={DEPOSIT_COLS} emptyText="Is period me bill ka koi Individual TDS jama nahi hua." />
    </TabsContent>
    <TabsContent value="payments" data-testid="tds-panel-payments">
      <SortableTable id="tds-payments" rows={data.from_payments} columns={PAYMENT_COLS} emptyText="Is period me Payment + Individual TDS ya Only Individual TDS nahi." />
    </TabsContent>
    <TabsContent value="salary" data-testid="tds-panel-salary">
      <SalaryTdsPanel data={data} onChanged={onChanged} />
    </TabsContent>
    <TabsContent value="govt" data-testid="tds-panel-govt">
      <p className="mb-3 text-xs text-slate-500">Govt ne hamari receipts se kaata: apni 26AS se milaane ke liye.</p>
      <SortableTable id="tds-govt" rows={data.govt} columns={GOVT_COLS} emptyText="Is period me Govt ne koi TDS nahi kaata." />
    </TabsContent>
  </Tabs>
);

export default function TdsRegisterPage() {
  const { user, company } = useAuth();
  const [busy, setBusy] = useState(false);
  const { sites } = useSite();
  const today = todayIST();
  const [filters, setFilters] = useState({ fy: fyOf(today), quarter: quarterOf(today), site_ids: [] });
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [denied, setDenied] = useState(false);
  const [tick, setTick] = useState(0);  // a deposit or a cancel reads the register again
  const years = useMemo(() => fyChoices(today), [today]);
  const siteOptions = useMemo(() => (sites || []).map(s => ({ value: s.id, label: siteLabel(s) })), [sites]);
  const patch = useCallback(change => setFilters(now => ({ ...now, ...change })), []);

  useEffect(() => {
    let live = true;
    setLoading(true);
    setError('');
    tdsRegisterApi.get(filters).then(d => live && setData(d))
      .catch(e => live && (e.response?.status === 403 ? setDenied(true) : setError(apiError(e, 'Register nahi khula. Dobara koshish karein.'))))
      .finally(() => live && setLoading(false));
    return () => { live = false; };
  }, [filters, tick]);

  const takeExcel = async () => {
    setBusy(true);
    try { await tdsRegisterApi.excel(filters); toast.success('Excel file taiyar'); } catch (e) { toast.error(apiError(e, 'Excel nahi ban saki. Dobara koshish karein.')); } finally { setBusy(false); }
  };
  if (denied) return <NoRight />;
  return (
    <div className="mx-auto max-w-[1280px] space-y-6 pb-10" data-testid="tds-register-page">
      <header className="relative overflow-hidden rounded-3xl bg-[#0B3B4A] px-6 py-7 text-white shadow-xl md:px-9">
        <p className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.2em] text-cyan-200"><Landmark className="h-4 w-4" />TDS Register</p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight md:text-4xl" data-testid="tds-register-title">Kiska kitna TDS kata, kitna jama hua.</h1>
        <RejectedBadges modules={['bill_withholding_remittances', 'salary_tds_deposits']} className="mt-3 inline-flex flex-wrap gap-1 rounded-full bg-white px-1.5 py-1" />
        <div className="mt-3 h-[2px] w-40 rounded-full bg-cyan-300/70" />
        <p className="mt-3 max-w-3xl text-sm text-cyan-50/80">{company?.name ? `${company.name} · ` : ''}Individual TDS: jo hum party ke paise se kaatte hain (bill ya payment par), 26Q ke liye. Salary TDS: jo staff ki slip par katta hai. Govt TDS: jo Govt hamari receipts se kaatta hai, apni 26AS ke liye.</p>
        {data && <p className="mt-2 flex items-center gap-2 text-xs text-cyan-100" data-testid="tds-register-period">{data.period.label}
          {loading && <span className="flex items-center gap-1 font-bold text-cyan-200"><Loader2 className="h-3.5 w-3.5 animate-spin" />naya hisaab aa raha hai</span>}</p>}
      </header>
      <TdsRegisterFilters filters={filters} years={years} sites={siteOptions} onPatch={patch} />
      {data && canPermission(user, 'reports.export.export') && (
        <ScopedControl as="button" type="button" policy={{ action: 'export' }} disabled={busy} onClick={takeExcel} data-testid="tds-register-excel"
          className="flex w-full min-w-0 items-center gap-3 rounded-2xl bg-emerald-50 px-4 py-3.5 text-left text-emerald-900 ring-1 ring-emerald-200 transition-transform duration-150 hover:-translate-y-0.5 disabled:translate-y-0 disabled:opacity-50 sm:w-auto">
          {busy ? <Loader2 className="h-5 w-5 shrink-0 animate-spin" /> : <FileSpreadsheet className="h-5 w-5 shrink-0" />}
          <span className="min-w-0"><b className="block text-sm">Download Excel</b><span className="block truncate text-[11px] opacity-80">Summary + har tab ki sheet, screen jaise hi number</span></span>
        </ScopedControl>
      )}
      {error && <p role="alert" className="rounded-2xl bg-red-50 px-5 py-4 text-sm font-semibold text-red-800" data-testid="tds-register-error">{error}</p>}
      {!data && !error && <p className="flex items-center gap-2 py-8 text-sm text-slate-500" data-testid="tds-register-loading"><Loader2 className="h-4 w-4 animate-spin" />Register khul raha hai…</p>}
      {data && (
        <section className={`space-y-6 rounded-3xl border border-cyan-200 bg-white p-4 shadow-[0_12px_40px_rgba(11,59,74,0.08)] transition-opacity duration-150 sm:p-7 ${loading ? 'opacity-60' : ''}`} data-testid="tds-register">
          <TdsTiles t={data.tiles} />
          <Body data={data} onChanged={() => setTick(t => t + 1)} />
          <ul className="list-disc space-y-1 pl-5 text-[11px] leading-relaxed text-slate-500" data-testid="tds-register-basis">{data.basis.map(line => <li key={line}>{line}</li>)}</ul>
        </section>
      )}
    </div>
  );
}
