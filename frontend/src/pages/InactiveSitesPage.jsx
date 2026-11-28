import React, { useCallback, useEffect, useState } from 'react';
import { CameraOff, Download, Loader2, LockKeyhole, PenLine, PiggyBank, RefreshCw } from 'lucide-react';
import { Link } from 'react-router-dom';
import { toast } from 'sonner';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import api from '../services/managedAxios';
import { downloadFile, errorMessage } from '../services/fileDownload';
import { Button } from '../components/ui/button';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '../components/ui/dialog';
import { ActiveSiteRow, HistoryList, InactiveSiteRow } from '../components/sites/SiteRows';
import { StatusChangeDialog } from '../components/sites/StatusChangeDialog';
import { ProofCard } from '../components/sites/ProofCard';
import { PhotoSwitchCard } from '../components/sites/PhotoSwitchCard';
import { SitePhotosDialog } from '../components/sites/SitePhotosDialog';
import { EVENT_WORDS, apiError, fmtCount, fmtWhen } from '../components/sites/siteFormat';

const PROMISES = [
  [PiggyBank, 'Accounts never move', 'An inactive site stays in every report, ledger and company total.', 'text-emerald-700 bg-emerald-50'],
  [PenLine, 'View only', 'No new entry and no change on an inactive site. Its ledger stays open to read and download as proof.', 'text-sky-700 bg-sky-50'],
  [CameraOff, 'No new photos', 'Photos cannot be added to an inactive site until it is reactivated. Old photos are deleted only if you turn the switch below on.', 'text-amber-700 bg-amber-50'],
];

const OwnerOnly = () => (
  <div className="flex min-h-[60vh] items-center justify-center px-4">
    <div role="alert" data-testid="inactive-sites-owner-only" className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-[0_8px_30px_rgba(15,23,42,0.06)]">
      <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-teal-50"><LockKeyhole className="h-6 w-6 text-teal-700" /></span>
      <h1 className="mt-4 text-lg font-extrabold text-slate-900">Owner only</h1>
      <p className="mt-1 text-sm text-slate-500">Only the company owner can make a site inactive or active again.</p>
      <Link to="/dashboard" data-testid="inactive-sites-owner-only-home" className="mt-5 inline-flex rounded-lg bg-teal-700 px-4 py-2 text-sm font-bold text-white hover:bg-teal-800">Go to dashboard</Link>
    </div>
  </div>
);

const Section = ({ title, count, note, children, testId }) => (
  <section className="space-y-3" data-testid={testId}>
    <div className="flex flex-wrap items-baseline gap-x-3">
      <h2 className="text-base font-extrabold tracking-tight text-slate-900 md:text-lg">{title}</h2>
      <span className="rounded-full bg-slate-200 px-2 py-0.5 text-xs font-bold tabular-nums text-slate-700" data-testid={`${testId}-count`}>{fmtCount(count)}</span>
      {note && <span className="text-xs text-slate-500">{note}</span>}
    </div>
    {children}
  </section>
);

