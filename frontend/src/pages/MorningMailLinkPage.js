import React, { useState } from 'react';
import { useLocation } from 'react-router-dom';
import axios from 'axios';
import { CheckCircle2, Loader2, Mail, MailX } from 'lucide-react';

// The two links inside the morning Control email (confirm, stop). No sign-in; one tap, so mail scanners cannot act alone.
const TEXT = {
  confirm: { title: 'Subah ka Control email', ask: 'Is pate par roz subah 7 baje Control Desk ki ginti aaye?', button: 'Haan, confirm karo', Icon: Mail },
  stop: { title: 'Subah ka email band karein?', ask: 'Is pate par subah ka Control email aana band ho jayega.', button: 'Haan, band karo', Icon: MailX },
};

export default function MorningMailLinkPage() {
  const { pathname, search } = useLocation();
  const kind = pathname.endsWith('/stop') ? 'stop' : 'confirm';
  const token = new URLSearchParams(search).get('t') || '';
  const [state, setState] = useState({ busy: false, done: null, error: '' });
  const { title, ask, button, Icon } = TEXT[kind];
  const go = async () => {
    setState({ busy: true, done: null, error: '' });
    try {
      const r = await axios.post(`${process.env.REACT_APP_BACKEND_URL}/api/morning-mail/${kind}`, { token });
      setState({ busy: false, done: r.data, error: '' });
    } catch (e) {
      const detail = e.response?.data?.detail;
      setState({ busy: false, done: null, error: typeof detail === 'string' ? detail
        : e.response?.status === 422 ? 'Link purana ya galat hai' : 'Abhi nahi ho saka. Thodi der baad dobara kholiye.' });
    }
  };
  return <main className="min-h-screen grid place-items-center bg-slate-50 px-5" data-testid={`morning-mail-${kind}-page`}>
    <section className="w-full max-w-md rounded-3xl border border-slate-200 bg-white p-8 shadow-sm animate-in fade-in slide-in-from-bottom-2">
      <span className="inline-grid h-12 w-12 place-items-center rounded-2xl bg-rose-50 text-rose-600"><Icon size={22} /></span>
      <h1 className="mt-5 text-2xl font-black tracking-tight text-slate-900">{title}</h1>
      {state.done ? <p className="mt-4 flex items-start gap-2 rounded-xl bg-emerald-50 px-4 py-3 text-sm font-semibold text-emerald-800" data-testid="morning-mail-link-done">
        <CheckCircle2 size={17} className="mt-0.5 shrink-0" />{state.done.message} ({state.done.email})</p>
        : <>
          <p className="mt-2 text-sm text-slate-600">{ask}</p>
          {state.error && <p role="alert" className="mt-4 rounded-xl bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-800" data-testid="morning-mail-link-error">{state.error}</p>}
          <button type="button" onClick={go} disabled={state.busy || !token} data-testid={`morning-mail-${kind}-button`}
            className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-full bg-slate-900 px-5 py-3 text-sm font-bold text-white transition-[background-color,transform] duration-150 hover:bg-slate-800 active:scale-[0.98] disabled:opacity-50">
            {state.busy && <Loader2 size={16} className="animate-spin" />}{button}</button>
        </>}
    </section>
  </main>;
}
