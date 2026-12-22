// A wallet ledger line's receipts: a small photo count that opens them (and, where allowed, lets you add more) right here.
import React, { useState } from 'react';
import { Camera } from 'lucide-react';
import { Dialog, DialogContent, DialogTitle } from '../ui/dialog';
import { EntryDocuments } from '../documents/EntryDocuments';

export const LedgerPhotos = ({ photos, entryNo, testId }) => {
  const [open, setOpen] = useState(false);
  if (!photos?.count) return null;
  return <>
    <button type="button" onClick={() => setOpen(true)} title="Photos dekhiye" data-testid={testId}
      className="ml-1.5 inline-flex items-center gap-0.5 rounded bg-teal-50 px-1 py-0.5 align-middle text-[10px] font-bold text-teal-700 transition-colors hover:bg-teal-100">
      <Camera size={11} aria-hidden="true" />{photos.count}</button>
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogContent className="max-w-lg" data-testid={`${testId}-dialog`}>
        <DialogTitle className="text-base">Photos · {entryNo}</DialogTitle>
        {open && <EntryDocuments module={photos.module} entityId={photos.id} compact title="Photos" />}
      </DialogContent>
    </Dialog>
  </>;
};
