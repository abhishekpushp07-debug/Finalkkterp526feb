// Settings > Android app (Owner only): approve a phone for the SitePe phone app, see linked phones, unlink.
import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Download, Loader2, LockKeyhole, RefreshCw, Smartphone, Unlink } from 'lucide-react';
import { toast } from 'sonner';
import { useAuth } from '../context/AuthContext';
import api from '../services/managedAxios';
import { Button } from '../components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { JaanchSwitch, LinkCodeCard, PhoneRow, apiWords } from '../components/ownerApp/PhoneParts';
import { ConfirmYesNo } from '../components/ConfirmYesNo';

export const OwnerOnlyCard = ({ words, testId }) => (
  <div className="flex min-h-[60vh] items-center justify-center px-4">
    <div role="alert" data-testid={testId} className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-[0_8px_30px_rgba(15,23,42,0.06)]">
      <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-teal-50"><LockKeyhole className="h-6 w-6 text-teal-700" /></span>
      <h1 className="mt-4 text-lg font-extrabold text-slate-900">Owner only</h1>
      <p className="mt-1 text-sm text-slate-500">{words}</p>
      <Link to="/dashboard" data-testid={`${testId}-home`} className="mt-5 inline-flex rounded-lg bg-teal-700 px-4 py-2 text-sm font-bold text-white hover:bg-teal-800">Go to dashboard</Link>
    </div>
  </div>
);

