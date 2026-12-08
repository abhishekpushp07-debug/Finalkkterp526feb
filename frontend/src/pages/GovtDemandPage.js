import React, { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { useSite } from '../context/SiteContext';
import { errText, LrShell } from '../components/labour/lrKit';
import { govtApi } from '../components/trips/tripKit';
import { GovtEntries } from '../components/govt/GovtEntries';

export default function GovtDemandPage() {
  const { sites } = useSite();
  const [book, setBook] = useState({ parties: [], rights: {}, kinds: {}, ready: false });
  useEffect(() => { govtApi.parties().then(d => setBook({ ...d, ready: true })).catch(e => toast.error(errText(e, 'Govt vibhag list load nahi hui'))); }, []);
  return (
    <LrShell testId="govt-demand-page" eyebrow="Govt · Sarkari dena" title="Govt Demand"
      subtitle="Sarkari dena: har demand (tareekh, site, kis cheez ka, demand / challan no, rakam, aakhri tareekh) khud hi bill hai aur Checking me jaati hai. Royalty / labour cess receipt se pehle kata ho to yaad dilaya jata hai. Kharcha payment par (EMD / security bhi).">
      {book.ready && !book.parties.length && <p className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900" data-testid="gd-no-party">Abhi koi govt vibhag nahi. Parties me 'Government' (ya jis type ka hisaab 'Govt' ho) ki party jodiye.</p>}
      <GovtEntries parties={book.parties} sites={(sites || []).filter(s => s.id)} kinds={book.kinds} rights={book.rights} />
    </LrShell>
  );
}
