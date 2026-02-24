import React, { useState, useEffect, useCallback } from 'react';
import { Heart, X, Download, Loader2, FileText, Image as ImageIcon } from 'lucide-react';
import { attachmentAPI } from '../services/api';
import { Button } from './ui/button';

/**
 * AttachmentHeartBadge — Blue heart icon with optional count badge.
 * Click opens AttachmentViewer modal.
 */
export const AttachmentHeartBadge = ({ entityType, entityId, count, size = 'sm' }) => {
  const [open, setOpen] = useState(false);

  if (!entityId) return null;

  const iconSize = size === 'sm' ? 'w-4 h-4' : 'w-5 h-5';

  return (
    <>
      <button
        type="button"
        onClick={(e) => { e.stopPropagation(); setOpen(true); }}
        className="relative inline-flex items-center justify-center rounded-lg transition-all hover:scale-110"
        style={{
          width: size === 'sm' ? 32 : 36,
          height: size === 'sm' ? 32 : 36,
          background: 'rgba(37,99,235,0.10)',
        }}
        data-testid={`heart-badge-${entityType}-${entityId}`}
        title="View attachments"
      >
        <Heart className={iconSize} style={{ color: '#2563eb', fill: count > 0 ? '#2563eb' : 'none' }} />
        {count > 0 && (
          <span
            className="absolute -top-1 -right-1 flex items-center justify-center text-white font-bold rounded-full"
            style={{
              width: 16, height: 16, fontSize: 9,
              background: '#2563eb',
              boxShadow: '0 1px 3px rgba(37,99,235,0.4)',
            }}
            data-testid={`heart-count-${entityType}-${entityId}`}
          >
            {count > 9 ? '9+' : count}
          </span>
        )}
      </button>

      {open && (
        <AttachmentViewer
          entityType={entityType}
          entityId={entityId}
          onClose={() => setOpen(false)}
        />
      )}
    </>
  );
};

/**
 * AttachmentViewer modal — fetches and displays attachments for an entity.
 */
const AttachmentViewer = ({ entityType, entityId, onClose }) => {
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedImg, setSelectedImg] = useState(null);

  const API = process.env.REACT_APP_BACKEND_URL;

  const fetchAttachments = useCallback(async () => {
    setLoading(true);
    try {
      // Attachments are stored on the entity document itself
      // Use existing detail endpoints to get them
      const moduleMap = { bill: 'bills', challan: 'challans', payment: 'payments' };
      const mod = moduleMap[entityType] || entityType;
      const res = await axios.get(`${API}/api/${mod}/${entityId}`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      });
      const entity = res.data?.[entityType] || res.data?.bill || res.data?.challan || res.data?.payment || res.data || {};
      setFiles(entity.attachments || []);
    } catch {
      setFiles([]);
    } finally {
      setLoading(false);
    }
  }, [entityType, entityId, API]);

  useEffect(() => { fetchAttachments(); }, [fetchAttachments]);

  const isImage = (name) => /\.(jpg|jpeg|png|gif|webp)$/i.test(name);
  const getUrl = (filename) => `${API}/api/uploads/${entityId}/${filename}`;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center"
      style={{ background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(4px)' }}
      onClick={onClose}
      data-testid={`attachment-viewer-${entityType}-${entityId}`}
    >
      <div
        className="bg-white rounded-2xl shadow-2xl w-full max-w-lg mx-4 overflow-hidden"
        onClick={(e) => e.stopPropagation()}
        style={{ maxHeight: '80vh' }}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-100">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl flex items-center justify-center"
              style={{ background: 'rgba(37,99,235,0.10)' }}>
              <Heart className="w-5 h-5" style={{ color: '#2563eb', fill: '#2563eb' }} />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-800 capitalize">{entityType} Attachments</h3>
              <p className="text-xs text-slate-400">{files.length} file{files.length !== 1 ? 's' : ''}</p>
            </div>
          </div>
          <button onClick={onClose} className="w-8 h-8 rounded-full flex items-center justify-center hover:bg-slate-100 transition-colors" data-testid="close-viewer">
            <X className="w-4 h-4 text-slate-500" />
          </button>
        </div>

        {/* Content */}
        <div className="p-5 overflow-y-auto" style={{ maxHeight: 'calc(80vh - 72px)' }}>
          {loading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
            </div>
          ) : files.length === 0 ? (
            <div className="text-center py-12">
              <Heart className="w-12 h-12 text-slate-200 mx-auto mb-3" />
              <p className="text-sm text-slate-400">No attachments yet</p>
            </div>
          ) : (
            <div className="grid grid-cols-3 gap-3">
              {files.map((f, i) => {
                const name = typeof f === 'string' ? f : (f.filename || f.name || '');
                const url = getUrl(name);
                return (
                  <div key={i} className="relative aspect-square rounded-xl overflow-hidden bg-slate-50 border border-slate-100 cursor-pointer group hover:ring-2 hover:ring-blue-300 transition-all"
                    onClick={() => isImage(name) ? setSelectedImg(url) : window.open(url, '_blank')}
                    data-testid={`attachment-${i}`}
                  >
                    {isImage(name) ? (
                      <img src={url} alt={name} className="w-full h-full object-cover" loading="lazy" />
                    ) : (
                      <div className="w-full h-full flex flex-col items-center justify-center p-2">
                        <FileText className="w-8 h-8 text-slate-300 mb-1" />
                        <span className="text-xs text-slate-400 text-center truncate w-full">{name}</span>
                      </div>
                    )}
                    <div className="absolute inset-0 bg-black/0 group-hover:bg-black/20 transition-all flex items-center justify-center">
                      <Download className="w-5 h-5 text-white opacity-0 group-hover:opacity-100 transition-opacity" />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Full Image Overlay */}
      {selectedImg && (
        <div
          className="fixed inset-0 z-[60] flex items-center justify-center bg-black/90"
          onClick={() => setSelectedImg(null)}
        >
          <img src={selectedImg} alt="Full" className="max-w-[90vw] max-h-[90vh] object-contain rounded-lg" />
          <button className="absolute top-4 right-4 w-10 h-10 bg-white/20 rounded-full flex items-center justify-center hover:bg-white/40"
            onClick={() => setSelectedImg(null)}>
            <X className="w-5 h-5 text-white" />
          </button>
        </div>
      )}
    </div>
  );
};

export default AttachmentViewer;
