import React, { useState, useEffect } from 'react';
import { projectAPI, siteAPI } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useSite } from '../context/SiteContext';
import { Plus, Building2, MapPin, Edit, FolderOpen, ShieldCheck, ShieldOff, Archive } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Switch } from '../components/ui/switch';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '../components/ui/dialog';
import { toast } from 'sonner';
import { GlobalHistoryButton } from '../components/access/GlobalHistory';
import { FloatCard, PALETTE, PAGE_BG, HEADER_CARD } from '../components/Theme.jsx';

const ProjectsSitesPage = () => {
  const { hasPermission, user } = useAuth();
  const { refreshSites } = useSite();
  const [projects, setProjects] = useState([]);
  const [sites, setSites] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showProjectDialog, setShowProjectDialog] = useState(false);
  const [showSiteDialog, setShowSiteDialog] = useState(false);
  const [editProject, setEditProject] = useState(null);
  const [editSite, setEditSite] = useState(null);
  const [projectForm, setProjectForm] = useState({
    name: '', code: '', description: '', client_name: '', 
    work_order_no: '', work_order_value: ''
  });
  const [siteForm, setSiteForm] = useState({
    project_id: '', name: '', code: '', address: '', is_office: false
  });
  const [lifecycleLoading, setLifecycleLoading] = useState(false);

  useEffect(() => {
    loadData();
  }, [user?.permission_keys?.join(',')]); // eslint-disable-line react-hooks/exhaustive-deps

  const loadData = async () => {
    setLoading(true);
    try {
      const [projectsRes, sitesRes] = await Promise.all([
        hasPermission('masters.project.view') ? projectAPI.getProjects() : Promise.resolve({ data: { projects: [] } }),
        hasPermission('masters.site.view') ? siteAPI.getSites({ include_inactive: true, include_archived: true }) : Promise.resolve({ data: { sites: [] } })
      ]);
      setProjects(projectsRes.data.projects || []);
      setSites(sitesRes.data.sites || []);
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleProjectSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editProject) {
        await projectAPI.updateProject(editProject.id, projectForm);
        toast.success('Project updated!');
      } else {
        await projectAPI.createProject(projectForm);
        toast.success('Project created!');
      }
      setShowProjectDialog(false);
      resetProjectForm();
      loadData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save project');
    }
  };

  const handleSiteSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editSite) {
        await siteAPI.updateSite(editSite.id, siteForm);
        toast.success('Site updated!');
      } else {
        await siteAPI.createSite(siteForm);
        toast.success('Site created!');
      }
      setShowSiteDialog(false);
      resetSiteForm();
      loadData();
      refreshSites();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save site');
    }
  };

  const openEditProject = (project) => {
    setEditProject(project);
    setProjectForm({
      name: project.name || '',
      code: project.code || '',
      description: project.description || '',
      client_name: project.client_name || '',
      work_order_no: project.work_order_no || '',
      work_order_value: project.work_order_value || ''
    });
    setShowProjectDialog(true);
  };

  const openEditSite = (site) => {
    setEditSite(site);
    setSiteForm({
      project_id: site.project_id || '',
      name: site.name || '',
      code: site.code || '',
      address: site.address || '',
      is_office: site.is_office || false
    });
    setShowSiteDialog(true);
  };

  const resetProjectForm = () => {
    setEditProject(null);
    setProjectForm({ name: '', code: '', description: '', client_name: '', work_order_no: '', work_order_value: '' });
  };

  const resetSiteForm = () => {
    setEditSite(null);
    setSiteForm({ project_id: '', name: '', code: '', address: '', is_office: false });
  };

  const handleLifecycleChange = async (newStatus) => {
    if (!editSite) return;
    setLifecycleLoading(true);
    try {
      const API = (await import('../services/api')).default;
      await API.put(`/api/sites/${editSite.id}/lifecycle`, {
        new_status: newStatus,
        reason: `Status changed to ${newStatus} via UI`,
      });
      toast.success(`Site status changed to ${newStatus}`);
      setShowSiteDialog(false);
      resetSiteForm();
      loadData();
      refreshSites();
    } catch (error) {
      const detail = error.response?.data?.detail;
      toast.error(typeof detail === 'string' ? detail : detail?.message || 'Failed to change status');
    } finally {
      setLifecycleLoading(false);
    }
  };

  const getSitesByProject = (projectId) => {
    return sites.filter(s => s.project_id === projectId);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin w-8 h-8 border-4 border-sky-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  return (
    <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: PAGE_BG }} data-testid="projects-sites-page">
      <div className="max-w-5xl mx-auto px-4 py-6 space-y-6">
      {/* Header */}
      <FloatCard bg={HEADER_CARD.bg} accent={HEADER_CARD.accent} shadow={HEADER_CARD.shadow} style={{ padding: '20px 24px' }}>
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-black text-slate-800 tracking-tight">Projects & Sites</h1>
            <p className="text-sm text-slate-500 mt-1">{projects.length} Projects, {sites.length} Sites</p>
          </div>
          <div className="flex gap-2">
            {hasPermission('masters.project.create') && (
              <Button data-access-resource="masters.project" data-access-action="create" onClick={() => { resetProjectForm(); setShowProjectDialog(true); }} className="bg-gradient-to-r from-sky-500 to-sky-600 hover:from-sky-600 hover:to-sky-700 text-white shadow-lg shadow-sky-200" data-testid="new-project-btn">
                <Plus className="w-4 h-4 mr-2" />
                New Project
              </Button>
            )}
            {hasPermission('masters.site.create') && (
              <Button data-access-resource="masters.site" data-access-action="create" onClick={() => { resetSiteForm(); setShowSiteDialog(true); }} className="bg-gradient-to-r from-teal-500 to-teal-600 hover:from-teal-600 hover:to-teal-700 text-white shadow-lg shadow-teal-200" data-testid="new-site-btn">
                <Plus className="w-4 h-4 mr-2" />
                New Site
              </Button>
            )}
          </div>
        </div>
      </FloatCard>

      {/* Projects List */}
      {projects.length === 0 ? (
        <FloatCard style={{ padding: '48px', textAlign: 'center' }}>
          <FolderOpen className="w-16 h-16 mx-auto text-slate-300 mb-4" />
          <h2 className="text-xl font-bold text-slate-800 mb-2">No Projects Yet</h2>
          <p className="text-slate-500">Create your first project to get started.</p>
        </FloatCard>
      ) : (
        <div className="space-y-5">
          {projects.map((project, idx) => (
            <FloatCard key={project.id} bg={PALETTE[idx % PALETTE.length].bg} accent={PALETTE[idx % PALETTE.length].accent} shadow={PALETTE[idx % PALETTE.length].shadow} style={{ padding: 0 }} data-testid={`project-${project.id}`}>
              <div className="p-5">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-4">
                <div className="flex items-center gap-4">
                  <div className="w-11 h-11 rounded-xl flex items-center justify-center" style={{ background: `linear-gradient(135deg, ${PALETTE[idx % PALETTE.length].accent}, rgba(${PALETTE[idx % PALETTE.length].shadow}, 0.7))` }}>
                    <Building2 className="w-5 h-5 text-white" />
                  </div>
                  <div>
                    <h2 className="text-lg font-black text-slate-800 tracking-tight">{project.name}</h2>
                    <p className="text-xs text-slate-500 font-medium">Code: {project.code}</p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  {project.work_order_value && (
                    <span className="px-3 py-1 rounded-full text-sm font-bold" style={{ background: `rgba(${PALETTE[idx % PALETTE.length].shadow}, 0.1)`, color: PALETTE[idx % PALETTE.length].accent }}>
                      ₹{parseFloat(project.work_order_value).toLocaleString('en-IN')}
                    </span>
                  )}
                  {hasPermission('masters.project.edit') && (
                    <Button data-access-resource="masters.project" data-access-action="edit" size="sm" variant="ghost" onClick={() => openEditProject(project)} data-testid={`edit-project-${project.id}`}>
                      <Edit className="w-4 h-4" />
                    </Button>
                  )}
                </div>
              </div>
              
              {project.client_name && (
                <p className="text-sm text-slate-600 mb-4">Client: {project.client_name}</p>
              )}

              {/* Sites under this project */}
              <div className="mt-4 pt-4 border-t border-slate-100">
                <h3 className="text-sm font-semibold text-slate-600 mb-3">Sites ({getSitesByProject(project.id).length})</h3>
                <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-3">
                  {getSitesByProject(project.id).map(site => {
                    const status = site.status || 'active';
                    const badgeStyles = {
                      active: 'bg-emerald-100 text-emerald-700',
                      inactive: 'bg-amber-100 text-amber-700',
                      archived: 'bg-slate-200 text-slate-500',
                    };
                    return (
                    <div 
                      key={site.id}
                      className={`p-3 rounded-xl flex items-center justify-between ${site.is_office ? 'bg-pink-50 border border-pink-200' : status === 'archived' ? 'bg-slate-50 opacity-60' : status === 'inactive' ? 'bg-amber-50/50 border border-amber-200' : 'bg-slate-50'}`}
                      data-testid={`site-${site.id}`}
                    >
                      <div className="flex items-center gap-2 min-w-0">
                        <MapPin className={`w-4 h-4 flex-shrink-0 ${site.is_office ? 'text-pink-500' : status === 'inactive' ? 'text-amber-500' : status === 'archived' ? 'text-slate-400' : 'text-sky-500'}`} />
                        <span className={`font-medium truncate ${status === 'archived' ? 'text-slate-400' : 'text-slate-800'}`}>{site.name}</span>
                        {site.is_office && (
                          <span className="text-xs bg-pink-200 text-pink-700 px-2 py-0.5 rounded flex-shrink-0">Office</span>
                        )}
                        {status !== 'active' && (
                          <span className={`text-xs px-2 py-0.5 rounded flex-shrink-0 ${badgeStyles[status]}`} data-testid={`site-status-${site.id}`}>
                            {status === 'inactive' ? 'Inactive' : 'Archived'}
                          </span>
                        )}
                      </div>
                      {hasPermission('masters.site.edit') && (
                        <Button data-access-resource="masters.site" data-access-action="edit" size="sm" variant="ghost" onClick={() => openEditSite(site)} data-testid={`edit-site-${site.id}`}>
                          <Edit className="w-3 h-3" />
                        </Button>
                      )}
                    </div>
                    );
                  })}
                </div>
              </div>
              </div>
            </FloatCard>
          ))}
        </div>
      )}

      {/* Project Dialog */}
      <Dialog open={showProjectDialog} onOpenChange={setShowProjectDialog}>
        <DialogContent className="sm:max-w-md" data-access-resource="masters.project">
          {editProject && <GlobalHistoryButton module="projects" recordId={editProject.id} testId="project-edit-history" />}
          <DialogHeader className="pb-4 border-b border-sky-100">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-sky-500 to-sky-600 flex items-center justify-center shadow-lg shadow-sky-200">
                <Building2 className="w-4 h-4 text-white" />
              </div>
              <DialogTitle className="text-lg font-black tracking-tight">{editProject ? 'Edit Project' : 'New Project'}</DialogTitle>
            </div>
          </DialogHeader>
          <form onSubmit={handleProjectSubmit} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="col-span-2 space-y-2">
                <Label>Project Name *</Label>
                <Input
                  value={projectForm.name}
                  onChange={(e) => setProjectForm({ ...projectForm, name: e.target.value })}
                  required
                  data-testid="project-name"
                />
              </div>
              <div className="space-y-2">
                <Label>Code *</Label>
                <Input
                  value={projectForm.code}
                  onChange={(e) => setProjectForm({ ...projectForm, code: e.target.value })}
                  required
                  data-testid="project-code"
                />
              </div>
              <div className="space-y-2">
                <Label>Client Name</Label>
                <Input
                  value={projectForm.client_name}
                  onChange={(e) => setProjectForm({ ...projectForm, client_name: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <Label>Work Order No</Label>
                <Input
                  value={projectForm.work_order_no}
                  onChange={(e) => setProjectForm({ ...projectForm, work_order_no: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <Label>Work Order Value</Label>
                <Input
                  type="number"
                  value={projectForm.work_order_value}
                  onChange={(e) => setProjectForm({ ...projectForm, work_order_value: e.target.value })}
                />
              </div>
              <div className="col-span-2 space-y-2">
                <Label>Description</Label>
                <Textarea
                  value={projectForm.description}
                  onChange={(e) => setProjectForm({ ...projectForm, description: e.target.value })}
                  rows={2}
                />
              </div>
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setShowProjectDialog(false)}>Cancel</Button>
              <Button type="submit" className="bg-gradient-to-r from-sky-500 to-sky-600 hover:from-sky-600 hover:to-sky-700 text-white shadow-lg shadow-sky-200" data-testid="save-project-btn">
                {editProject ? 'Update Project' : 'Create Project'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Site Dialog */}
      <Dialog open={showSiteDialog} onOpenChange={setShowSiteDialog}>
        <DialogContent className="sm:max-w-md" data-access-resource="masters.site">
          {editSite && <GlobalHistoryButton module="sites" recordId={editSite.id} testId="site-edit-history" />}
          <DialogHeader className="pb-4 border-b border-teal-100">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-teal-500 to-teal-600 flex items-center justify-center shadow-lg shadow-teal-200">
                <MapPin className="w-4 h-4 text-white" />
              </div>
              <DialogTitle className="text-lg font-black tracking-tight">{editSite ? 'Edit Site' : 'New Site'}</DialogTitle>
            </div>
          </DialogHeader>
          <form onSubmit={handleSiteSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label>Project *</Label>
              <Select 
                value={siteForm.project_id} 
                onValueChange={(v) => setSiteForm({ ...siteForm, project_id: v })}
              >
                <SelectTrigger data-testid="site-project">
                  <SelectValue placeholder="Select project" />
                </SelectTrigger>
                <SelectContent>
                  {projects.map(p => (
                    <SelectItem key={p.id} value={p.id}>{p.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Site Name *</Label>
                <Input
                  value={siteForm.name}
                  onChange={(e) => setSiteForm({ ...siteForm, name: e.target.value })}
                  required
                  data-testid="site-name"
                />
              </div>
              <div className="space-y-2">
                <Label>Code *</Label>
                <Input
                  value={siteForm.code}
                  onChange={(e) => setSiteForm({ ...siteForm, code: e.target.value })}
                  required
                  data-testid="site-code"
                />
              </div>
            </div>
            <div className="space-y-2">
              <Label>Address</Label>
              <Textarea
                value={siteForm.address}
                onChange={(e) => setSiteForm({ ...siteForm, address: e.target.value })}
                rows={2}
              />
            </div>
            <div className="flex items-center justify-between p-3 bg-slate-50 rounded-xl">
              <div>
                <p className="font-medium text-slate-800">Office Site</p>
                <p className="text-sm text-slate-500">Mark as central office location</p>
              </div>
              <Switch
                checked={siteForm.is_office}
                onCheckedChange={(v) => setSiteForm({ ...siteForm, is_office: v })}
              />
            </div>
            <DialogFooter className="flex-col gap-2 sm:flex-col">
              {editSite && !editSite.is_office && (
                <div className="w-full p-3 rounded-xl bg-slate-50 border border-slate-200" data-testid="site-lifecycle-controls">
                  <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">Site Lifecycle</p>
                  <div className="flex items-center gap-2">
                    {(editSite.status || 'active') === 'active' && (
                      <Button
                        type="button" size="sm" variant="outline"
                        className="border-amber-300 text-amber-700 hover:bg-amber-50"
                        onClick={() => handleLifecycleChange('inactive')}
                        disabled={lifecycleLoading}
                        data-testid="site-deactivate-btn"
                      >
                        <ShieldOff className="w-3.5 h-3.5 mr-1.5" />
                        Deactivate
                      </Button>
                    )}
                    {(editSite.status || 'active') === 'inactive' && (
                      <>
                        <Button
                          type="button" size="sm" variant="outline"
                          className="border-emerald-300 text-emerald-700 hover:bg-emerald-50"
                          onClick={() => handleLifecycleChange('active')}
                          disabled={lifecycleLoading}
                          data-testid="site-reactivate-btn"
                        >
                          <ShieldCheck className="w-3.5 h-3.5 mr-1.5" />
                          Reactivate
                        </Button>
                        <Button
                          type="button" size="sm" variant="outline"
                          className="border-slate-300 text-slate-500 hover:bg-slate-100"
                          onClick={() => handleLifecycleChange('archived')}
                          disabled={lifecycleLoading}
                          data-testid="site-archive-btn"
                        >
                          <Archive className="w-3.5 h-3.5 mr-1.5" />
                          Archive
                        </Button>
                      </>
                    )}
                    {editSite.status === 'archived' && (
                      <Button
                        type="button" size="sm" variant="outline"
                        className="border-amber-300 text-amber-700 hover:bg-amber-50"
                        onClick={() => handleLifecycleChange('inactive')}
                        disabled={lifecycleLoading}
                        data-testid="site-unarchive-btn"
                      >
                        <ShieldOff className="w-3.5 h-3.5 mr-1.5" />
                        Unarchive
                      </Button>
                    )}
                  </div>
                </div>
              )}
              <div className="flex w-full gap-2 justify-end">
                <Button type="button" variant="outline" onClick={() => setShowSiteDialog(false)}>Cancel</Button>
                <Button type="submit" className="bg-gradient-to-r from-teal-500 to-teal-600 hover:from-teal-600 hover:to-teal-700 text-white shadow-lg shadow-teal-200" data-testid="save-site-btn">
                  {editSite ? 'Update' : 'Create'}
                </Button>
              </div>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
      </div>
    </div>
  );
};

export default ProjectsSitesPage;
