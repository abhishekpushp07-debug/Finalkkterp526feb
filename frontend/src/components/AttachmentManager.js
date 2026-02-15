import React, { useState, useRef } from 'react';
import { attachmentAPI } from '../services/api';
import { Paperclip, Upload, X, FileText, Image, File, Loader2 } from 'lucide-react';
import { Button } from './ui/button';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const getFileIcon = (name) => {
  const ext = (name || '').split('.').pop().toLowerCase();
  if (['jpg', 'jpeg', 'png', 'gif', 'webp'].includes(ext)) return Image;
  if (['pdf', 'doc', 'docx', 'xls', 'xlsx'].includes(ext)) return FileText;
  return File;
};

const formatSize = (bytes) => {
  if (!bytes) return '';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1048576) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1048576).toFixed(1)} MB`;
};

const AttachmentManager = ({ module, entityId, attachments = [], onUpdate }) => {
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef(null);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 10 * 1024 * 1024) { toast.error('File too large (max 10MB)'); return; }
    setUploading(true);
    try {
      await attachmentAPI.addAttachment(module, entityId, file);
      toast.success('File attached');
      if (onUpdate) onUpdate();
    } catch (err) { toast.error('Upload failed'); }
    finally { setUploading(false); if (fileRef.current) fileRef.current.value = ''; }
  };

  const handleRemove = async (filename) => {
    try {
      await attachmentAPI.removeAttachment(module, entityId, filename);
      toast.success('Attachment removed');
      if (onUpdate) onUpdate();
    } catch { toast.error('Failed to remove'); }
  };

  return (
    <div className="glass-card p-6">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Paperclip className="w-5 h-5 text-slate-600" />
          <h3 className="text-lg font-semibold text-slate-800">Attachments</h3>
          {attachments.length > 0 && <span className="text-sm text-slate-500">({attachments.length})</span>}
        </div>
        <div>
          <input ref={fileRef} type="file" className="hidden" onChange={handleUpload} data-testid="attachment-input" />
          <Button variant="outline" size="sm" onClick={() => fileRef.current?.click()} disabled={uploading} data-testid="upload-attachment-btn">
            {uploading ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <Upload className="w-4 h-4 mr-2" />}
            {uploading ? 'Uploading...' : 'Upload File'}
          </Button>
        </div>
      </div>

      {attachments.length === 0 ? (
        <p className="text-sm text-slate-400 text-center py-4">No attachments yet</p>
      ) : (
        <div className="space-y-2">
          {attachments.map((att, i) => {
            const Icon = getFileIcon(att.original_name || att.filename);
            const fileUrl = `${BACKEND_URL}/api/files/${att.path?.replace('/uploads/', '')}`;
            return (
              <div key={i} className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg hover:bg-slate-100 transition-colors" data-testid={`attachment-${i}`}>
                <Icon className="w-5 h-5 text-sky-500 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <a href={fileUrl} target="_blank" rel="noopener noreferrer" className="text-sm font-medium text-sky-600 hover:underline truncate block">
                    {att.original_name || att.filename}
                  </a>
                  <p className="text-xs text-slate-400">{formatSize(att.size)}</p>
                </div>
                <Button variant="ghost" size="sm" onClick={() => handleRemove(att.filename)} className="text-red-400 hover:text-red-600" data-testid={`remove-attachment-${i}`}>
                  <X className="w-4 h-4" />
                </Button>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default AttachmentManager;
