import React, { useCallback, useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import { ChevronLeft, ChevronRight, Download, Loader2, RotateCw, X, ZoomIn, ZoomOut } from 'lucide-react';
import { toast } from 'sonner';
import { documentUrl, downloadDocument } from '../../services/documentPipeline';
import { downloadPrivateFile } from '../../services/privateFiles';
import { GoneNote } from './DocumentTile';

const isPhoto = f => (f.kind ? f.kind === 'photo' : /\.(jpe?g|png|webp|gif)$/i.test(f.filename || ''));
const when = iso => (iso ? new Date(iso).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata', day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: true }) : '');

// Rotation is baked into a new local image so zoom and scroll always see the whole picture.
const rotated = (url, turn) => new Promise((resolve, reject) => {
  const img = new window.Image();
  img.onload = () => {
    const side = turn % 180 !== 0;
    const canvas = document.createElement('canvas');
    canvas.width = side ? img.naturalHeight : img.naturalWidth;
    canvas.height = side ? img.naturalWidth : img.naturalHeight;
    const ctx = canvas.getContext('2d');
    ctx.translate(canvas.width / 2, canvas.height / 2);
    ctx.rotate((turn * Math.PI) / 180);
    ctx.drawImage(img, -img.naturalWidth / 2, -img.naturalHeight / 2);
    canvas.toBlob(blob => (blob ? resolve(URL.createObjectURL(blob)) : reject(new Error('rotate'))), 'image/jpeg', 0.92);
  };
  img.onerror = reject;
  img.src = url;
});

const Tool = ({ label, onClick, children, testId }) => (
  <button type="button" onClick={onClick} aria-label={label} title={label} data-testid={testId}
    className="flex h-10 w-10 items-center justify-center rounded-full bg-white/10 text-white transition-colors hover:bg-white/25">{children}</button>
);

export const DocumentLightbox = ({ ctx, files, index, onIndex, onClose }) => {
  const file = files[index];
  const [src, setSrc] = useState(null);
  const [zoom, setZoom] = useState(false);
  const [turn, setTurn] = useState(0);
  const [view, setView] = useState(null);
  const move = useCallback(step => onIndex((index + step + files.length) % files.length), [index, files.length, onIndex]);
  useEffect(() => {
    setSrc(null); setZoom(false); setTurn(0);
    if (file.gone) return undefined;
    let live = true;
    documentUrl(ctx, file, 'original').then(u => live && setSrc(u)).catch(() => live && toast.error('File could not be opened'));
    return () => { live = false; };
  }, [ctx, file]);
  useEffect(() => {
    if (!src || !turn) { setView(src); return undefined; }
    let live = true;
    let made = null;
    rotated(src, turn).then(u => { made = u; if (live) setView(u); else URL.revokeObjectURL(u); }).catch(() => live && setView(src));
    return () => { live = false; if (made) URL.revokeObjectURL(made); };
  }, [src, turn]);
  useEffect(() => {
    const key = e => { if (e.key === 'Escape') onClose(); if (e.key === 'ArrowRight') move(1); if (e.key === 'ArrowLeft') move(-1); };
    window.addEventListener('keydown', key);
    return () => window.removeEventListener('keydown', key);
  }, [move, onClose]);
  const save = () => (file.legacy ? downloadPrivateFile(file) : downloadDocument(ctx, file).catch(() => toast.error('Download failed')));
  const photo = isPhoto(file) && !file.gone;
  return createPortal(
    <div className="fixed inset-0 z-[10050] flex flex-col bg-slate-950" data-testid="document-lightbox" data-keep-dialog="" style={{ pointerEvents: 'auto' }} role="dialog" aria-modal="true">
      <div className="flex items-center justify-between gap-3 px-4 py-3 text-white">
        <div className="min-w-0">
          <p className="flex min-w-0 items-center gap-2 text-sm font-bold"><span className="truncate" data-testid="lightbox-file-name">{file.original_name || file.filename}</span>
            {file.archived && !file.gone && <span className="shrink-0 rounded-full bg-indigo-500 px-2 py-0.5 text-[10px] font-bold text-white" data-testid="lightbox-archive-chip">Archive</span>}</p>
          <p className="truncate text-[11px] text-slate-300">{index + 1} / {files.length}{file.uploaded_by_name ? ` · ${file.uploaded_by_name}` : ''}{file.uploaded_at ? ` · ${when(file.uploaded_at)}` : ''}</p>
        </div>
        <div className="flex shrink-0 items-center gap-1.5">
          {photo && <Tool label={zoom ? 'Fit to screen' : 'Zoom in'} onClick={() => setZoom(z => !z)} testId="lightbox-zoom-btn">{zoom ? <ZoomOut className="h-5 w-5" /> : <ZoomIn className="h-5 w-5" />}</Tool>}
          {photo && <Tool label="Rotate" onClick={() => setTurn(t => (t + 90) % 360)} testId="lightbox-rotate-btn"><RotateCw className="h-5 w-5" /></Tool>}
          {!file.gone && <Tool label="Download original" onClick={save} testId="lightbox-download-btn"><Download className="h-5 w-5" /></Tool>}
          <Tool label="Close" onClick={onClose} testId="lightbox-close-btn"><X className="h-5 w-5" /></Tool>
        </div>
      </div>
      <div className="relative flex min-h-0 flex-1">
      <div className={`min-h-0 flex-1 px-2 pb-4 ${zoom ? 'overflow-auto' : 'flex items-center justify-center overflow-hidden'}`} data-testid="lightbox-stage">
        {file.gone && <div className="h-56 w-72 max-w-full rounded-2xl border border-white/15 bg-white/5"><GoneNote file={file} testId="lightbox-gone" dark /></div>}
        {!src && !file.gone && <div className="flex h-full flex-col items-center justify-center gap-3"><Loader2 className="h-8 w-8 animate-spin text-white/70" />
          {file.archived && <p className="text-sm font-semibold text-white/80" data-testid="lightbox-archive-loading">Archive se la rahe hain…</p>}</div>}
        {view && photo && <img src={view} alt={file.original_name || 'Photo'} onClick={() => setZoom(z => !z)} data-testid="lightbox-image"
          className={`select-none ${zoom ? 'block max-w-none cursor-zoom-out' : 'max-h-full max-w-full cursor-zoom-in object-contain'}`}
          style={zoom ? { width: '200%' } : undefined} />}
        {src && !photo && !file.gone && <iframe src={src} title={file.original_name || 'Document'} className="h-full w-full max-w-4xl rounded-lg bg-white" data-testid="lightbox-pdf" />}
      </div>
        {files.length > 1 && <>
          <button type="button" onClick={() => move(-1)} aria-label="Previous" data-testid="lightbox-prev-btn" className="absolute left-3 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-full bg-white/15 text-white hover:bg-white/30"><ChevronLeft className="h-6 w-6" /></button>
          <button type="button" onClick={() => move(1)} aria-label="Next" data-testid="lightbox-next-btn" className="absolute right-3 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-full bg-white/15 text-white hover:bg-white/30"><ChevronRight className="h-6 w-6" /></button>
        </>}
      </div>
    </div>,
    document.body,
  );
};
