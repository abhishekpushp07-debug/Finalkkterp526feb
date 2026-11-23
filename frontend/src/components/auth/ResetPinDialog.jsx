import React, { useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import api from '../../services/managedAxios';
import { Button } from '../ui/button';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '../ui/dialog';
import { PinField } from './PinField';

// Owner only: clear an employee's sign-in PIN. The owner proves it is them with the owner's own PIN.
export const ResetPinDialog = ({ person, onClose, onDone }) => {
  const [ownerPin, setOwnerPin] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => { setOwnerPin(''); setError(''); }, [person]);

  const submit = async e => {
    e.preventDefault();
    if (busy) return;
    if (ownerPin.length !== 4) { setError('Enter your own 4-digit PIN'); return; }
    setBusy(true);
    try {
      const res = await api.post('/api/auth/pin/reset', { user_id: person.id, owner_pin: ownerPin });
      toast.success(res.data.message);
      onDone();
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'PIN could not be reset. Try again.');
      setOwnerPin('');
    } finally { setBusy(false); }
  };

  return (
    <Dialog open={!!person} onOpenChange={open => !open && !busy && onClose()}>
      <DialogContent className="max-w-md" data-testid="reset-pin-dialog">
        <DialogHeader>
          <DialogTitle>Reset PIN: {person?.name}</DialogTitle>
          <DialogDescription>
            Their current PIN stops working and they are signed out everywhere. At the next sign-in they create a new PIN. Nobody sees the old or the new PIN.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} data-testid="reset-pin-form">
          <PinField label="Your own (Owner) PIN, to confirm" value={ownerPin} onChange={setOwnerPin} testId="reset-pin-owner-pin" autoFocus />
          {error && <p role="alert" className="mb-3 text-sm text-red-700" data-testid="reset-pin-error">{error}</p>}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose} disabled={busy} data-testid="reset-pin-cancel">Cancel</Button>
            <Button type="submit" disabled={busy} className="bg-rose-600 hover:bg-rose-700" data-testid="reset-pin-confirm">
              {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Reset PIN'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};
