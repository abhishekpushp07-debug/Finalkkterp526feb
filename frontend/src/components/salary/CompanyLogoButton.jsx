// "Company logo" (Owner / Super Admin): the picture printed above the company name on the Salary Slip PDF. Without a logo only the name is printed.
import React, { useEffect, useRef, useState } from 'react';
import { ImagePlus, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/managedAxios';
import { Button } from '../ui/button';
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from '../ui/dialog';

const BASE = '/api/company/logo';
const explain = (error, fallback) => (typeof error.response?.data?.detail === 'string' ? error.response.data.detail : fallback);

export const LogoDialog = ({ onClose }) => {
  const [logo, setLogo] = useState(undefined);
  const [shown, setShown] = useState('');
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const picker = useRef(null);

  const show = async info => {
    setLogo(info.logo); setFile(null);
    if (!info.logo) { setShown(''); return; }
    const picture = await api.get(`${BASE}/image`, { responseType: 'blob', params: { v: info.logo.id } }).catch(() => null);
    setShown(picture ? URL.createObjectURL(picture.data) : '');
  };
  useEffect(() => { api.get(BASE).then(r => show(r.data)).catch(e => { setLogo(null); setError(explain(e, 'Logo nahi khula.')); }); }, []);
  useEffect(() => () => { if (shown) URL.revokeObjectURL(shown); }, [shown]);

  const choose = e => {
    const picked = e.target.files?.[0];
    e.target.value = '';
    if (!picked) return;
    if (picked.size > 3 * 1024 * 1024) { setError('The logo picture can be at most 3 MB'); return; }
    setError(''); setFile(picked); setShown(URL.createObjectURL(picked));
  };
  const save = async () => {
    setBusy('save'); setError('');
    try {
      const body = new FormData();
      body.append('file', file);
      const r = await api.put(BASE, body);
      toast.success(r.data.message); window.dispatchEvent(new Event('sp-company-logo'));
      await show(r.data);
    } catch (e) { setError(explain(e, 'Logo save nahi hua. Dobara koshish karein.')); } finally { setBusy(''); }
  };
  const remove = async () => {
    setBusy('remove'); setError('');
    try { const r = await api.delete(BASE); toast.success(r.data.message); window.dispatchEvent(new Event('sp-company-logo')); await show(r.data); }
    catch (e) { setError(explain(e, 'Logo nahi hata. Dobara koshish karein.')); } finally { setBusy(''); }
  };

  return (
    <Dialog open onOpenChange={open => !open && !busy && onClose()}>
      <DialogContent data-testid="company-logo-dialog" style={{ width: 'min(26rem, calc(100vw - 2rem))' }}>
        <DialogHeader><DialogTitle className="flex items-center gap-2"><ImagePlus className="h-5 w-5 text-amber-600" />Company logo</DialogTitle></DialogHeader>
        <p className="text-xs text-slate-500">Yeh logo sidebar me sabse upar dikhta hai aur Salary Slip PDF me company ke naam ke upar chhapta hai. Logo na ho to sirf naam. See-through (PNG) logo glass par sabse sundar dikhta hai.</p>
        <div className="flex h-32 items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-3" data-testid="company-logo-preview">
          {logo === undefined ? <Loader2 className="h-5 w-5 animate-spin text-slate-400" />
            : shown ? <img src={shown} alt="Company logo" className="max-h-full max-w-full object-contain" data-testid="company-logo-image" />
              : <span className="text-xs text-slate-400" data-testid="company-logo-none">Abhi koi logo nahi hai</span>}
        </div>
        <input ref={picker} type="file" accept="image/png,image/jpeg,image/webp" onChange={choose} className="hidden" data-testid="company-logo-file" />
        {error && <p role="alert" className="rounded-xl bg-red-50 px-3 py-2 text-sm font-semibold text-red-700" data-testid="company-logo-error">{error}</p>}
        <DialogFooter className="gap-2">
          {logo && !file && <Button variant="outline" disabled={!!busy} onClick={remove} className="text-red-700" data-testid="company-logo-remove">{busy === 'remove' && <Loader2 className="mr-1 h-4 w-4 animate-spin" />}Remove logo</Button>}
          <Button variant="outline" disabled={!!busy} onClick={() => picker.current?.click()} data-testid="company-logo-choose">{logo || file ? 'Choose another' : 'Choose picture'}</Button>
          {file && <Button disabled={!!busy} onClick={save} className="bg-amber-600 hover:bg-amber-700" data-testid="company-logo-save">{busy === 'save' && <Loader2 className="mr-1 h-4 w-4 animate-spin" />}Save logo</Button>}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

export const CompanyLogoButton = ({ className = '' }) => {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  if (!user || user.ca_only || !(user.is_owner || user.is_super_admin)) return null;
  return (
    <>
      <Button type="button" variant="outline" onClick={() => setOpen(true)} className={`gap-1.5 text-xs ${className}`} data-testid="company-logo-open"><ImagePlus className="h-4 w-4" />Company logo</Button>
      {open && <LogoDialog onClose={() => setOpen(false)} />}
    </>
  );
};
