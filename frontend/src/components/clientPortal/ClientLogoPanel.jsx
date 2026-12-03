// Settings > Client Portal > one client: the client's own logo on its portal header (owner rule 2026-12-03: logo only, SitePe colours).
import React, { useEffect, useRef, useState } from 'react';
import { ImagePlus, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import api from '../../services/managedAxios';
import { words } from './clientApi';

const LIMIT = 3 * 1024 * 1024;

export const ClientLogoPanel = ({ client, onChanged }) => {
  const base = `/api/client-portal/admin/clients/${client.id}/logo`;
  const logo = client.portal.logo;
  const [shown, setShown] = useState('');
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState('');
  const picker = useRef(null);
  const local = useRef('');
  const drop = () => { if (local.current) { URL.revokeObjectURL(local.current); local.current = ''; } };
  useEffect(() => drop, []);
  useEffect(() => {
    let url = '';
    drop(); setFile(null);
    if (logo) api.get(base, { responseType: 'blob', params: { v: logo.id } }).then(r => { url = URL.createObjectURL(r.data); setShown(url); }).catch(() => setShown(''));
    else setShown('');
    return () => { if (url) URL.revokeObjectURL(url); };
  }, [base, logo]);
  const choose = e => {
    const picked = e.target.files?.[0];
    e.target.value = '';
    if (!picked) return;
    if (picked.size > LIMIT) { toast.error('Logo picture 3 MB tak ki ho sakti hai'); return; }
    drop(); local.current = URL.createObjectURL(picked);
    setFile(picked); setShown(local.current);
  };
  const run = async (kind) => {
    setBusy(kind);
    try {
      let res;
      if (kind === 'save') { const body = new FormData(); body.append('file', file); res = await api.put(base, body); }
      else res = await api.delete(base);
      toast.success(res.data.message); onChanged();
    } catch (e) { toast.error(words(e, 'Logo ka kaam nahi hua')); } finally { setBusy(''); }
  };
  return (
    <div className="flex flex-wrap items-center gap-3" data-testid={`portal-logo-${client.id}`}>
      <div className="flex h-16 w-32 items-center justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50 p-2" data-testid={`portal-logo-preview-${client.id}`}>
        {shown ? <img src={shown} alt={`${client.name} logo`} className="max-h-full max-w-full object-contain" data-testid={`portal-logo-image-${client.id}`} />
          : <span className="text-[11px] text-slate-400" data-testid={`portal-logo-none-${client.id}`}>Koi logo nahi</span>}
      </div>
      <input ref={picker} type="file" accept="image/png,image/jpeg,image/webp" onChange={choose} className="hidden" data-testid={`portal-logo-file-${client.id}`} />
      <Button size="sm" variant="outline" disabled={!!busy} onClick={() => picker.current?.click()} data-testid={`portal-logo-choose-${client.id}`}><ImagePlus className="mr-2 h-4 w-4" />{logo || file ? 'Choose another' : 'Choose logo'}</Button>
      {file && <Button size="sm" disabled={!!busy} onClick={() => run('save')} className="bg-teal-700 hover:bg-teal-800" data-testid={`portal-logo-save-${client.id}`}>{busy === 'save' && <Loader2 className="mr-1 h-4 w-4 animate-spin" />}Save logo</Button>}
      {logo && !file && <Button size="sm" variant="outline" disabled={!!busy} onClick={() => run('remove')} className="text-rose-700" data-testid={`portal-logo-remove-${client.id}`}>{busy === 'remove' && <Loader2 className="mr-1 h-4 w-4 animate-spin" />}Remove</Button>}
    </div>
  );
};
