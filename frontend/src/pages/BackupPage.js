import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { formatDate } from '../services/api';
import {
  HardDrive, Play, RotateCcw, Trash2, Loader2, Shield,
  CheckCircle, AlertTriangle, XCircle, Clock, Download
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';

const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const statusIcon = (s) => {
  if (s === 'SUCCESS') return <CheckCircle className="w-4 h-4 text-emerald-500" />;
  if (s === 'PARTIAL') return <AlertTriangle className="w-4 h-4 text-amber-500" />;
  if (s === 'FAILED') return <XCircle className="w-4 h-4 text-red-500" />;
  return <Clock className="w-4 h-4 text-slate-400" />;
};

const statusColor = (s) => ({
  SUCCESS: 'bg-emerald-100 text-emerald-700',
  PARTIAL: 'bg-amber-100 text-amber-700',
  FAILED: 'bg-red-100 text-red-700',
  RUNNING: 'bg-blue-100 text-blue-700',
}[s] || 'bg-slate-100 text-slate-600');

const BackupPage = () => {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [restoreDialog, setRestoreDialog] = useState(false);
  const [restoreTarget, setRestoreTarget] = useState('');
  const [confirmText, setConfirmText] = useState('');
  const [restoring, setRestoring] = useState(false);

  const load = async () => {
    try {
      const res = await api.get('/api/admin/backups');
      setData(res.data);
    } catch { toast.error('Failed to load backups'); }
    finally { setLoading(false); }
  };

  useEffect(() => { load(); }, []);

  const runBackup = async () => {
    setRunning(true);
    try {
      const res = await api.post('/api/admin/backups/run', { confirm: true });
      toast.success(res.data.message);
      load();
    } catch (e) { toast.error(e.response?.data?.detail || 'Backup failed'); }
    finally { setRunning(false); }
  };

  const handleRestore = async () => {
    if (!confirmText.startsWith('RESTORE ERP TO')) {
      toast.error('Type "RESTORE ERP TO <DATE>" to confirm');
      return;
    }
    setRestoring(true);
    try {
      const res = await api.post('/api/admin/backups/restore', {
        backup_name: restoreTarget,
        confirmation_text: confirmText,
      });
      toast.success(res.data.message);
      setRestoreDialog(false);
      setConfirmText('');
      load();
    } catch (e) { toast.error(e.response?.data?.detail || 'Restore failed'); }
    finally { setRestoring(false); }
  };

  const runCleanup = async () => {
    try {
      const res = await api.post('/api/admin/backups/cleanup');
      toast.success(res.data.message);
      load();
    } catch (e) { toast.error(e.response?.data?.detail || 'Cleanup failed'); }
  };

  if (!user?.is_admin && !user?.is_owner) {
    return (
      <div className="glass-card p-16 text-center">
        <Shield className="w-16 h-16 mx-auto text-slate-300 mb-4" />
        <h2 className="text-xl font-bold text-slate-800">Admin Access Required</h2>
        <p className="text-slate-500 mt-2">Only administrators can access backup management</p>
      </div>
    );
  }

  if (loading) return <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 animate-spin text-slate-400" /></div>;

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f8fafc 0%,#f1f5f9 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6" data-testid="backup-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-slate-700 to-slate-900">
            <HardDrive className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900" data-testid="backup-title">Backup & Restore</h1>
            <p className="text-sm text-slate-500">Automated daily backups with 90-day retention</p>
          </div>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={runCleanup} data-testid="cleanup-btn">
            <Trash2 className="w-4 h-4 mr-1" />Cleanup Old
          </Button>
          <Button onClick={runBackup} disabled={running} className="bg-emerald-600 hover:bg-emerald-700" data-testid="run-backup-btn">
            {running ? <Loader2 className="w-4 h-4 mr-1 animate-spin" /> : <Play className="w-4 h-4 mr-1" />}
            {running ? 'Running...' : 'Run Backup Now'}
          </Button>
        </div>
      </div>

      {/* Config Info */}
      {data?.config && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div className="bg-white border border-slate-200 rounded-lg p-3">
            <p className="text-xs text-slate-500 uppercase">Database</p>
            <p className="font-bold text-slate-800 mt-1">{data.config.db_name}</p>
          </div>
          <div className="bg-white border border-slate-200 rounded-lg p-3">
            <p className="text-xs text-slate-500 uppercase">Retention</p>
            <p className="font-bold text-slate-800 mt-1">{data.config.retention_days} days</p>
          </div>
          <div className="bg-white border border-slate-200 rounded-lg p-3">
            <p className="text-xs text-slate-500 uppercase">Local Path</p>
            <p className="font-bold text-slate-800 mt-1 text-xs truncate">{data.config.local_path}</p>
          </div>
          <div className="bg-white border border-slate-200 rounded-lg p-3">
            <p className="text-xs text-slate-500 uppercase">Server Path</p>
            <p className="font-bold text-slate-800 mt-1 text-xs truncate">{data.config.server_path}</p>
          </div>
        </div>
      )}

      {/* Backup History */}
      <div className="glass-card overflow-hidden">
        <div className="p-4 border-b border-slate-100">
          <h2 className="font-bold text-slate-800">Backup History</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50">
              <tr>
                <th className="p-3 text-left text-xs font-medium text-slate-500">Status</th>
                <th className="p-3 text-left text-xs font-medium text-slate-500">Backup Name</th>
                <th className="p-3 text-left text-xs font-medium text-slate-500">Date</th>
                <th className="p-3 text-right text-xs font-medium text-slate-500">Size</th>
                <th className="p-3 text-right text-xs font-medium text-slate-500">Duration</th>
                <th className="p-3 text-left text-xs font-medium text-slate-500">Checksum</th>
                <th className="p-3 text-center text-xs font-medium text-slate-500">Actions</th>
              </tr>
            </thead>
            <tbody>
              {data?.logs?.filter(l => !l.backup_name.startsWith('RESTORE_') && l.backup_name !== 'RETENTION_CLEANUP').map((log, idx) => (
                <tr key={idx} className="border-b border-slate-50 hover:bg-slate-50/50" data-testid={`backup-row-${idx}`}>
                  <td className="p-3">
                    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${statusColor(log.status)}`}>
                      {statusIcon(log.status)}
                      {log.status}
                    </span>
                  </td>
                  <td className="p-3 font-mono text-xs text-slate-700">{log.backup_name}</td>
                  <td className="p-3 text-slate-600">{log.started_at?.slice(0, 16).replace('T', ' ')}</td>
                  <td className="p-3 text-right font-medium">{log.size_mb || 0} MB</td>
                  <td className="p-3 text-right text-slate-600">{log.duration_seconds || 0}s</td>
                  <td className="p-3 font-mono text-xs text-slate-400">{(log.checksum || '').slice(0, 12)}...</td>
                  <td className="p-3 text-center">
                    {log.status === 'SUCCESS' && (
                      <Button
                        size="sm"
                        variant="outline"
                        className="text-amber-600 border-amber-200 hover:bg-amber-50"
                        onClick={() => { setRestoreTarget(log.backup_name); setRestoreDialog(true); }}
                        data-testid={`restore-btn-${idx}`}
                      >
                        <RotateCcw className="w-3 h-3 mr-1" />Restore
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
              {(!data?.logs || data.logs.length === 0) && (
                <tr>
                  <td colSpan="7" className="p-8 text-center text-slate-400">No backups yet. Click "Run Backup Now" to create one.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Physical Files */}
      {data?.files?.length > 0 && (
        <div className="glass-card p-4">
          <h3 className="font-bold text-slate-700 text-sm mb-3">Physical Backup Files</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {data.files.map((f, i) => (
              <div key={i} className="flex items-center justify-between bg-white border border-slate-200 rounded-lg p-2.5 text-xs">
                <div className="flex items-center gap-2 min-w-0">
                  <Download className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                  <span className="font-mono truncate">{f.filename}</span>
                </div>
                <div className="flex items-center gap-3 text-slate-500 shrink-0 ml-2">
                  <span className={`px-1.5 py-0.5 rounded text-xs ${f.location === 'local' ? 'bg-blue-100 text-blue-700' : 'bg-purple-100 text-purple-700'}`}>{f.location}</span>
                  <span>{f.size_mb}MB</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Restore Confirmation Dialog */}
      <Dialog open={restoreDialog} onOpenChange={setRestoreDialog}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle className="text-red-600">Restore Database</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div className="p-3 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-sm text-red-800 font-medium">This will REPLACE the current database with the backup.</p>
              <p className="text-xs text-red-600 mt-1">All data created after this backup will be LOST.</p>
            </div>
            <div>
              <p className="text-sm text-slate-600 mb-2">Restoring from: <span className="font-mono font-bold">{restoreTarget}</span></p>
              <p className="text-xs text-slate-500 mb-2">Type <span className="font-bold text-red-600">RESTORE ERP TO {restoreTarget.split('_')[3] || 'DATE'}</span> to confirm:</p>
              <Input
                value={confirmText}
                onChange={(e) => setConfirmText(e.target.value)}
                placeholder="RESTORE ERP TO YYYY-MM-DD"
                className="font-mono"
                data-testid="restore-confirm-input"
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => { setRestoreDialog(false); setConfirmText(''); }}>Cancel</Button>
            <Button
              onClick={handleRestore}
              disabled={restoring || !confirmText.startsWith('RESTORE ERP TO')}
              className="bg-red-600 hover:bg-red-700"
              data-testid="confirm-restore-btn"
            >
              {restoring ? <Loader2 className="w-4 h-4 animate-spin mr-1" /> : <RotateCcw className="w-4 h-4 mr-1" />}
              Restore Now
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      </div>
    </div>
  );
};

export default BackupPage;
