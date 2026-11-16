import React, { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { AlertTriangle, Trash2, ShieldCheck } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { walletApi as api, errorText } from '../components/wallet/factoryCashApi';

const label = name => name.replace(/_/g, ' ').replace(/\bv\d+\b/g, '').trim();

const CountList = ({ rows }) => (
  <ul className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-1 text-sm" data-testid="reset-count-list">
    {rows.map(([name, n]) => (
      <li key={name} className="flex justify-between gap-3 border-b border-slate-100 py-1 min-w-0">
        <span className="capitalize text-slate-600 truncate">{label(name)}</span>
        <span className="font-mono text-slate-900" data-testid={`reset-count-${name}`}>{n}</span>
      </li>
    ))}
  </ul>
);

export default function CompanyResetPage() {
  const [preview, setPreview] = useState(null);
  const [error, setError] = useState('');
  const [form, setForm] = useState({ company_code: '', confirm_text: '', pin: '' });
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);

  const load = () => api.get('/api/admin/company-reset/preview').then(r => setPreview(r.data)).catch(err => setError(errorText(err, 'Could not load the reset summary')));
  useEffect(() => { load(); }, []);

  const ready = preview && form.company_code.trim().toUpperCase() === preview.company.code.toUpperCase() && form.confirm_text.trim() === preview.confirm_word && form.pin.trim().length >= 4 && preview.pin_ready;
  const reset = async () => {
    setBusy(true); setError('');
    try {
      const r = await api.post('/api/admin/company-reset', form);
      setResult(r.data); setForm({ company_code: '', confirm_text: '', pin: '' });
      toast.success(`Deleted ${r.data.deleted_total} records`);
      load();
    } catch (err) { setError(errorText(err, 'Reset failed; nothing was confirmed')); setForm(f => ({ ...f, pin: '' })); }
    finally { setBusy(false); }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 pt-8 pb-28 sm:pb-8 space-y-6" data-testid="company-reset-page">
      <div>
        <h1 className="text-3xl font-bold text-slate-900">Reset Company Data</h1>
        <p className="text-slate-500 mt-1">Owner only. Clears every entry and master of this company so you can start fresh.</p>
      </div>
      {error && <p role="alert" className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg p-3 break-words" data-testid="reset-error">{error}</p>}
      {result && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-emerald-800 flex flex-wrap items-center justify-between gap-3" data-testid="reset-result">
          <span><ShieldCheck className="inline w-4 h-4 mr-1" />Done: {result.deleted_total} records deleted. Company, logins and settings are unchanged.</span>
          <Button variant="outline" onClick={() => window.location.assign('/dashboard')} data-testid="reset-go-dashboard">Go to dashboard</Button>
        </div>
      )}
      {preview && (
        <>
          <section className="rounded-xl border border-red-200 bg-white p-5 space-y-4">
            <div className="flex items-start gap-3 text-red-700">
              <AlertTriangle className="w-5 h-5 mt-0.5 shrink-0" />
              <p className="text-sm">This permanently deletes <b data-testid="reset-total">{preview.total}</b> records of <b>{preview.company.name}</b> ({preview.company.code}) — bills, payments, salary, wallets, stock, openings, history and masters such as sites, parties, items and bank accounts. <b>No backup is kept; it cannot be undone.</b></p>
            </div>
            {preview.total > 0 ? <CountList rows={Object.entries(preview.to_delete)} /> : <p className="text-sm text-slate-500" data-testid="reset-empty">Nothing left to delete.</p>}
            <p className="text-xs text-slate-500" data-testid="reset-kept">Stays: {preview.kept.join(', ')}.</p>
          </section>
          {preview.total > 0 && (
            <section className="rounded-xl border border-slate-200 bg-white p-5 grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1"><Label>Type the company code ({preview.company.code})</Label>
                <Input value={form.company_code} autoComplete="off" onChange={e => setForm(f => ({ ...f, company_code: e.target.value }))} data-testid="reset-company-code" />
              </div>
              <div className="space-y-1"><Label>Type {preview.confirm_word} to confirm</Label>
                <Input value={form.confirm_text} autoComplete="off" onChange={e => setForm(f => ({ ...f, confirm_text: e.target.value }))} data-testid="reset-confirm-text" />
              </div>
              <div className="space-y-1"><Label>Reset PIN</Label>
                <Input type="password" inputMode="numeric" value={form.pin} autoComplete="off" onChange={e => setForm(f => ({ ...f, pin: e.target.value }))} data-testid="reset-pin" />
                {!preview.pin_ready && <p className="text-xs text-red-700" data-testid="reset-pin-missing">Reset is locked until the reset PIN is set up.</p>}
              </div>
              <div className="sm:col-span-2">
                <Button onClick={reset} data-access-permission="admin.access_control.delete" disabled={!ready || busy} className="bg-red-600 hover:bg-red-700 w-full sm:w-auto" data-testid="reset-submit">
                  <Trash2 className="w-4 h-4 mr-2" />{busy ? 'Deleting…' : 'Delete all data permanently'}
                </Button>
              </div>
            </section>
          )}
        </>
      )}
    </div>
  );
}