export default function AndroidAppPage() {
  const { user } = useAuth();
  const owner = Boolean(user?.is_owner);
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [guideError, setGuideError] = useState('');
  const [guide, setGuide] = useState('');   // R-BUG-583: the guide version the download carries
  const [busy, setBusy] = useState('');
  const [personId, setPersonId] = useState('');
  const [shown, setShown] = useState(null);
  const [asking, setAsking] = useState(null);

  const load = useCallback(async () => {
    if (!owner) return;
    setBusy(b => b || 'load'); setError('');
    try { const got = (await api.get('/api/owner-app-links')).data; setData(got); setGuide(got.guide_version || ''); }
    catch (e) { setError(apiWords(e, 'Phones could not be loaded.')); } finally { setBusy(b => (b === 'load' ? '' : b)); }
  }, [owner]);
  useEffect(() => { load(); }, [load]);

  const act = async (name, call, done) => {
    if (busy) return;
    setBusy(name); setError('');
    try { const res = await call(); setData(res.data); done?.(res.data); }
    catch (e) { toast.error(apiWords(e, 'This could not be done. Try again.')); } finally { setBusy(''); }
  };
  const approve = () => act('approve', () => api.post('/api/owner-app-links', { user_id: personId }),
    d => { setShown({ code: d.code, until: Date.now() + d.expires_in * 1000 }); setPersonId(''); });
  const unlink = phone => setAsking(phone.status === 'linked'
    ? { title: `Unlink the phone of ${phone.name || 'this person'}?`, message: 'The app on that phone closes at once. To use it again you approve it again.', yes: 'Yes, unlink',
        run: () => act(phone.id, () => api.post(`/api/owner-app-links/${phone.id}/unlink`), d => toast.success(d.message)) }
    : { title: `Cancel the Link code made for ${phone.name || 'this person'}?`, message: 'The code stops working at once. You can approve the phone again later.', yes: 'Yes, cancel code',
        run: () => act(phone.id, () => api.post(`/api/owner-app-links/${phone.id}/unlink`), () => { setShown(null); toast.success('Code cancelled. It no longer works.'); }) });
  const unlinkAll = () => setAsking({ title: 'Unlink all phones?', message: 'The app closes on every phone at once. Each phone must be approved again to use it.', yes: 'Yes, unlink all',
    run: () => act('all', () => api.post('/api/owner-app-links/unlink-all'), d => { setShown(null); toast.success(d.message); }) });
  const checksOnly = async on => {
    if (busy) return;
    setBusy('jaanch');
    try { const res = await api.post('/api/owner-app-links/jaanch', { checks_only: on }); setData(d => ({ ...d, checks_only: res.data.checks_only })); toast.success(res.data.message); }
    catch (e) { toast.error(apiWords(e, 'This could not be done. Try again.')); } finally { setBusy(''); }
  };
  const answerYes = async () => { const job = asking; setAsking(null); await job.run(); };
  const downloadGuide = async () => {
    if (busy) return;
    setBusy('guide');
    try {
      const res = await api.get('/api/owner-app-links/guide', { responseType: 'blob' });
      const name = /filename="([^"]+)"/.exec(res.headers['content-disposition'] || '')?.[1] || 'sitepe-app-guide.zip';
      const url = URL.createObjectURL(new Blob([res.data], { type: 'application/zip' }));
      const link = document.createElement('a');
      link.href = url; link.download = name; link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setGuideError('');
      toast.success('Guide downloaded');
    } catch (e) {
      // the answer came as a file (blob): read the server's own line from it (4.2.1: what failed + try again)
      const raw = e?.response?.data;
      let words = '';
      if (raw instanceof Blob) { try { words = JSON.parse(await raw.text())?.detail || ''; } catch { words = ''; } }
      const text = (typeof words === 'string' && words) || apiWords(e, 'The guide could not be downloaded. Check the internet and try again.');
      setGuideError(text);
      toast.error(text);
    } finally { setBusy(''); }
  };

  if (!owner) return <OwnerOnlyCard words="Only the company owner can approve or unlink a phone." testId="android-app-owner-only" />;
  const phones = data?.phones || [];
  const full = phones.length >= (data?.max || 5);

  return (
    <div className="mx-auto max-w-4xl space-y-8 px-4 py-6 sm:px-6" data-testid="android-app-page">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <p className="text-[11px] font-bold uppercase tracking-wider text-teal-700">Owner only</p>
          <h1 className="text-2xl font-black tracking-tight text-slate-900 sm:text-3xl" data-testid="android-app-title">Android app</h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-500">Approve a phone for the owner app. It opens with that person&apos;s own 4-digit PIN and shows only the reports that person can see here. The app can read; it cannot change anything.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" onClick={downloadGuide} disabled={!!busy} data-testid="android-app-guide-download">
            {busy === 'guide' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Download className="mr-2 h-4 w-4" />}Download guide{guide && <span className="ml-1 font-mono text-xs text-slate-500" data-testid="android-app-guide-version">v{guide}</span>} (.zip)
          </Button>
          <Button variant="outline" onClick={load} disabled={!!busy} data-testid="android-app-refresh"><RefreshCw className={`mr-2 h-4 w-4 ${busy === 'load' ? 'animate-spin' : ''}`} />Refresh</Button>
        </div>
      </header>

      {error && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800" data-testid="android-app-error">{error}</p>}
      {guideError && (
        <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900" data-testid="android-app-guide-error">
          <span className="min-w-0 flex-1">{guideError}</span>
          <Button size="sm" variant="outline" onClick={downloadGuide} disabled={!!busy} data-testid="android-app-guide-retry">Try again</Button>
        </div>
      )}

      <section className="rounded-2xl border border-slate-200 bg-white p-5" data-testid="android-app-approve">
        <h2 className="text-sm font-extrabold text-slate-900">Approve a phone</h2>
        <p className="mt-1 text-xs text-slate-500">One approval joins one phone. Up to {data?.max || 5} phones in a company.</p>
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <Select value={personId} onValueChange={setPersonId} disabled={!data || full}>
            <SelectTrigger className="w-full sm:w-80" data-testid="android-app-person"><SelectValue placeholder="Choose a person" /></SelectTrigger>
            <SelectContent>
              {(data?.people || []).map(p => <SelectItem key={p.id} value={p.id} data-testid={`android-app-person-${p.id}`}>{p.name} · {p.phone}{p.owner ? ' · Owner' : ''}</SelectItem>)}
            </SelectContent>
          </Select>
          <Button onClick={approve} disabled={!personId || !!busy || full} className="bg-teal-700 hover:bg-teal-800" data-testid="android-app-approve-button">
            {busy === 'approve' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Smartphone className="mr-2 h-4 w-4" />}Approve
          </Button>
        </div>
        {full && <p className="mt-3 text-xs font-semibold text-amber-700" data-testid="android-app-full">{data.max} phones are already linked or waiting. Unlink one to approve another.</p>}
        {shown && <LinkCodeCard code={shown.code} until={shown.until} onClose={() => { setShown(null); load(); }} />}
      </section>

      <section data-testid="android-app-phones">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-extrabold text-slate-900">Linked phones <span className="ml-1 rounded-full bg-slate-100 px-2 py-0.5 text-xs font-bold text-slate-600" data-testid="android-app-count">{phones.length} of {data?.max || 5}</span></h2>
          {phones.length > 0 && <Button variant="outline" size="sm" onClick={unlinkAll} disabled={!!busy} className="border-rose-200 text-rose-700 hover:bg-rose-50" data-testid="android-app-unlink-all">
            {busy === 'all' ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Unlink className="mr-2 h-4 w-4" />}Unlink all
          </Button>}
        </div>
        {!data && busy === 'load' && <div className="h-20 animate-pulse rounded-2xl bg-slate-100" data-testid="android-app-loading" />}
        {data && !phones.length && <p className="rounded-2xl border border-dashed border-slate-300 bg-white px-4 py-8 text-center text-sm text-slate-500" data-testid="android-app-empty">No phone is linked yet.</p>}
        <ul className="space-y-3">{phones.map(phone => <PhoneRow key={phone.id} phone={phone} busy={busy === phone.id} onUnlink={unlink} />)}</ul>
      </section>
      {data && <JaanchSwitch on={data.checks_only} busy={!!busy} onChange={checksOnly} />}
      <ConfirmYesNo open={!!asking} title={asking?.title} message={asking?.message} yesLabel={asking?.yes} noLabel="No"
        onYes={answerYes} onNo={() => setAsking(null)} testId="android-app-confirm" />
    </div>
  );
}
