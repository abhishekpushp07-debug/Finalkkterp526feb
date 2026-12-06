import React, { useEffect, useState } from 'react';
import { DOCS_EVENT } from '../hooks/useEntryDocuments';
import { Heart, X } from 'lucide-react';
import { EntryDocuments } from './documents/EntryDocuments';
import { PHOTO_MODULES } from '../services/documentPipeline';
import { FullscreenToggle } from './ui/fullscreen-toggle';

const MODULE_OF = { bill: 'bills', challan: 'challans', payment: 'payments', roznamcha_expense: 'roznamcha_expenses', expense: 'expenses' };
const moduleOf = type => MODULE_OF[type] || (PHOTO_MODULES.includes(type) ? type : null);

/** Blue heart with photo count; tap opens the entry's photos. */
export const AttachmentHeartBadge = ({ entityType, entityId, count, size = 'sm', onChange, title }) => {
  const [open, setOpen] = useState(false);
  const [shown, setShown] = useState(count);
  useEffect(() => setShown(count), [count]);
  useEffect(() => {
    const sync = e => { if (e.detail.module === moduleOf(entityType) && e.detail.entityId === entityId) setShown(e.detail.count); };
    window.addEventListener(DOCS_EVENT, sync);
    return () => window.removeEventListener(DOCS_EVENT, sync);
  }, [entityType, entityId]);
  if (!entityId) return null;
  const iconSize = size === 'sm' ? 'w-4 h-4' : 'w-5 h-5';
  return (
    <>
      <button type="button" onClick={e => { e.stopPropagation(); setOpen(true); }}
        className="relative inline-flex shrink-0 items-center justify-center rounded-lg transition-all hover:scale-110"
        style={{ width: size === 'sm' ? 32 : 36, height: size === 'sm' ? 32 : 36, background: 'rgba(37,99,235,0.10)' }}
        data-testid={`heart-badge-${entityType}-${entityId}`} title="Photos & documents">
        <Heart className={iconSize} style={{ color: '#2563eb', fill: shown > 0 ? '#2563eb' : 'none' }} />
        {shown > 0 && (
          <span className="absolute -top-1 -right-1 flex items-center justify-center rounded-full font-bold text-white"
            style={{ width: 16, height: 16, fontSize: 9, background: '#2563eb', boxShadow: '0 1px 3px rgba(37,99,235,0.4)' }}
            data-testid={`heart-count-${entityType}-${entityId}`}>{shown > 9 ? '9+' : shown}</span>
        )}
      </button>
      {open && <AttachmentViewer entityType={entityType} entityId={entityId} title={title} onClose={() => setOpen(false)} onChange={onChange} />}
    </>
  );
};

const AttachmentViewer = ({ entityType, entityId, title, onClose, onChange }) => {
  const module = moduleOf(entityType);
  return (
    <div className="fixed inset-0 z-[10040] flex items-center justify-center bg-slate-900/60 backdrop-blur-sm" onClick={e => { e.stopPropagation(); onClose(); }}
      data-testid={`attachment-viewer-${entityType}-${entityId}`}>
      <div data-fs-panel="" className="mx-4 flex max-h-[85vh] w-full max-w-xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl" onClick={e => e.stopPropagation()} role="dialog" aria-modal="true">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3">
          <p className="text-sm font-bold capitalize text-slate-800">{title || `${(entityType || '').replace(/_v2$/, '').replace(/_/g, ' ')} photos`}</p>
          <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexShrink: 0 }}><FullscreenToggle tone="dark" testId="attachment-viewer-fullscreen-1" /><button type="button" onClick={onClose} className="flex h-8 w-8 items-center justify-center rounded-full hover:bg-slate-100" data-testid="close-viewer" aria-label="Close"><X className="h-4 w-4 text-slate-500" /></button></div>
        </div>
        <div className="overflow-y-auto p-5">
          {module ? <EntryDocuments module={module} entityId={entityId} compact title="Photos & documents" onChange={onChange} />
            : <p className="py-10 text-center text-sm text-slate-400" data-testid="attachment-viewer-unsupported">Photos are not kept for this kind of entry.</p>}
        </div>
      </div>
    </div>
  );
};

export default AttachmentViewer;
