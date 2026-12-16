// Settings > Account: staff ask to close their own account (Owner approves); the Owner closes the company 30 days after asking.
import React, { useState } from 'react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { AskForm, Card, TakeBack, askedText } from './AccountParts';

const day = iso => new Date(iso).toLocaleDateString('en-IN', { timeZone: 'Asia/Kolkata', day: '2-digit', month: 'short', year: 'numeric' });

const post = async (body, onDone) => {
  const res = await api.post('/api/account/close', body);
  onDone(res.data);
  toast.success('Maang darj ho gayi.');
};

export const CloseMine = ({ state, onDone }) => (
  <Card title="Mera account band karo" testId="account-close-mine"
    words="Owner ki manzoori ke baad aapka account band hoga: aap website aur app me sign in nahi kar payenge, har session aur juda phone band. Aapki likhi entries company ke hisaab me waise hi rahengi.">
    {state.ask
      ? <TakeBack text={`Owner ki manzoori ka intezaar. ${askedText(state.ask)}`} testId="account-close-mine-waiting" onDone={onDone} />
      : <AskForm label="Account band karne ki maang bhejo" testId="account-close-mine-form" send={body => post(body, onDone)} />}
  </Card>
);

export const CloseCompany = ({ state, onDone }) => {
  const [typed, setTyped] = useState('');
  const { code, closes_at: closes } = state.company;
  return (
    <Card title="Company band karo" tone="rose" testId="account-close-company"
      words={`Owner ka account = poori company. Maang ke ${state.close_days} din baad company band: koi sign in nahi kar payega, har session ruk jayega. Tab tak sab pehle jaisa chalega aur aap maang wapas le sakte hain. Koi entry ya hisaab mitaya nahi jaata.`}>
      {closes
        ? <TakeBack text={`Company ${day(closes)} ko band hogi. ${askedText(state.ask || {})}`} testId="account-close-company-closing" onDone={onDone} />
        : <AskForm label={`${state.close_days} din baad company band karo`} testId="account-close-company-form" ready={typed.trim().toUpperCase() === code}
            send={body => post({ ...body, company_code: typed.trim().toUpperCase() }, onDone)}>
          <label className="block text-[11px] font-bold text-slate-500" htmlFor="account-company-code">Pakka karne ke liye company code likhiye: <b className="text-slate-900">{code}</b></label>
          <input id="account-company-code" value={typed} onChange={e => setTyped(e.target.value)} autoComplete="off"
            className="w-48 rounded-xl border border-slate-200 px-3 py-2 font-mono text-sm uppercase focus:border-rose-600 focus:outline-none" data-testid="account-close-company-code" />
        </AskForm>}
    </Card>);
};
