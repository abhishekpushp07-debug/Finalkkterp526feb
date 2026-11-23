import { BACKEND_URL } from './backendUrl';
import axios from './managedAxios';
import { toast } from 'sonner';

export const getPrivateBlob = async (attachment) => {
  const match = /^\/uploads\/([^/]+)\/([^/]+)$/.exec(attachment.path || '');
  if (!match) throw new Error('Document reference is unavailable');
  const response = await axios.get(
    `${BACKEND_URL}/api/files/${encodeURIComponent(match[1])}/${encodeURIComponent(match[2])}`,
    { headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }, responseType: 'blob' }
  );
  return response.data;
};

export const downloadPrivateFile = async (attachment) => {
  try {
    const blob = await getPrivateBlob(attachment);
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = attachment.original_name || attachment.filename || 'document';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  } catch {
    toast.error('Document could not be downloaded. Check your access or try again.');
  }
};