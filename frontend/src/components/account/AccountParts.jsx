// Settings > Account, the pieces: sign out everywhere, the staff ask, the Owner's company closing, the staff asks waiting for the Owner.
import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Loader2, LogOut } from 'lucide-react';
import { toast } from 'sonner';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/managedAxios';
import { signOutAll, NOT_EVERYWHERE } from '../../services/signOut';
import { Button } from '../ui/button';
import { PinField } from '../auth/PinField';
import { apiWords, when } from '../ownerApp/PhoneParts';

export const Card = ({ title, words, testId, tone = 'slate', children }) => (
  <section className={`rounded-2xl border bg-white p-5 ${tone === 'rose' ? 'border-rose-200' : 'border-slate-200'}`} data-testid={testId}>
    <h2 className="text-sm font-extrabold text-slate-900">{title}</h2>
    {words && <p className="mt-1 max-w-2xl text-xs leading-relaxed text-slate-500">{words}</p>}
    <div className="mt-4">{children}</div>
  </section>
);

export const Alert = ({ text, testId }) => (text
  ? <p role="alert" className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800" data-testid={testId}>{text}</p> : null);

export const SignOutCard = () => {
  const { logout } = useAuth();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const everywhere = async () => {   // R-BUG-547: when the server cannot be reached, this browser stays signed in and says so
    setBusy(true);
    if (await signOutAll()) { logout(); navigate('/login'); return; }
    setBusy(false); toast.error(NOT_EVERYWHERE.split('. ')[0] + '. Thodi der baad dobara dabaiye.');
  };
  return (
    <Card title="Sab jagah se sign out" words="Aapke saare session band: yeh browser, doosre computer aur har phone. Dobara aane ke liye apne PIN se sign in kijiye." testId="account-sign-out">
      <Button variant="outline" disabled={busy} onClick={everywhere} data-testid="account-sign-out-all">
        {busy ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <LogOut className="mr-2 h-4 w-4" />}Sab jagah se sign out
      </Button>
    </Card>);
};

// One small form: optional reason + own PIN + a red button; `send` gets {pin, reason}.
export const AskForm = ({ label, send, ready = true, testId, children }) => {
  const [pin, setPin] = useState('');
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const submit = async e => {
    e.preventDefault(); setBusy(true); setError('');
    try { await send({ pin, reason }); } catch (err) { setError(apiWords(err, 'Abhi nahi ho saka. Dobara koshish kijiye.')); setPin(''); } finally { setBusy(false); }
  };
  return (
    <form onSubmit={submit} className="space-y-4" data-testid={testId}>
      {children}
      <textarea value={reason} onChange={e => setReason(e.target.value)} maxLength={300} rows={2} placeholder="Kaaran (zaroori nahi)"
        className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none" data-testid={`${testId}-reason`} />
      <PinField label="Apna PIN, pakka karne ke liye" value={pin} onChange={setPin} testId={`${testId}-pin`} />
      <Alert text={error} testId={`${testId}-error`} />
      <Button type="submit" disabled={busy || pin.length !== 4 || !ready} className="bg-rose-700 hover:bg-rose-800" data-testid={`${testId}-submit`}>
        {busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}{label}
      </Button>
    </form>);
};

export const TakeBack = ({ text, testId, onDone }) => {
  const [busy, setBusy] = useState(false);
  const back = async () => {
    setBusy(true);
    try { onDone((await api.post('/api/account/close/cancel')).data); toast.success('Maang wapas le li gayi.'); }
    catch (err) { toast.error(apiWords(err, 'Wapas nahi ho saka.')); } finally { setBusy(false); }
  };
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-amber-50 px-4 py-3" data-testid={testId}>
      <p className="text-sm font-semibold text-amber-900" data-testid={`${testId}-text`}>{text}</p>
      <Button variant="outline" disabled={busy} onClick={back} data-testid={`${testId}-button`}>Maang wapas lo</Button>
    </div>);
};

export const askedText = ask => `Maang bheji: ${when(ask.asked_at)}${ask.reason ? ` · "${ask.reason}"` : ''}`;
