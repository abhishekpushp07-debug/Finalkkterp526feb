import React, { useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '../ui/dialog';
import { Button } from '../ui/button';
import { Input } from '../ui/input';

export const NameDialog = ({ open, title, hint, initial = '', busy, onSave, onClose }) => {
  const [name, setName] = useState(initial);
  useEffect(() => { if (open) setName(initial); }, [open, initial]);
  const ready = name.trim() && !busy;
  return (
    <Dialog open={open} onOpenChange={v => !v && onClose()}>
      <DialogContent className="max-w-md" data-testid="drive-name-dialog">
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>{hint}</DialogDescription>
        </DialogHeader>
        <Input autoFocus value={name} maxLength={80} placeholder="Naam likhiye" data-testid="drive-name-input"
          onChange={e => setName(e.target.value)} onKeyDown={e => { if (e.key === 'Enter' && ready) onSave(name.trim()); }} />
        <DialogFooter>
          <Button variant="outline" onClick={onClose} data-testid="drive-name-cancel">Rehne dijiye</Button>
          <Button onClick={() => onSave(name.trim())} disabled={!ready} data-testid="drive-name-save" className="bg-teal-700 text-white hover:bg-teal-800">
            {busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Save
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

export const RemoveDialog = ({ target, busy, onConfirm, onClose }) => (
  <Dialog open={Boolean(target)} onOpenChange={v => !v && onClose()}>
    <DialogContent className="max-w-md" data-testid="drive-remove-dialog">
      <DialogHeader>
        <DialogTitle>{target?.kind === 'folder' ? 'Folder hatana hai?' : 'File hatani hai?'}</DialogTitle>
        <DialogDescription>
          <b className="text-slate-900">{target?.name}</b> Drive se hat jayegi. Kisne hatayi aur kab, yeh History me hamesha likha rahega.
        </DialogDescription>
      </DialogHeader>
      <DialogFooter>
        <Button variant="outline" onClick={onClose} data-testid="drive-remove-cancel">Rehne dijiye</Button>
        <Button onClick={onConfirm} disabled={busy} data-testid="drive-remove-confirm" className="bg-red-600 text-white hover:bg-red-700">
          {busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}Haan, hata dijiye
        </Button>
      </DialogFooter>
    </DialogContent>
  </Dialog>
);