const ProofViewer = ({ eventId, onClose }) => {
  const [event, setEvent] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let live = true;
    api.get(`/api/site-inactive/events/${eventId}`).then(r => live && setEvent(r.data.event))
      .catch(e => live && setError(apiError(e, 'The proof could not be loaded.')));
    return () => { live = false; };
  }, [eventId]);
  const download = async () => {
    setBusy(true);
    try { await downloadFile(`/api/site-inactive/events/${eventId}/statement`, {}, 'site-statement.xlsx'); }
    catch (e) { toast.error(await errorMessage(e, 'The statement could not be downloaded.')); } finally { setBusy(false); }
  };
  const [word] = EVENT_WORDS[event?.kind] || [''];
  return (
    <Dialog open onOpenChange={open => { if (!open) onClose(); }}>
      <DialogContent className="max-h-[92vh] max-w-2xl overflow-y-auto rounded-3xl" data-testid="site-proof-dialog">
        <DialogHeader className="text-left">
          <DialogTitle className="text-lg font-black tracking-tight text-slate-900" data-testid="site-proof-dialog-title">{event ? `${event.site_name} · ${word}` : 'Proof'}</DialogTitle>
          <DialogDescription className="text-xs text-slate-500">{event ? `${fmtWhen(event.at)} · ${event.by_name}${event.reason ? ` · “${event.reason}”` : ''}` : 'Loading…'}</DialogDescription>
        </DialogHeader>
        {error && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">{error}</p>}
        {!event && !error && <Loader2 className="mx-auto my-8 h-7 w-7 animate-spin text-teal-600" />}
        {event && <ProofCard proof={event.proof} stoppedNote="The site status was put back." />}
        <div className="flex flex-wrap justify-end gap-2">
          {event && <Button variant="outline" onClick={download} disabled={busy} data-testid="site-statement-download">
            {busy ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Download className="mr-2 h-4 w-4" />}Site statement (Excel)</Button>}
          <Button onClick={onClose} data-testid="site-proof-close">Close</Button>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default function InactiveSitesPage() {
  const { user } = useAuth();
  const { refreshSites } = useSite();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [change, setChange] = useState(null);
  const [proofId, setProofId] = useState(null);
  const owner = Boolean(user?.is_owner);

  const load = useCallback(async () => {
    if (!owner) { setLoading(false); return; }
    setLoading(true); setError('');
    try { setData((await api.get('/api/site-inactive/overview')).data); }
    catch (e) { setError(apiError(e, 'Sites could not be loaded.')); } finally { setLoading(false); }
  }, [owner]);
  useEffect(() => { load(); }, [load]);
  const changed = useCallback(() => { load(); refreshSites(); }, [load, refreshSites]);
  const makeInactive = useCallback(site => setChange({ site, toInactive: true }), []);
  const reactivate = useCallback(site => setChange({ site, toInactive: false }), []);
  const closeChange = useCallback(() => setChange(null), []);
  const closeProof = useCallback(() => setProofId(null), []);
  const [photoSite, setPhotoSite] = useState(null);
  const [photoBusy, setPhotoBusy] = useState(false);
  const closePhotos = useCallback(() => setPhotoSite(null), []);
  const photoAct = useCallback(async (site, path, done) => {
    setPhotoBusy(true);
    try { await api.post(`/api/site-photos/${site.id}/${path}`); toast.success(done); await load(); }
    catch (e) { toast.error(apiError(e, 'This could not be done.')); } finally { setPhotoBusy(false); }
  }, [load]);
  const restorePhotos = useCallback(site => photoAct(site, 'restore', 'Photos are kept. Nothing will be deleted.'), [photoAct]);
  const stopPhotos = useCallback(site => photoAct(site, 'stop', 'Stopped. The photos still there are kept.'), [photoAct]);

  if (!owner) return <OwnerOnly />;
  const sites = data?.sites || [];
  const active = sites.filter(s => s.status !== 'inactive');
  const inactive = sites.filter(s => s.status === 'inactive');

  return (
    <div className="mx-auto max-w-5xl space-y-8 px-4 py-6 sm:px-6" data-testid="inactive-sites-page">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <p className="text-[11px] font-bold uppercase tracking-wider text-teal-700">Owner only</p>
          <h1 className="text-2xl font-black tracking-tight text-slate-900 sm:text-3xl" data-testid="inactive-sites-title">Inactive Sites</h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-500" data-testid="inactive-sites-subtitle">Close a finished site without touching a single rupee. Every number is compared before and after — if one moves, nothing is changed.</p>
        </div>
        <Button variant="outline" onClick={load} disabled={loading} data-testid="inactive-sites-refresh"><RefreshCw className={`mr-2 h-4 w-4 ${loading ? 'animate-spin' : ''}`} />Refresh</Button>
      </header>

      <div className="grid gap-3 sm:grid-cols-[repeat(3,minmax(0,1fr))]" data-testid="inactive-sites-promises">
        {PROMISES.map(([Icon, title, text, tone]) => (
          <div key={title} className="flex items-start gap-3 rounded-2xl border border-slate-200 bg-white p-4">
            <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${tone}`}><Icon className="h-4 w-4" /></span>
            <span className="min-w-0"><span className="block text-sm font-extrabold text-slate-900">{title}</span><span className="block text-xs text-slate-500">{text}</span></span>
          </div>))}
      </div>
      <PhotoSwitchCard onChanged={load} />

      {error && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800" data-testid="inactive-sites-error">{error}</p>}
      {loading && !data && <div className="space-y-3" data-testid="inactive-sites-loading">{[0, 1, 2].map(i => <div key={i} className="h-20 animate-pulse rounded-2xl bg-slate-100" />)}</div>}

      {data && <>
        <Section title="Active sites" count={active.length} testId="active-sites-section">
          <ul className="space-y-3">{active.map((site, i) => <ActiveSiteRow key={site.id} site={site} index={i} onMakeInactive={makeInactive} />)}</ul>
        </Section>
        <Section title="Inactive sites" count={inactive.length} note="Still counted in every report and total" testId="inactive-sites-section">
          {inactive.length
            ? <ul className="space-y-3">{inactive.map((site, i) => <InactiveSiteRow key={site.id} site={site} index={i} onReactivate={reactivate} onProof={setProofId}
              photoBar={{ switchOn: data.photo_switch_on, busy: photoBusy, onOpen: setPhotoSite, onRestore: restorePhotos, onStop: stopPhotos }} />)}</ul>
            : <p className="rounded-2xl border border-dashed border-slate-300 bg-white px-4 py-8 text-center text-sm text-slate-500" data-testid="inactive-sites-empty">No inactive sites. When a site's work is finished, make it inactive from the list above.</p>}
        </Section>
        {data.history.length > 0 && <Section title="History" count={data.history.length} testId="site-history-section">
          <HistoryList events={data.history} onProof={setProofId} />
        </Section>}
      </>}

      {change && <StatusChangeDialog key={`${change.site.id}-${change.toInactive}`} site={change.site} toInactive={change.toInactive} onClose={closeChange} onChanged={changed} />}
      {proofId && <ProofViewer eventId={proofId} onClose={closeProof} />}
      {photoSite && <SitePhotosDialog key={photoSite.id} site={photoSite} onClose={closePhotos} onChanged={load} />}
    </div>
  );
}
