import React, { useMemo, useRef, useState } from 'react';
import { Camera, CameraOff, Clock3, CloudOff, FileText, ImagePlus, Lock, Paperclip, ShieldCheck, UploadCloud } from 'lucide-react';
import { useEntryDocuments } from '../../hooks/useEntryDocuments';
import { ACCEPT, PDF_ACCEPT } from '../../services/documentPipeline';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '../ui/alert-dialog';
import { DocumentTile } from './DocumentTile';
import { UploadQueue } from './UploadQueue';
import { DocumentLightbox } from './DocumentLightbox';

const Picker = ({ id, capture, multiple, onFiles, children, testId, primary, accept = ACCEPT }) => {
  const ref = useRef(null);
  return (
    <>
      <input ref={ref} id={id} type="file" accept={capture ? 'image/*' : accept} capture={capture ? 'environment' : undefined} multiple={multiple}
        className="hidden" data-testid={`${testId}-input`} onChange={e => { onFiles(e.target.files); e.target.value = ''; }} />
      <button type="button" onClick={() => ref.current?.click()} data-testid={testId}
        className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-xs font-bold transition-colors duration-150 ${primary ? 'bg-gradient-to-r from-teal-600 to-cyan-600 text-white shadow-[0_6px_16px_rgba(13,148,136,0.28)] hover:from-teal-700 hover:to-cyan-700' : 'border border-slate-200 bg-white text-slate-700 hover:border-teal-300 hover:bg-teal-50'}`}>
        {children}
      </button>
    </>
  );
};

const Header = ({ data, compact, title }) => (
  <div className="flex min-w-0 items-center gap-2.5">
    {!compact && <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-teal-50"><Paperclip className="h-4 w-4 text-teal-700" /></span>}
    <div className="min-w-0">
      <p className="flex items-center gap-2 text-sm font-extrabold text-slate-900" data-testid="entry-docs-title">
        {title}{data && <span className="rounded-full bg-teal-100 px-2 py-0.5 text-[10px] font-bold text-teal-800" data-testid="entry-docs-count">{data.count}</span>}
      </p>
      {data && <p className="flex items-center gap-1 text-[11px] text-slate-500" data-testid="entry-docs-storage">
        {data.storage.ready ? <><ShieldCheck className="h-3 w-3 text-emerald-600" />Private · fingerprint-checked · {data.storage.label}{data.storage.fallback && <span className="text-amber-700" data-testid="entry-docs-fallback"> · Supabase offline, kept safe here</span>}</> : <><CloudOff className="h-3 w-3 text-amber-600" />{data.storage.message}</>}
      </p>}
    </div>
  </div>
);

export const EntryDocuments = ({ module, entityId, title = 'Photos & documents', compact = false, onChange }) => {
  const { data, error, queue, addFiles, retry, dismiss, remove } = useEntryDocuments(module, entityId, onChange);
  const ctx = useMemo(() => ({ module, entityId }), [module, entityId]);
  const [open, setOpen] = useState(null);
  const [confirm, setConfirm] = useState(null);
  const [dragging, setDragging] = useState(false);
  const files = data?.files || [];
  const canAdd = Boolean(data?.can_add);
  const drop = e => { e.preventDefault(); setDragging(false); if (canAdd) addFiles(e.dataTransfer.files); };
  return (
    <section data-testid="entry-documents" onDragOver={e => { if (canAdd) { e.preventDefault(); setDragging(true); } }} onDragLeave={() => setDragging(false)} onDrop={drop}
      className={`relative space-y-4 rounded-2xl border bg-white transition-colors duration-150 ${compact ? 'border-transparent p-0' : 'border-slate-200/90 p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04),0_8px_24px_rgba(15,23,42,0.05)]'} ${dragging ? 'border-teal-400 bg-teal-50/40' : ''}`}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Header data={data} compact={compact} title={title} />
        {canAdd && <div className="flex flex-wrap gap-2">
          <Picker id={`${module}-${entityId}-camera`} capture onFiles={addFiles} testId="entry-docs-camera-btn" primary><Camera className="h-3.5 w-3.5" />Take photo</Picker>
          <Picker id={`${module}-${entityId}-files`} multiple onFiles={addFiles} testId="entry-docs-upload-btn"><ImagePlus className="h-3.5 w-3.5" />Add files</Picker>
          <Picker id={`${module}-${entityId}-pdf`} accept={PDF_ACCEPT} multiple onFiles={addFiles} testId="entry-docs-pdf-btn"><FileText className="h-3.5 w-3.5" />Add PDF</Picker>
        </div>}
      </div>
      {error && <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800" data-testid="entry-docs-error">{error}</p>}
      {data?.lock_note && <p className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-500" data-testid="entry-docs-lock-note"><Lock className="h-3 w-3" />{data.lock_note}</p>}
      {data?.site_note && <p className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-600" data-testid="entry-docs-site-note"><CameraOff className="h-3.5 w-3.5 shrink-0" />{data.site_note}</p>}
      {data?.purge_due && files.some(f => !f.gone) && <p className="inline-flex items-center gap-1.5 rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-bold text-amber-900" data-testid="entry-docs-purge-due">
        <Clock3 className="h-3.5 w-3.5" />Hatengi: {new Date(data.purge_due).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })} · site inactive</p>}
      <UploadQueue queue={queue} onRetry={retry} onDismiss={dismiss} />
      {data && !files.length && !queue.length && (
        <label htmlFor={canAdd ? `${module}-${entityId}-files` : undefined} data-testid="entry-docs-empty"
          className={`flex flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-slate-200 px-4 py-8 text-center ${canAdd ? 'cursor-pointer hover:border-teal-300 hover:bg-teal-50/30' : ''}`}>
          <UploadCloud className="h-8 w-8 text-slate-300" />
          <span className="text-sm font-semibold text-slate-600">{canAdd ? 'Add the bill / challan photo here' : 'No photos yet'}</span>
          {canAdd && <span className="text-xs text-slate-400">Take a photo, choose files, or drop them here · JPG, PNG, PDF up to {data.storage.max_mb} MB</span>}
        </label>
      )}
      {files.length > 0 && <div className={`grid gap-2.5 ${compact ? 'grid-cols-3' : 'grid-cols-3 sm:grid-cols-4 lg:grid-cols-6'}`} data-testid="entry-docs-grid">
        {files.map((file, i) => <DocumentTile key={file.id || file.filename} ctx={ctx} file={file} index={i} canRemove={data.can_remove} locked={data.locked} onOpen={setOpen} onRemove={setConfirm} />)}
      </div>}
      {open !== null && files[open] && <DocumentLightbox ctx={ctx} files={files} index={open} onIndex={setOpen} onClose={() => setOpen(null)} />}
      <AlertDialog open={!!confirm} onOpenChange={v => !v && setConfirm(null)}>
        <AlertDialogContent data-testid="entry-docs-remove-dialog">
          <AlertDialogHeader>
            <AlertDialogTitle>Remove this photo?</AlertDialogTitle>
            <AlertDialogDescription>{confirm?.original_name} will be taken off this entry. Backups keep entries only, not photos.</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel data-testid="entry-docs-remove-cancel">Keep</AlertDialogCancel>
            <AlertDialogAction data-testid="entry-docs-remove-confirm" className="bg-rose-600 hover:bg-rose-700" onClick={() => { remove(confirm); setConfirm(null); }}>Remove</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </section>
  );
};

export default EntryDocuments;
