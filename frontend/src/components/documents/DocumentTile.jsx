import React, { useEffect, useRef, useState } from 'react';
import { FileText, ImageOff, Loader2, Lock, Trash2 } from 'lucide-react';
import { documentUrl } from '../../services/documentPipeline';

const useVisible = () => {
  const ref = useRef(null);
  const [visible, setVisible] = useState(false);
  useEffect(() => {
    if (!ref.current || !window.IntersectionObserver) { setVisible(true); return undefined; }
    const observer = new IntersectionObserver(([entry]) => { if (entry.isIntersecting) { setVisible(true); observer.disconnect(); } }, { rootMargin: '200px' });
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);
  return [ref, visible];
};

const when = iso => (iso ? new Date(iso).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) : '');
const sizeOf = bytes => (bytes >= 1048576 ? `${(bytes / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round((bytes || 0) / 1024))} KB`);

// A photo deleted with its inactive site: a quiet note, never a broken picture.
export const GoneNote = ({ file, testId, dark = false }) => (
  <div className={`flex h-full w-full flex-col justify-between gap-2 p-2.5 text-left ${dark ? 'text-slate-200' : 'text-slate-600'}`} data-testid={testId}>
    <ImageOff className={`h-5 w-5 ${dark ? 'text-slate-400' : 'text-slate-400'}`} />
    <span className="min-w-0">
      <span className="block text-[11px] font-bold leading-snug" data-testid={`${testId}-text`}>{file.gone.text}</span>
      <span className={`mt-1 block truncate text-[10px] ${dark ? 'text-slate-400' : 'text-slate-500'}`}>{file.original_name || file.filename}</span>
      <span className={`block text-[10px] ${dark ? 'text-slate-400' : 'text-slate-400'}`}>{[file.uploaded_at && `Uploaded ${when(file.uploaded_at)}`, file.size && sizeOf(file.size)].filter(Boolean).join(' · ')}</span>
    </span>
  </div>
);

export const DocumentTile = ({ ctx, file, index, canRemove, locked, onOpen, onRemove }) => {
  const [ref, visible] = useVisible();
  const [src, setSrc] = useState(null);
  const [failed, setFailed] = useState(false);
  const photo = file.kind ? file.kind === 'photo' : /\.(jpe?g|png|webp|gif)$/i.test(file.filename || '');
  useEffect(() => {
    if (!visible || !photo || file.gone) return undefined;
    let live = true;
    documentUrl(ctx, file, file.has_thumb ? 'thumb' : 'original').then(u => live && setSrc(u)).catch(() => live && setFailed(true));
    return () => { live = false; };
  }, [visible, photo, ctx, file]);
  if (file.gone) return <div ref={ref} className="aspect-square overflow-hidden rounded-xl border border-slate-200 bg-slate-100" data-testid={`entry-doc-tile-${index}`}><GoneNote file={file} testId={`entry-doc-gone-${index}`} /></div>;
  return (
    <div ref={ref} className="group relative aspect-square overflow-hidden rounded-xl border border-slate-200 bg-slate-100" data-testid={`entry-doc-tile-${index}`}>
      <button type="button" onClick={() => onOpen(index)} className="absolute inset-0 h-full w-full" data-testid={`entry-doc-open-${index}`} aria-label={`Open ${file.original_name || 'file'}`}>
        {photo && src && <img src={src} alt={file.original_name || 'Photo'} className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-105" />}
        {photo && !src && !failed && <span className="flex h-full w-full items-center justify-center"><Loader2 className="h-5 w-5 animate-spin text-slate-400" /></span>}
        {(!photo || failed) && <span className="flex h-full w-full flex-col items-center justify-center gap-1.5 p-2 text-center">
          <FileText className={`h-8 w-8 ${failed ? 'text-slate-300' : 'text-rose-500'}`} />
          <span className="line-clamp-2 break-all text-[10px] font-semibold text-slate-600">{failed ? 'Preview unavailable' : file.original_name}</span>
        </span>}
      </button>
      <span className="pointer-events-none absolute inset-x-0 bottom-0 bg-gradient-to-t from-slate-900/75 to-transparent px-2 pb-1.5 pt-6 text-[10px] font-medium text-white opacity-0 transition-opacity duration-200 group-hover:opacity-100">
        {file.uploaded_by_name || 'Saved'} · {when(file.uploaded_at)}
      </span>
      {canRemove && !file.legacy && <button type="button" onClick={() => onRemove(file)} data-testid={`entry-doc-remove-${index}`} aria-label="Remove photo"
        className="absolute right-1.5 top-1.5 flex h-7 w-7 items-center justify-center rounded-full bg-white/90 text-rose-600 opacity-100 shadow transition-opacity duration-150 hover:bg-white sm:opacity-0 sm:group-hover:opacity-100"><Trash2 className="h-3.5 w-3.5" /></button>}
      {file.archived && <span className={`pointer-events-none absolute top-1.5 ${locked ? 'left-9' : 'left-1.5'} rounded-full bg-indigo-600/90 px-2 py-0.5 text-[10px] font-bold text-white shadow`} data-testid={`entry-doc-archive-${index}`}>Archive</span>}
      {locked && <span className="absolute left-1.5 top-1.5 flex h-6 w-6 items-center justify-center rounded-full bg-white/90 text-slate-600 shadow" title="Checked entry — locked"><Lock className="h-3 w-3" /></span>}
    </div>
  );
};
