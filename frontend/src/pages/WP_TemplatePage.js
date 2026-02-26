import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { ArrowLeft, Loader2, Copy, Plus, FileText } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';
const API = process.env.REACT_APP_BACKEND_URL;
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const WP_TemplatePage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showSave, setShowSave] = useState(false);
  const [showApply, setShowApply] = useState(null);
  const [saveSiteId, setSaveSiteId] = useState('');
  const [saveName, setSaveName] = useState('');
  const [applySiteId, setApplySiteId] = useState('');

  const load = async () => { setLoading(true); try { const r = await api.get('/api/work-programme/templates'); setTemplates(r.data.templates || []); } catch (Exception) {} finally { setLoading(false); } };
  useEffect(() => { load(); }, []);

  const saveTemplate = async () => {
    await api.post(`/api/work-programme/templates?site_id=${saveSiteId}`, { name: saveName });
    toast.success('Template saved'); setShowSave(false); load();
  };

  const applyTemplate = async () => {
    try { const r = await api.post(`/api/work-programme/sites/${applySiteId}/apply-template/${showApply}`); toast.success(r.data.message); setShowApply(null); }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
  };

  const nonOffice = (sites || []).filter(s => !s.is_office);

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f5f3ff 0%,#ede9fe 50%,#f8fafc 100%)' }}>
      <div className="max-w-5xl mx-auto px-4 py-6" data-testid="wp-templates">
      <div className="flex items-center gap-3 page-header">
        <Button variant="ghost" onClick={() => navigate('/work-programme')}><ArrowLeft className="w-5 h-5" /></Button>
        <div><h1 className="text-xl font-bold text-slate-900">Templates</h1><p className="text-sm text-slate-500">Save & reuse work programme plans</p></div>
        <Button className="ml-auto bg-violet-600 hover:bg-violet-700" onClick={() => setShowSave(true)}><Plus className="w-4 h-4 mr-1" />Save as Template</Button>
      </div>
      {loading ? <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div> : templates.length === 0 ? (
        <div className="glass-card p-12 text-center"><FileText className="w-12 h-12 mx-auto text-slate-300 mb-2" /><p className="text-slate-500">No templates yet. Create one from an existing site plan.</p></div>
      ) : templates.map(t => (
        <div key={t.id} className="glass-card p-4 flex items-center justify-between">
          <div><p className="font-bold text-slate-800">{t.name}</p><p className="text-xs text-slate-500">{t.stage_count} stages | {t.created_at?.slice(0, 10)}</p></div>
          <Button variant="outline" onClick={() => setShowApply(t.id)}><Copy className="w-4 h-4 mr-1" />Apply to Site</Button>
        </div>
      ))}
      <Dialog open={showSave} onOpenChange={setShowSave}>
        <DialogContent><DialogHeader><DialogTitle>Save Site Plan as Template</DialogTitle></DialogHeader>
          <div className="space-y-3">
            <div><label className="text-sm">Template Name</label><Input value={saveName} onChange={e => setSaveName(e.target.value)} placeholder="e.g. Standard 18-Month Plan" /></div>
            <div><label className="text-sm">Source Site</label><Select value={saveSiteId} onValueChange={setSaveSiteId}><SelectTrigger><SelectValue placeholder="Select" /></SelectTrigger><SelectContent>{nonOffice.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent></Select></div>
          </div>
          <DialogFooter><Button variant="outline" onClick={() => setShowSave(false)}>Cancel</Button><Button onClick={saveTemplate} disabled={!saveName || !saveSiteId}>Save</Button></DialogFooter>
        </DialogContent>
      </Dialog>
      <Dialog open={!!showApply} onOpenChange={() => setShowApply(null)}>
        <DialogContent><DialogHeader><DialogTitle>Apply Template to Site</DialogTitle></DialogHeader>
          <div><label className="text-sm">Target Site (must have no existing stages)</label><Select value={applySiteId} onValueChange={setApplySiteId}><SelectTrigger><SelectValue placeholder="Select" /></SelectTrigger><SelectContent>{nonOffice.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}</SelectContent></Select></div>
          <DialogFooter><Button variant="outline" onClick={() => setShowApply(null)}>Cancel</Button><Button onClick={applyTemplate} disabled={!applySiteId} className="bg-violet-600 hover:bg-violet-700">Apply</Button></DialogFooter>
        </DialogContent>
      </Dialog>
      </div>
    </div>
  );
};
export default WP_TemplatePage;
