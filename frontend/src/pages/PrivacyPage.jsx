// Public page (no sign-in), for the Play Store listing: the SitePe website and Android app privacy policy, Hinglish + English.
import React from 'react';
import { Link } from 'react-router-dom';

const EMAIL = 'Abhishek@billpe.com';
const PARTS = [
  ['Hum kaun hain', 'Who we are', 'SitePe (sitepe.app) website aur SitePe Android app construction companies ka hisaab rakhte hain. Dono ek hi account aur ek hi data par chalte hain.', 'SitePe (sitepe.app) and the SitePe Android app keep the accounts of construction companies. Both use the same account and the same data.'],
  ['Kya data lete hain', 'What we collect', 'Aapka naam, phone number, company code aur role; PIN (sirf surakshit hash, asli PIN nahi); company ki entries jo aap ya aapki company likhti hai (bill, challan, payment, kharcha, salary, party, site, photo aur file); kaun sa phone juda hai aur kab sign in hua; suraksha ke liye IP, samay aur galti ke logs.', 'Your name, phone number, company code and role; your PIN (only as a secure hash, never the PIN itself); the records you or your company enter (bills, challans, payments, expenses, salary, parties, sites, photos and files); which phone is linked and when you signed in; IP, time and error logs for security.'],
  ['Kyu lete hain', 'Why', 'Hisaab chalane, reports dikhane, sign-in aur account surakshit rakhne, aur kanoon / hisaab ke records ke liye. Hum aapka data bechte nahi aur vigyapan (ads) nahi dikhate.', 'To run your accounts, show reports, keep sign-in and your account safe, and keep legal and accounting records. We do not sell your data and we show no ads.'],
  ['Kaun dekh sakta hai', 'Who can see it', 'Sirf aapki company ke log, utna jitna Owner ne haq diya hai. SitePe team sirf support ya suraksha ke kaam me. Data rakhne aur email bhejne wali sevaayein (hosting) sirf hamare kaam ke liye. Kanoon maange to.', 'Only people of your company, as far as the Owner has given them rights. The SitePe team only for support or security. Hosting and email providers only to run the service for us. When the law requires it.'],
  ['Phone par', 'On the phone', 'App aapke contacts, SMS, call log ya location nahi padhti. Internet sirf website se aapka hi data laane ke liye.', 'The app does not read your contacts, SMS, call log or location. It uses the internet only to fetch your own data from the website.'],
  ['Suraksha', 'Security', 'Har baat HTTPS par jaati hai. PIN hash ke roop me rakha jaata hai. "Sab jagah se sign out" se aapke saare session ek saath band hote hain.', 'Everything travels over HTTPS. The PIN is stored as a hash. "Sign out everywhere" ends all your sessions at once.'],
  ['Kitne din rakhte hain', 'How long we keep it', 'Jab tak account ya company chalu hai. Account band karne par sign-in, saare session aur PIN band / mita diye jaate hain; company ki hisaab ki entries kanoon ke liye company ke records me rehti hain.', 'While the account or company is active. When an account is closed, sign-in, all sessions and the PIN are ended or deleted; the company\'s accounting records stay in the company\'s books as the law requires.'],
  ['Aapke haq', 'Your rights', 'Apna data dekhna, galti theek karwana (company Owner se) aur account band karna. Sawaal ke liye neeche wala email.', 'See your data, get mistakes corrected (through your company Owner) and close your account. Write to the email below with any question.'],
  ['Bachche', 'Children', 'Yeh seva 18 saal se kam umar ke logon ke liye nahi hai.', 'This service is not meant for people under 18.'],
];

const Part = ({ part: [hi, en, textHi, textEn], i }) => (
  <li className="rounded-xl border border-slate-100 p-4" data-testid={`privacy-part-${i}`}>
    <p className="text-sm font-extrabold text-slate-900">{hi} <span className="font-semibold text-slate-400">· {en}</span></p>
    <p className="mt-1 text-sm leading-relaxed text-slate-700">{textHi}</p>
    <p className="mt-1 text-xs leading-relaxed text-slate-500">{textEn}</p>
  </li>
);

export default function PrivacyPage() {
  return (
    <main className="min-h-screen bg-slate-50 px-4 py-10" data-testid="privacy-page">
      <div className="mx-auto max-w-2xl rounded-2xl border border-slate-200 bg-white p-6 sm:p-8">
        <p className="text-[11px] font-bold uppercase tracking-wider text-teal-700">SitePe · Website + Android app</p>
        <h1 className="mt-1 text-2xl font-black tracking-tight text-slate-900 sm:text-3xl" data-testid="privacy-title">Privacy Policy</h1>
        <p className="mt-1 text-xs text-slate-500" data-testid="privacy-updated">Updated: 18 December 2026 · SitePe</p>
        <ol className="mt-6 space-y-4">{PARTS.map((part, i) => <Part key={part[1]} part={part} i={i} />)}</ol>
        <p className="mt-6 text-sm text-slate-700" data-testid="privacy-contact">Sawaal / Questions: <a className="font-bold text-teal-700 underline" href={`mailto:${EMAIL}`} data-testid="privacy-email">{EMAIL}</a></p>
        <p className="mt-2 text-xs text-slate-500">Is policy me badlav yahin likha jaayega, nayi tareekh ke saath. / Changes to this policy are posted here with a new date.</p>
        <Link to="/delete-account" className="mt-6 inline-flex rounded-lg bg-teal-700 px-4 py-2 text-sm font-bold text-white hover:bg-teal-800" data-testid="privacy-delete-account">Account band karna · Delete account</Link>
      </div>
    </main>
  );
}
