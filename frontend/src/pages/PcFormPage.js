import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../components/ui/button';
import { PcEntryForm } from '../components/pc/PcEntryForm';
import { errText, pcApi, PcShell } from '../components/pc/pcKit';

export default function PcFormPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [entry, setEntry] = useState(null);
  const [loading, setLoading] = useState(Boolean(id));
  useEffect(() => {
    if (!id) return;
    pcApi.entry(id).then(d => setEntry(d.entry)).catch(e => { toast.error(errText(e, 'PC entry nahi mili')); navigate('/pc'); }).finally(() => setLoading(false));
  }, [id, navigate]);
  const locked = entry && !entry.can_edit;
  return (
    <PcShell testId="pc-form-page" title={id ? `PC badliye ${entry?.pc_no || ''}` : 'New PC'}
      subtitle={id ? 'Badalne par wajah likhni hoti hai; entry dobara check hoti hai.' : 'Site, officer aur rakam bhariye. Entry save hote hi site ke PC tab me gin li jati hai.'}
      actions={<Button variant="outline" onClick={() => navigate('/pc')} data-testid="pc-form-back"><ArrowLeft className="mr-2 h-4 w-4" />PC list</Button>}>
      <div className="mx-auto max-w-3xl">
        {loading ? <div className="flex justify-center py-16"><Loader2 className="h-7 w-7 animate-spin text-slate-400" /></div>
          : locked ? <p className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-700" data-testid="pc-form-locked">{entry.kind === 'entry' ? 'PC badalne ka haq aapke paas nahi hai. Owner se maangiye.' : 'Reverse hui PC entry badli nahi jaati. Sahi entry ke liye nayi PC banaiye.'}</p>
            : <PcEntryForm key={entry?.id || 'new'} entry={entry} />}
      </div>
    </PcShell>
  );
}
