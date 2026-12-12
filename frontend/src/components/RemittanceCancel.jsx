import React, { useState } from 'react';
import { Ban } from 'lucide-react';
import { toast } from 'sonner';
import api from '../services/managedAxios';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from './ui/dialog';

const explain = error => typeof error.response?.data?.detail === 'string' ? error.response.data.detail : 'Cancel nahi ho paya';

// Owner rule (Phase 2): an Individual TDS deposit is cancelled with a reason, never deleted; one already with the CA shows on the CA's Sudhaar list.
export const RemittanceCancel = ({ root, remittance, onDone }) => {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const openCancel = () => { setReason(''); setError(''); setOpen(true); };
  const cancelDeposit = async event => {
    event.preventDefault(); if (busy) return;
    setBusy(true); setError('');
    try {
      const { data } = await api.post(`${root}/withholding-remittances/${remittance.id}/cancel`, { reason: reason.trim() });
      toast.success(data.message);
      setOpen(false); onDone();
    } catch (e) { setError(explain(e)); }
    finally { setBusy(false); }
  };
  return <>
    <Button data-testid={`withholding-remittance-cancel-${remittance.id}`} variant="outline" size="sm" className="mt-2 border-red-200 text-red-600 hover:bg-red-50" onClick={openCancel}><Ban className="w-3.5 h-3.5 mr-1" />Cancel</Button>
    <Dialog open={open} onOpenChange={v => !v && !busy && setOpen(false)}><DialogContent data-testid="withholding-remittance-cancel-dialog" style={{ width: 'min(28rem, calc(100vw - 2rem))', transform: 'translate(-50%, -50%)' }}>
      <DialogHeader><DialogTitle>Individual TDS deposit cancel</DialogTitle></DialogHeader>
      <form data-testid="withholding-remittance-cancel-form" onSubmit={cancelDeposit} className="space-y-4">
        <p data-testid="withholding-remittance-cancel-note" className="rounded-md bg-amber-50 p-3 text-sm text-amber-900">Entry history me rahegi, kisi total me nahi. CA ko ja chuki ho to CA ki Sudhaar list me dikhegi.</p>
        <div className="space-y-1"><Label htmlFor="withholding-remittance-cancel-reason">Wajah</Label><Input id="withholding-remittance-cancel-reason" data-testid="withholding-remittance-cancel-reason" required minLength={5} maxLength={500} value={reason} onChange={e => setReason(e.target.value)} /></div>
        {error && <p role="alert" data-testid="withholding-remittance-cancel-error" className="text-sm text-red-700 break-words">{error}</p>}
        <div className="flex justify-end gap-3"><Button type="button" variant="outline" disabled={busy} data-testid="withholding-remittance-cancel-dismiss" onClick={() => setOpen(false)}>Rehne do</Button><Button type="submit" disabled={busy} className="bg-red-600 hover:bg-red-700" data-testid="withholding-remittance-cancel-submit">{busy ? 'Saving…' : 'Cancel karo'}</Button></div>
      </form>
    </DialogContent></Dialog>
  </>;
};
