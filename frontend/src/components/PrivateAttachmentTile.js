import React, { useEffect, useState } from 'react';
import { FileText, Loader2 } from 'lucide-react';
import { downloadPrivateFile, getPrivateBlob } from '../services/privateFiles';

export const PrivateAttachmentTile = ({ attachment, onPreview }) => {
  const [url, setUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const name = attachment.original_name || attachment.filename;
  const isImage = /\.(jpg|jpeg|png|gif|webp)$/i.test(name);
  useEffect(() => {
    if (!isImage) return undefined;
    let disposed = false;
    let blobUrl;
    setLoading(true);
    getPrivateBlob(attachment).then(blob => {
      blobUrl = URL.createObjectURL(blob);
      if (disposed) URL.revokeObjectURL(blobUrl);
      else setUrl(blobUrl);
    }).catch(() => { if (!disposed) setUrl(null); })
      .finally(() => { if (!disposed) setLoading(false); });
    return () => { disposed = true; if (blobUrl) URL.revokeObjectURL(blobUrl); };
  }, [attachment.path, isImage]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <button type="button" data-testid={`private-attachment-${attachment.filename}`}
      onClick={() => url ? onPreview(url) : downloadPrivateFile(attachment)}
      title={name} className="relative aspect-square min-w-0 overflow-hidden rounded-lg border border-slate-200 bg-slate-50 hover:ring-2 hover:ring-blue-300 transition-shadow">
      {loading ? <Loader2 className="mx-auto animate-spin" /> : url ? <img src={url} alt={name} className="w-full h-full object-contain" /> : <FileText className="mx-auto text-blue-500" />}
      <span className="absolute inset-x-0 bottom-0 truncate bg-white/95 p-1 text-xs">{name}</span>
    </button>
  );
};