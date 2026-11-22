import React, { useEffect, useState } from 'react';
import { documentUrl } from '../../services/documentPipeline';
import { DRIVE_CTX } from '../../services/driveApi';
import { kindOf } from './driveFormat';

// Photo files show their small preview; every other file shows its type icon.
export const DriveThumb = ({ file, iconClass = 'h-10 w-10' }) => {
  const [src, setSrc] = useState(null);
  const kind = kindOf(file);
  useEffect(() => {
    setSrc(null);
    if (file.kind !== 'photo') return undefined;
    let live = true;
    documentUrl(DRIVE_CTX, file, file.has_thumb ? 'thumb' : 'original').then(u => live && setSrc(u)).catch(() => {});
    return () => { live = false; };
  }, [file.id, file.kind, file.has_thumb]); // eslint-disable-line react-hooks/exhaustive-deps
  if (src) return <img src={src} alt={file.name || 'Photo'} className="h-full w-full object-cover" />;
  return <span className={`flex h-full w-full items-center justify-center ${kind.tone}`}><kind.icon className={iconClass} /></span>;
};
