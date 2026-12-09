import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Landmark, Plus } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/button';
import { GstMonths, TaxBox, TaxLedger } from '../components/tax/TaxOfficeParts';
import { GstMonthDialog } from '../components/tax/GstMonthDialog';
import { GstSheetButtons } from '../components/tax/GstSheetButtons';

const thisFy = () => { const d = new Date(Date.now() + 330 * 60000); const y = d.getUTCMonth() >= 3 ? d.getUTCFullYear() : d.getUTCFullYear() - 1; return y; };
const FYS = Array.from({ length: 4 }, (_, i) => thisFy() + 1 - i).map(y => `${y}-${String(y + 1).slice(2)}`);
const detail = e => (typeof e.response?.data?.detail === 'string' ? e.response.data.detail : 'Tax Office load nahi hua');

// Owner plan 1E: Income Tax (TDS) and GST offices; every receipt's tax cut comes in by itself.
export default function TaxOfficePage() {
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const [head, setHead] = useState('income_tax');
  const [fy, setFy] = useState(FYS[1]);
  const [data, setData] = useState(null);
  const [taxDue, setTaxDue] = useState('');
  const [saving, setSaving] = useState(false);
  const [gstPick, setGstPick] = useState(null);
  const seq = useRef(0);
  const show = d => { setData(d); setTaxDue(d.box.tax_due ?? ''); };
  useEffect(() => {
    const mine = ++seq.current;
    setData(null);   // never show or save one FY / office's figures under another selection
    axios.get('/api/tax-office', { params: { head, fy } }).then(r => mine === seq.current && show(r.data)).catch(e => mine === seq.current && toast.error(detail(e)));
  }, [head, fy]);
  const save = () => {
    const mine = seq.current;
    setSaving(true);
    axios.put('/api/tax-office/tax-due', { head, fy, tax_due: taxDue === '' ? null : Number(taxDue) })
      .then(r => { if (mine === seq.current) show(r.data); toast.success('Tax bana save hua (sirf jaankari)'); }).catch(e => toast.error(detail(e))).finally(() => setSaving(false));
  };
  return (
    <div className="max-w-6xl mx-auto min-w-0 space-y-6" data-testid="tax-office-page">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div><h1 className="flex items-center gap-2 text-2xl font-bold text-slate-800"><Landmark className="text-emerald-700" />Tax Office</h1>
          <p className="text-sm text-slate-500">Govt receipt ka kata TDS / GST yahan apne aap aata hai. Tax payment = kharcha "Tax". Refund = Other income.</p></div>
        <div className="flex flex-wrap gap-2">
          {hasPermission('payment_create') && <Button size="sm" onClick={() => navigate(`/payments/new?tax=${head}`)} data-testid="tax-pay-btn"><Plus size={15} className="mr-1" />Tax payment</Button>}
          <Button size="sm" variant="outline" onClick={() => navigate(`/other-income?refund=${head}&fy=${fy}`)} data-testid="tax-refund-btn">Refund darj karo</Button>
        </div>
      </header>
      <div className="flex flex-wrap items-center gap-3">
        <div className="inline-flex rounded-full border border-slate-200 bg-white p-1" role="tablist">{(data?.offices || [{ head: 'income_tax', name: 'Income Tax (TDS)' }, { head: 'gst', name: 'GST' }]).map(o => (
          <button key={o.head} type="button" role="tab" aria-selected={head === o.head} onClick={() => setHead(o.head)} data-testid={`tax-tab-${o.head}`}
            className={`rounded-full px-4 py-1.5 text-sm font-bold transition-colors ${head === o.head ? 'bg-emerald-600 text-white' : 'text-slate-600 hover:bg-slate-100'}`}>{o.name}</button>))}</div>
        <label className="text-sm text-slate-600">FY <select value={fy} onChange={e => setFy(e.target.value)} className="ml-1 rounded-lg border border-slate-300 bg-white px-2 py-1.5" data-testid="tax-fy-select">
          {FYS.map(f => <option key={f} value={f}>{f}</option>)}</select></label>
      </div>
      {data ? <>
        <TaxBox data={data} taxDue={taxDue} setTaxDue={setTaxDue} canEdit={hasPermission('receipt_edit')} onSave={save} saving={saving} />
        {data.head === 'gst' && <GstSheetButtons months={data.months || []} fyStart={data.fy_start} fyEnd={data.fy_end} />}
        {data.head === 'gst' && <GstMonths months={data.months || []} onPick={setGstPick} hidden={data.hidden_parts || []} />}
        <GstMonthDialog pick={gstPick} onClose={() => setGstPick(null)} />
        <TaxLedger lines={data.lines} paymentsHidden={data.payments_hidden} />
      </> : <p className="text-sm text-slate-500" data-testid="tax-office-loading">Loading…</p>}
    </div>
  );
}
