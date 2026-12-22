// Roznamcha photo of a wallet-to-wallet transfer: picked before saving, then kept on both sides (sender and receiver wallet) so payments match.
import React from 'react';
import PreSubmitAttachments, { uploadQueuedFiles } from '../PreSubmitAttachments';
import { EntryDocuments } from '../documents/EntryDocuments';

export const saveTransferPhotos = async (ids, files) => {
  if (!files.length || !ids?.length) return null;
  const sent = await Promise.all(ids.map(id => uploadQueuedFiles('roznamcha_entries', id, files)));
  return sent.reduce((all, s) => ({ success: all.success + s.success, failed: all.failed + s.failed }), { success: 0, failed: 0 });
};

export const TransferPhotos = ({ editing, files, setFiles }) => (editing?.entry_ids?.length
  ? <div data-testid="transfer-photos"><EntryDocuments module="roznamcha_entries" entityId={editing.entry_ids[0]} compact title="Roznamcha photo" /></div>
  : <div data-testid="transfer-photos"><PreSubmitAttachments files={files} setFiles={setFiles} compact /></div>);
