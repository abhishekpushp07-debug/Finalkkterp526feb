// Settings > Account: Night / Day look for this device (Liquid Glass). Not saved with company data.
import React from 'react';
import { Moon, Sun, Check } from 'lucide-react';
import { useLook } from '../../services/look';

const OPTIONS = [
  { id: 'night', label: 'Night', note: 'Dark glass, default', Icon: Moon, sky: '#0B0F17', card: 'rgba(17,24,39,.75)', ink: '#F8FAFC' },
  { id: 'day', label: 'Day', note: 'Light glass for bright rooms', Icon: Sun, sky: '#EEF2F7', card: 'rgba(255,255,255,.8)', ink: '#0F172A' },
];

const Preview = ({ o }) => (
  <span aria-hidden="true" className="relative block h-20 overflow-hidden rounded-xl" style={{ background: `radial-gradient(120px 80px at 20% 0%, rgba(34,211,238,.35), transparent 70%), radial-gradient(120px 80px at 90% 30%, rgba(167,139,250,.35), transparent 70%), ${o.sky}` }}>
    <span className="absolute left-3 top-3 h-14 w-10 rounded-lg border border-white/20" style={{ background: o.card }} />
    <span className="absolute left-16 top-3 right-3 h-6 rounded-lg border border-white/20" style={{ background: o.card }} />
    <span className="absolute left-16 top-11 h-6 w-14 rounded-full" style={{ background: 'linear-gradient(135deg, rgba(52,211,153,.55), rgba(34,211,238,.45))' }} />
    <span className="absolute right-3 top-11 h-6 w-14 rounded-full" style={{ background: 'linear-gradient(135deg, rgba(251,113,133,.55), rgba(251,191,36,.45))' }} />
  </span>
);

export const LookCard = () => {
  const [look, setLook] = useLook();
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm" data-testid="look-card">
      <h2 className="text-base font-extrabold text-slate-900">Look</h2>
      <p className="mt-1 text-sm text-slate-500">Night ya Day — sirf is device par yaad rehta hai. Numbers, reports aur rights par koi asar nahi.</p>
      <div role="radiogroup" aria-label="Look" className="mt-4 grid gap-3 sm:grid-cols-2">
        {OPTIONS.map(o => (
          <button key={o.id} type="button" role="radio" aria-checked={look === o.id} onClick={() => setLook(o.id)} data-testid={`look-option-${o.id}`}
            className={`rounded-2xl border-2 p-3 text-left transition-[border-color,box-shadow,transform] duration-200 active:scale-[.98] ${look === o.id ? 'border-cyan-500 shadow-[0_0_0_4px_rgba(34,211,238,.18)]' : 'border-slate-200 hover:border-slate-300'}`}>
            <Preview o={o} />
            <span className="mt-3 flex items-center gap-2 text-sm font-extrabold text-slate-900">
              <o.Icon className="h-4 w-4 text-slate-500" /> {o.label}
              {look === o.id && <Check className="ml-auto h-4 w-4 text-cyan-600" data-testid={`look-selected-${o.id}`} />}
            </span>
            <span className="block text-xs text-slate-500">{o.note}</span>
          </button>
        ))}
      </div>
    </section>
  );
};
