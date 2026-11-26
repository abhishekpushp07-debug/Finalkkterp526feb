import React, { useCallback, useEffect, useState } from 'react';
import { BellRing, Loader2, Mail } from 'lucide-react';
import { toast } from 'sonner';
import { errText, lrApi } from './lrKit';
import { HaazriContactRow } from './HaazriContactRow';

// Evening haazri summary: who gets each site's day total at 8 PM IST, and today's live picture.
export const HaazriSettings = () => {
  const [data, setData] = useState(null);
  const [today, setToday] = useState({});
  const load = useCallback(async () => {
    try {
      const [c, t] = await Promise.all([lrApi.haazriContacts(), lrApi.haazriToday()]);
      setData(c);
      setToday(Object.fromEntries((t.sites || []).map(s => [s.site_id, s])));
    } catch (e) { toast.error(errText(e, 'Summary settings load nahi hui')); }
  }, []);
  useEffect(() => { load(); }, [load]);
  const onSaved = (siteId, contact) => setData(d => ({ ...d, sites: d.sites.map(s => (s.site_id === siteId ? { ...s, contact } : s)) }));
  if (!data) return <div className="flex justify-center py-14"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div>;
  return (
    <div className="space-y-4" data-testid="hz-settings">
      <div className="flex flex-wrap gap-4 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-950" data-testid="hz-explainer">
        <BellRing className="h-5 w-5 shrink-0 text-amber-700" />
        <div className="min-w-0 flex-1 space-y-1">
          <p className="font-black">Har shaam 8 baje (IST) har site ki aaj ki haazri</p>
          <p>Chune hue employee ko app me alert, aur email site contact ko (aur employee ko, agar unki profile me email hai). Alert me jo contractor pichhle 7 din me aaye par aaj nahi, unka naam aata hai, taaki entry aaj hi bhar jaye.</p>
          <p className="flex items-center gap-1 text-xs text-amber-800"><Mail className="h-3.5 w-3.5" />Phone number abhi sirf save hota hai (WhatsApp/SMS baad me). Email me rupaye ki rakam nahi jati, sirf log aur kaam.</p>
        </div>
      </div>
      {!data.can_change && <p className="text-xs font-semibold text-slate-500" data-testid="hz-readonly">Sirf owner ye log badal sakte hain.</p>}
      {data.sites.map(s => <HaazriContactRow key={s.site_id} site={s} people={data.employees} today={today[s.site_id]} canChange={data.can_change} onSaved={onSaved} />)}
      {!data.sites.length && <p className="py-10 text-center text-slate-500" data-testid="hz-empty">Koi chalu site nahi.</p>}
    </div>
  );
};
