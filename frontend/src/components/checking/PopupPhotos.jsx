// The checking window's photos: the entry's own, plus a wallet-spend payment's receipts saved on its wallet spend.
import React from 'react';
import { EntryDocuments } from '../documents/EntryDocuments';
import { PHOTO_MODULES } from '../../services/documentPipeline';

export const PopupPhotos = ({ entry, detail }) => {
  const spendId = entry._module === 'payments' && detail?.source_wallet_expense_id;
  return (
    <>
      {PHOTO_MODULES.includes(entry._module) && <div data-testid="popup-entry-photos"><EntryDocuments module={entry._module} entityId={entry.id} compact title="Photos" /></div>}
      {spendId && <div data-testid="popup-wallet-spend-photos"><EntryDocuments module="roznamcha_expenses" entityId={spendId} compact title="Wallet spend photos" /></div>}
    </>
  );
};
