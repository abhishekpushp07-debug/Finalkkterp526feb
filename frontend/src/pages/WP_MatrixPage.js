import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { formatCurrency } from '../services/api';
import { ArrowLeft, Plus, Save, Loader2, Lock, Unlock, AlertTriangle, CheckCircle, Trash2 } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '../components/ui/dialog';
import { toast } from 'sonner';
import axios from '../services/managedAxios';
import { FloatCard, PALETTE } from '../components/Theme.jsx';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const WP_MatrixPage = () => {
  const { siteId } = useParams();
  const navigate = useNavigate();
  const [grid, setGrid] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [showAddStage, setShowAddStage] = useState(false);
  const [newStage, setNewStage] = useState({ name: '', planned_start_month: 1, planned_end_month: 12 });
  const [editCells, setEditCells] = useState({});
  const [achievedCells, setAchievedCells] = useState({});
  const [totalMonths, setTotalMonths] = useState(12);
  const [startMonth, setStartMonth] = useState('2026-03');

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [gridRes, configRes] = await Promise.all([
        api.get(`/api/work-programme/sites/${siteId}/timeline-grid`),
        api.get(`/api/work-programme/site-config?site_id=${siteId}`).catch(() => ({ data: { config: null } })),
      ]);
      setGrid(gridRes.data);
      // Use config months if set, otherwise from grid, minimum 6
      const cfgMonths = configRes.data?.config?.total_months || gridRes.data.total_months || 18;
      setTotalMonths(Math.max(cfgMonths, 6));
      const cells = {};
      const aCells = {};
      for (const row of gridRes.data.stages) {
        for (const [mi, cell] of Object.entries(row.cells)) {
          cells[`${row.stage_id}_${mi}`] = cell.planned_pct || 0;
          aCells[`${row.stage_id}_${mi}`] = cell.achieved_pct || 0;
        }
      }
      setEditCells(cells);
      setAchievedCells(aCells);
    } catch { toast.error('Failed to load grid'); }
    finally { setLoading(false); }
  }, [siteId]);

  useEffect(() => { load(); }, [load]);

  const handleCellChange = (stageId, monthIdx, value) => {
    const v = Math.max(0, Math.min(100, parseFloat(value) || 0));
    setEditCells(prev => ({ ...prev, [`${stageId}_${monthIdx}`]: v }));
  };

  const handleAchievedChange = (stageId, monthIdx, value) => {
    const v = Math.max(0, Math.min(100, parseFloat(value) || 0));
    setAchievedCells(prev => ({ ...prev, [`${stageId}_${monthIdx}`]: v }));
  };

  const getMonthLabel = (idx) => {
    if (!startMonth) return `M${idx}`;
    const [y, m] = startMonth.split('-').map(Number);
    const date = new Date(y, m - 1 + idx - 1);
    return date.toLocaleDateString('en-US', { month: 'short', year: '2-digit' });
  };

  const getMonthLabelFull = (idx) => {
    if (!startMonth) return `M${idx}`;
    const [y, m] = startMonth.split('-').map(Number);
    const date = new Date(y, m - 1 + idx - 1);
    return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`;
  };

  const getRowSum = (stageId) => {
    let sum = 0;
    for (let mi = 1; mi <= totalMonths; mi++) {
      sum += editCells[`${stageId}_${mi}`] || 0;
    }
    return Math.round(sum * 10) / 10;
  };

  const getCellColor = (planned, actual) => {
    if (!planned || planned === 0) return 'bg-slate-50 text-slate-300';
    if (actual >= planned) return 'bg-emerald-50 text-emerald-700';
    if (actual >= planned * 0.9) return 'bg-amber-50 text-amber-700';
    if (actual > 0) return 'bg-red-50 text-red-700';
    return 'bg-white text-slate-700';
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      // Save per stage planned + achieved
      let errors = [];
      for (const row of grid.stages) {
        // Save planned
        const cells = [];
        for (let mi = 1; mi <= totalMonths; mi++) {
          const val = editCells[`${row.stage_id}_${mi}`] || 0;
          if (val > 0) cells.push({ month_no: mi, planned_pct: val });
        }
        if (cells.length > 0) {
          try { await api.put(`/api/work-programme/stages/${row.stage_id}/plan-monthly`, { cells }); }
          catch (e) { errors.push(`${row.stage_name || row.name}: ${e.response?.data?.detail || 'Plan save failed'}`); }
        }
        // Save achieved
        const aCells = [];
        for (let mi = 1; mi <= totalMonths; mi++) {
          const val = achievedCells[`${row.stage_id}_${mi}`] || 0;
          if (val > 0) aCells.push({ month_no: mi, achieved_pct: val });
        }
        if (aCells.length > 0) {
          try { await api.put(`/api/work-programme/stages/${row.stage_id}/achieved-monthly`, { cells: aCells }); }
          catch (e) { errors.push(`${row.stage_name || row.name}: Achieved save failed`); }
        }
      }
      // Also save site config with total months
      await api.put('/api/work-programme/site-config', { site_id: siteId, total_months: totalMonths, start_date: startMonth + '-01' });
      if (errors.length > 0) {
        toast.error(errors.join('; '));
      } else {
        toast.success('Grid saved');
      }
      load();
    } catch (e) { toast.error(e.response?.data?.detail || 'Save failed'); }
    finally { setSaving(false); }
  };

  const handleAddStage = async () => {
    try {
      await api.post(`/api/work-programme/stages?site_id=${siteId}`, { stage_name: newStage.name, color: '#3b82f6' });
      toast.success('Stage created');
      setShowAddStage(false);
      setNewStage({ name: '', planned_start_month: 1, planned_end_month: totalMonths });
      load();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
  };

  const handleDeleteStage = async (stageId, name) => {
    if (!window.confirm(`Delete stage "${name}"? This will remove all related data.`)) return;
    try {
      await api.delete(`/api/work-programme/stages/${stageId}`);
      toast.success('Stage deleted');
      load();
    } catch (e) { toast.error(e.response?.data?.detail || 'Cannot delete'); }
  };

  if (loading) return <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 animate-spin text-slate-400" /></div>;

  return (
    <div className="space-y-4 animate-slide-in" data-testid="wp-matrix">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex items-center gap-3">
          <Button variant="ghost" onClick={() => navigate('/work-programme')}><ArrowLeft className="w-5 h-5" /></Button>
          <div>
            <h1 className="text-xl font-bold text-slate-900">Stage Matrix</h1>
            <p className="text-sm text-slate-500">{grid?.site?.name || (grid?.stages?.length ? `${grid.stages.length} stages` : 'Select a site')}</p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Input type="month" value={startMonth} onChange={e => setStartMonth(e.target.value)} className="w-36 h-10 text-sm" data-testid="wp-start-month" />
          <div className="flex items-center gap-0 border rounded-lg overflow-hidden">
            <button onClick={() => setTotalMonths(Math.max(1, totalMonths - 1))} className="px-3 h-10 bg-slate-100 hover:bg-slate-200 font-bold text-lg">−</button>
            <Input type="number" value={totalMonths} onChange={e => { const v = e.target.value; setTotalMonths(v === '' ? '' : Math.max(1, Math.min(60, parseInt(v) || 0))); }} onBlur={() => { if (!totalMonths || totalMonths < 1) setTotalMonths(12); }} className="w-14 h-10 text-sm text-center font-bold border-0 rounded-none" min={1} max={60} data-testid="wp-total-months" />
            <button onClick={() => setTotalMonths(Math.min(60, totalMonths + 1))} className="px-3 h-10 bg-slate-100 hover:bg-slate-200 font-bold text-lg">+</button>
          </div>
          <span className="text-xs text-slate-500">months</span>
          <Button variant="outline" size="sm" onClick={() => setShowAddStage(true)} data-testid="wp-add-stage"><Plus className="w-4 h-4 mr-1" />Add Stage</Button>
          <Button onClick={handleSave} disabled={saving} className="bg-violet-600 hover:bg-violet-700" data-testid="wp-save-grid">
            {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4 mr-1" />}Save
          </Button>
        </div>
      </div>

      {/* Grid */}
      <div className="glass-card overflow-hidden">
        <p className="text-xs text-slate-400 px-3 py-1 bg-slate-50 border-b">Scroll right to see all months →</p>
        <div className="overflow-x-auto -webkit-overflow-scrolling-touch">
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr className="bg-slate-800 text-white">
                <th className="p-2 text-left sticky left-0 bg-slate-800 z-10 min-w-40">#</th>
                <th className="p-2 text-left sticky left-0 bg-slate-800 z-10 min-w-48">Stage</th>
                {Array.from({ length: totalMonths }, (_, i) => (
                  <th key={i + 1} className="p-2 text-center min-w-20 text-[11px] whitespace-nowrap">{getMonthLabel(i + 1)}</th>
                ))}
                <th className="p-2 text-center min-w-16 bg-slate-900">Sum</th>
                <th className="p-2 text-center min-w-10"></th>
              </tr>
            </thead>
            <tbody>
              {grid?.stages?.map(row => {
                const rowSum = getRowSum(row.stage_id);
                const sumOk = Math.abs(rowSum - 100) < 0.5;
                return (
                  <React.Fragment key={row.stage_id}>
                    {/* PLANNED ROW */}
                    <tr className="border-b border-slate-100">
                      <td className="p-1 sticky left-0 bg-white z-10" rowSpan={2}>
                        <span className="w-7 h-7 rounded-lg flex items-center justify-center text-xs font-bold bg-violet-600 text-white">{row.seq_no || row.sequence || '?'}</span>
                      </td>
                      <td className="p-1 sticky left-10 bg-white z-10 cursor-pointer" onClick={() => navigate(`/work-programme/stage/${row.stage_id}`)}>
                        <span className="font-medium text-slate-800 truncate block max-w-36 text-sm">{row.stage_name || row.name}</span>
                        <span className="text-[10px] text-blue-600 font-medium">Plan %</span>
                      </td>
                      {Array.from({ length: totalMonths }, (_, i) => {
                        const mi = i + 1;
                        const key = `${row.stage_id}_${mi}`;
                        const planned = editCells[key] || 0;
                        const achieved = achievedCells[key] || 0;
                        const cellColor = getCellColor(planned, achieved);
                        return (
                          <td key={mi} className={`p-0.5 text-center ${cellColor}`}>
                            <input type="number" value={planned || ''} onChange={e => handleCellChange(row.stage_id, mi, e.target.value)}
                              className="w-full h-9 text-center text-sm bg-transparent border border-blue-200 focus:ring-2 focus:ring-blue-400 rounded"
                              min={0} max={100} step={5} placeholder="0" data-testid={`wp-cell-${row.stage_id}-${mi}`} />
                          </td>
                        );
                      })}
                      <td className={`p-2 text-center font-bold text-xs ${sumOk ? 'text-emerald-600 bg-emerald-50' : 'text-red-600 bg-red-50'}`} rowSpan={2}>
                        {rowSum}%
                      </td>
                      <td className="p-1" rowSpan={2}>
                        {row.is_system ? (
                          <span className="p-1 text-slate-300" title="System stage — cannot delete"><Lock className="w-3.5 h-3.5" /></span>
                        ) : (
                          <button onClick={() => handleDeleteStage(row.stage_id, row.stage_name || row.name)} className="tap-32 p-1 text-slate-400 hover:text-red-500"><Trash2 className="w-3.5 h-3.5" /></button>
                        )}
                      </td>
                    </tr>
                    {/* ACHIEVED ROW (how much was actually done) */}
                    <tr className="border-b-2 border-slate-200 bg-green-50/40">
                      <td className="p-1 sticky left-10 bg-green-50/40 z-10">
                        <span className="text-[10px] text-emerald-700 font-bold">Done %</span>
                      </td>
                      {Array.from({ length: totalMonths }, (_, i) => {
                        const mi = i + 1;
                        const key = `${row.stage_id}_${mi}`;
                        const planned = editCells[key] || 0;
                        const achieved = achievedCells[key] || 0;
                        return (
                          <td key={mi} className="p-0.5 text-center bg-green-50/40">
                            {planned > 0 ? (
                              <input type="number" value={achieved || ''} onChange={e => handleAchievedChange(row.stage_id, mi, e.target.value)}
                                className="w-full h-8 text-center text-xs bg-white border border-emerald-300 focus:ring-2 focus:ring-emerald-400 rounded text-emerald-700 font-bold"
                                min={0} max={100} placeholder="-" />
                            ) : <span className="text-slate-300">-</span>}
                          </td>
                        );
                      })}
                    </tr>
                  </React.Fragment>
                );
              })}
              {(!grid?.stages || grid.stages.length === 0) && (
                <tr><td colSpan={totalMonths + 4} className="p-8 text-center text-slate-400">No stages. Click "Add Stage" to start.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500">
        <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-emerald-100" /> On track</span>
        <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-amber-100" /> Slight delay</span>
        <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-red-100" /> Behind</span>
        <span className="flex items-center gap-1"><CheckCircle className="w-3 h-3 text-emerald-500" /> Prerequisites done</span>
        <span className="flex items-center gap-1"><Lock className="w-3 h-3 text-amber-500" /> Prerequisites pending</span>
      </div>

      {/* Add Stage Dialog */}
      <Dialog open={showAddStage} onOpenChange={setShowAddStage}>
        <DialogContent>
          <DialogHeader><DialogTitle>Add New Stage</DialogTitle></DialogHeader>
          <div className="-m-4 sm:-m-6 min-h-screen" style={{ background: 'linear-gradient(160deg,#f5f3ff 0%,#ede9fe 50%,#f8fafc 100%)' }}>
            <div><label className="text-sm font-medium">Stage Name</label><Input value={newStage.name} onChange={e => setNewStage({ ...newStage, name: e.target.value })} placeholder="e.g. Foundation" data-testid="wp-new-stage-name" /></div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-sm font-medium">Start Month</label>
                <div className="flex items-center gap-0 border rounded-lg overflow-hidden mt-1">
                  <button type="button" onClick={() => setNewStage(s => ({ ...s, planned_start_month: Math.max(1, (s.planned_start_month || 1) - 1) }))} className="px-3 h-10 bg-slate-100 hover:bg-slate-200 font-bold text-lg">−</button>
                  <Input type="number" value={newStage.planned_start_month} onChange={e => { const v = e.target.value; setNewStage(s => ({ ...s, planned_start_month: v === '' ? '' : Math.max(1, Math.min(totalMonths || 60, parseInt(v) || 0)) })); }} onBlur={() => { if (!newStage.planned_start_month) setNewStage(s => ({ ...s, planned_start_month: 1 })); }} className="w-14 h-10 text-sm text-center font-bold border-0 rounded-none" min={1} max={totalMonths} data-testid="wp-new-start-month" />
                  <button type="button" onClick={() => setNewStage(s => ({ ...s, planned_start_month: Math.min(totalMonths || 60, (s.planned_start_month || 1) + 1) }))} className="px-3 h-10 bg-slate-100 hover:bg-slate-200 font-bold text-lg">+</button>
                </div>
              </div>
              <div>
                <label className="text-sm font-medium">End Month</label>
                <div className="flex items-center gap-0 border rounded-lg overflow-hidden mt-1">
                  <button type="button" onClick={() => setNewStage(s => ({ ...s, planned_end_month: Math.max(1, (s.planned_end_month || 1) - 1) }))} className="px-3 h-10 bg-slate-100 hover:bg-slate-200 font-bold text-lg">−</button>
                  <Input type="number" value={newStage.planned_end_month} onChange={e => { const v = e.target.value; setNewStage(s => ({ ...s, planned_end_month: v === '' ? '' : Math.max(1, Math.min(totalMonths || 60, parseInt(v) || 0)) })); }} onBlur={() => { if (!newStage.planned_end_month) setNewStage(s => ({ ...s, planned_end_month: totalMonths || 12 })); }} className="w-14 h-10 text-sm text-center font-bold border-0 rounded-none" min={1} max={totalMonths} data-testid="wp-new-end-month" />
                  <button type="button" onClick={() => setNewStage(s => ({ ...s, planned_end_month: Math.min(totalMonths || 60, (s.planned_end_month || 1) + 1) }))} className="px-3 h-10 bg-slate-100 hover:bg-slate-200 font-bold text-lg">+</button>
                </div>
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowAddStage(false)}>Cancel</Button>
            <Button onClick={handleAddStage} disabled={!newStage.name} className="bg-violet-600 hover:bg-violet-700">Create Stage</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default WP_MatrixPage;
