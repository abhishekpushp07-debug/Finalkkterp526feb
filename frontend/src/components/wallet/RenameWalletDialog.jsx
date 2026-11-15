import React, { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../ui/dialog';
import { walletApi, errorText } from './factoryCashApi';

export const RenameWalletDialog = ({ wallet, onClose, onSaved }) => {
  const [name, setName] = useState('');
  const [saving, setSaving] = useState(false);
  useEffect(() => { setName(wallet?.name || ''); }, [wallet]);

  const save = async () => {
    if (!name.trim()) { toast.error('Wallet name is required'); return; }
    setSaving(true);
    try {
      await walletApi.put(`/api/roznamcha/wallets/${wallet.id}`, {
        wallet_type: wallet.wallet_type, owner_id: wallet.owner_id, name: name.trim(), opening_balance: wallet.opening_balance,
      });
      toast.success('Wallet renamed');
      onSaved();
    } catch (err) { toast.error(errorText(err, 'Could not rename wallet')); }
    finally { setSaving(false); }
  };

  return (
    <Dialog open={!!wallet} onOpenChange={o => !o && onClose()}>
      <DialogContent className="max-w-md" data-testid="rename-wallet-dialog">
        <DialogHeader><DialogTitle>Rename wallet</DialogTitle></DialogHeader>
        <Input value={name} onChange={e => setName(e.target.value)} data-testid="rename-wallet-input" />
        <p className="text-xs text-slate-500">Only the name changes. Opening cash and owner stay as recorded.</p>
        <DialogFooter>
          <Button variant="outline" onClick={onClose} data-testid="rename-wallet-cancel">Cancel</Button>
          <Button onClick={save} data-access-permission="finance.roznamcha.edit" disabled={saving} className="bg-indigo-600 hover:bg-indigo-700" data-testid="rename-wallet-save">Save</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};
