// Public page (no sign-in), for the Play Store listing: how a person closes the SitePe account, and what is kept.
import React from 'react';
import { Link } from 'react-router-dom';

const STEPS = [
  ['Website', 'sitepe.app par sign in → Settings → Account → "Mera account band karo" (Owner: "Company band karo").'],
  ['SitePe Android app', 'App me Account → "Account band karo". Wahi maang website par bhi dikhti hai; dono ek hi account hain.'],
  ['Staff', 'Apne PIN se maang bhejiye. Company ke Owner ki manzoori ke baad account band: sign in nahi, har session aur juda phone band, PIN mita diya jaata hai.'],
  ['Owner', 'Owner ka account poori company hai. Maang ke 30 din baad company band: koi sign in nahi kar sakta. 30 din tak maang wapas li ja sakti hai.'],
  ['Kya rehta hai', 'Company ke hisaab ki entries (bill, challan, payment, salary aadi) kanoon aur hisaab ke liye company ke records me rehti hain; unme aapka naam likhne wale ke roop me rehta hai.'],
];

export default function DeleteAccountPage() {
  return (
    <main className="min-h-screen bg-slate-50 px-4 py-10" data-testid="delete-account-page">
      <div className="mx-auto max-w-2xl rounded-2xl border border-slate-200 bg-white p-6 sm:p-8">
        <p className="text-[11px] font-bold uppercase tracking-wider text-teal-700">SitePe · Website + Android app</p>
        <h1 className="mt-1 text-2xl font-black tracking-tight text-slate-900 sm:text-3xl" data-testid="delete-account-title">Account band karna (delete)</h1>
        <ol className="mt-6 space-y-4">
          {STEPS.map(([head, text], i) => (
            <li key={head} className="rounded-xl border border-slate-100 p-4" data-testid={`delete-account-step-${i}`}>
              <p className="text-sm font-extrabold text-slate-900">{head}</p>
              <p className="mt-1 text-sm leading-relaxed text-slate-600">{text}</p>
            </li>))}
        </ol>
        <Link to="/login" className="mt-6 inline-flex rounded-lg bg-teal-700 px-4 py-2 text-sm font-bold text-white hover:bg-teal-800" data-testid="delete-account-sign-in">Sign in karke maang bhejiye</Link>
      </div>
    </main>
  );
}
