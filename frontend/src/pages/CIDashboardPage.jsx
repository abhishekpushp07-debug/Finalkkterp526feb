import React, { useState, useEffect, useCallback } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { RefreshCw, Play, CheckCircle, XCircle, Clock, AlertTriangle, Activity, Timer, TrendingUp, Shield } from 'lucide-react';

const API = process.env.REACT_APP_BACKEND_URL;

function StatusBadge({ status }) {
  const map = {
    pass: { label: 'PASSING', cls: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30' },
    fail: { label: 'FAILING', cls: 'bg-red-500/15 text-red-400 border-red-500/30' },
    timeout: { label: 'TIMEOUT', cls: 'bg-amber-500/15 text-amber-400 border-amber-500/30' },
    error: { label: 'ERROR', cls: 'bg-red-500/15 text-red-400 border-red-500/30' },
    no_runs: { label: 'NO RUNS', cls: 'bg-zinc-500/15 text-zinc-400 border-zinc-500/30' },
  };
  const cfg = map[status] || map.no_runs;
  return <span data-testid="ci-status-badge" className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-mono font-bold border ${cfg.cls}`}>{cfg.label}</span>;
}

function formatDuration(seconds) {
  if (!seconds) return '—';
  const m = Math.floor(seconds / 60);
  const s = Math.round(seconds % 60);
  return m > 0 ? `${m}m ${s}s` : `${s}s`;
}

function formatTime(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  return d.toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit', hour12: true });
}

export default function CIDashboardPage() {
  const [latest, setLatest] = useState(null);
  const [history, setHistory] = useState([]);
  const [isRunning, setIsRunning] = useState(false);
  const [triggering, setTriggering] = useState(false);
  const [loading, setLoading] = useState(true);

  const token = localStorage.getItem('token');
  const headers = { Authorization: `Bearer ${token}` };

  const fetchAll = useCallback(async () => {
    try {
      const [statusRes, historyRes, runningRes] = await Promise.all([
        fetch(`${API}/api/ci/status`, { headers }),
        fetch(`${API}/api/ci/history?limit=20`, { headers }),
        fetch(`${API}/api/ci/running`, { headers }),
      ]);
      const statusData = await statusRes.json();
      const historyData = await historyRes.json();
      const runningData = await runningRes.json();
      setLatest(statusData);
      setHistory(historyData.runs || []);
      setIsRunning(runningData.running || false);
    } catch (e) {
      console.error('CI fetch error', e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchAll(); }, [fetchAll]);

  // Auto-refresh every 15s when running
  useEffect(() => {
    if (!isRunning) return;
    const iv = setInterval(fetchAll, 15000);
    return () => clearInterval(iv);
  }, [isRunning, fetchAll]);

  const triggerRun = async () => {
    setTriggering(true);
    try {
      await fetch(`${API}/api/ci/trigger`, { method: 'POST', headers });
      setIsRunning(true);
      setTimeout(fetchAll, 2000);
    } catch (e) {
      console.error('Trigger error', e);
    } finally {
      setTriggering(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64" data-testid="ci-loading">
        <RefreshCw className="w-6 h-6 animate-spin text-zinc-400" />
      </div>
    );
  }

  const status = latest?.status || 'no_runs';
  const hasRun = status !== 'no_runs';

  return (
    <div className="space-y-6 p-1" data-testid="ci-dashboard">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Shield className="w-6 h-6 text-blue-400" />
          <h1 className="text-xl font-bold text-slate-900 tracking-tight">CI Pipeline</h1>
          <StatusBadge status={status} />
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={fetchAll} data-testid="ci-refresh-btn">
            <RefreshCw className="w-3.5 h-3.5 mr-1.5" /> Refresh
          </Button>
          <Button size="sm" onClick={triggerRun} disabled={isRunning || triggering}
                  className="bg-blue-600 hover:bg-blue-700" data-testid="ci-trigger-btn">
            {isRunning ? <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" /> : <Play className="w-3.5 h-3.5 mr-1.5" />}
            {isRunning ? 'Running...' : 'Trigger Run'}
          </Button>
        </div>
      </div>

      {/* Running Banner */}
      {isRunning && (
        <div data-testid="ci-running-banner" className="flex items-center gap-3 p-3 rounded-lg bg-blue-500/10 border border-blue-500/30 text-blue-300 text-sm font-mono">
          <RefreshCw className="w-4 h-4 animate-spin" />
          Regression suite running... 799 tests across 3 suites. Auto-refreshing every 15s.
        </div>
      )}

      {/* Stats Cards */}
      {hasRun && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <Card className="bg-zinc-900 border-zinc-800">
            <CardContent className="p-4">
              <div className="flex items-center gap-2 text-zinc-400 text-xs mb-1"><Activity className="w-3.5 h-3.5" /> Total Tests</div>
              <div className="text-2xl font-bold font-mono text-zinc-100" data-testid="ci-total-tests">{latest?.total_tests || 0}</div>
            </CardContent>
          </Card>
          <Card className="bg-zinc-900 border-zinc-800">
            <CardContent className="p-4">
              <div className="flex items-center gap-2 text-emerald-400 text-xs mb-1"><CheckCircle className="w-3.5 h-3.5" /> Passed</div>
              <div className="text-2xl font-bold font-mono text-emerald-400" data-testid="ci-passed">{latest?.total_passed || 0}</div>
            </CardContent>
          </Card>
          <Card className="bg-zinc-900 border-zinc-800">
            <CardContent className="p-4">
              <div className="flex items-center gap-2 text-red-400 text-xs mb-1"><XCircle className="w-3.5 h-3.5" /> Failed</div>
              <div className="text-2xl font-bold font-mono text-red-400" data-testid="ci-failed">{latest?.total_failed || 0}</div>
            </CardContent>
          </Card>
          <Card className="bg-zinc-900 border-zinc-800">
            <CardContent className="p-4">
              <div className="flex items-center gap-2 text-zinc-400 text-xs mb-1"><Timer className="w-3.5 h-3.5" /> Duration</div>
              <div className="text-2xl font-bold font-mono text-zinc-100" data-testid="ci-duration">{formatDuration(latest?.wall_time_s)}</div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Suite Breakdown */}
      {hasRun && latest?.suites && (
        <Card className="bg-zinc-900 border-zinc-800">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm text-zinc-300 font-mono">Suite Breakdown</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {latest.suites.map((s, i) => (
              <div key={i} data-testid={`ci-suite-${i}`} className="flex items-center justify-between p-3 rounded-md bg-zinc-800/50 border border-zinc-700/50">
                <div className="flex items-center gap-3">
                  {s.status === 'pass' ? <CheckCircle className="w-4 h-4 text-emerald-400" /> : <XCircle className="w-4 h-4 text-red-400" />}
                  <span className="text-sm text-zinc-200 font-medium">{s.name}</span>
                  {s.status !== 'pass' && s.reason && <span className="text-xs text-red-300 font-mono" data-testid={`ci-suite-${i}-reason`}>{s.reason}</span>}
                </div>
                <div className="flex items-center gap-4 text-xs font-mono">
                  <span className="text-emerald-400">{s.passed} pass</span>
                  {s.failed > 0 && <span className="text-red-400">{s.failed} fail</span>}
                  {s.skipped > 0 && <span className="text-amber-400">{s.skipped} skip</span>}
                  <span className="text-zinc-500">{formatDuration(s.duration_s)}</span>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {/* Failures */}
      {hasRun && latest?.failures?.length > 0 && (
        <Card className="bg-zinc-900 border-red-500/30">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm text-red-400 font-mono flex items-center gap-2">
              <AlertTriangle className="w-4 h-4" /> Failures ({latest.failures.length})
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {latest.failures.map((f, i) => (
              <div key={i} data-testid={`ci-failure-${i}`} className="p-3 rounded-md bg-red-500/5 border border-red-500/20">
                <div className="text-xs font-mono text-red-300 break-all">{f.test}</div>
                {f.error && <div className="text-xs font-mono text-red-400/70 mt-1 break-all">{f.error}</div>}
                {f.suite && <div className="text-xs text-zinc-500 mt-1">Suite: {f.suite}</div>}
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {/* Pass Rate Trend */}
      {history.length > 1 && (
        <Card className="bg-zinc-900 border-zinc-800">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm text-zinc-300 font-mono flex items-center gap-2">
              <TrendingUp className="w-4 h-4" /> Pass Rate Trend (Last {history.length} runs)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-end gap-1 h-24">
              {[...history].reverse().map((run, i) => {
                const h = Math.max(4, (run.pass_rate / 100) * 96);
                const color = run.status === 'pass' ? 'bg-emerald-500' : 'bg-red-500';
                return (
                  <div key={i} className="flex-1 flex flex-col items-center gap-1" title={`${run.pass_rate}% — ${formatTime(run.finished_at)}`}>
                    <div className={`w-full rounded-t ${color}`} style={{ height: `${h}%` }} />
                  </div>
                );
              })}
            </div>
            <div className="flex justify-between mt-2 text-[10px] text-zinc-500 font-mono">
              <span>{formatTime(history[history.length - 1]?.finished_at)}</span>
              <span>{formatTime(history[0]?.finished_at)}</span>
            </div>
          </CardContent>
        </Card>
      )}

      {/* History Table */}
      <Card className="bg-zinc-900 border-zinc-800">
        <CardHeader className="pb-3">
          <CardTitle className="text-sm text-zinc-300 font-mono flex items-center gap-2">
            <Clock className="w-4 h-4" /> Run History
          </CardTitle>
        </CardHeader>
        <CardContent>
          {history.length === 0 ? (
            <div className="text-center py-8 text-zinc-500 text-sm" data-testid="ci-no-history">
              No CI runs yet. Click "Trigger Run" to start the first regression.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs font-mono">
                <thead>
                  <tr className="border-b border-zinc-800 text-zinc-500">
                    <th className="text-left py-2 px-2">Status</th>
                    <th className="text-left py-2 px-2">When</th>
                    <th className="text-left py-2 px-2">Triggered By</th>
                    <th className="text-right py-2 px-2">Pass</th>
                    <th className="text-right py-2 px-2">Fail</th>
                    <th className="text-right py-2 px-2">Rate</th>
                    <th className="text-right py-2 px-2">Time</th>
                  </tr>
                </thead>
                <tbody>
                  {history.map((run, i) => (
                    <tr key={run.id} data-testid={`ci-history-row-${i}`} className="border-b border-zinc-800/50 hover:bg-zinc-800/30">
                      <td className="py-2 px-2">
                        {run.status === 'pass' ? <CheckCircle className="w-3.5 h-3.5 text-emerald-400" /> : <XCircle className="w-3.5 h-3.5 text-red-400" />}
                      </td>
                      <td className="py-2 px-2 text-zinc-300">{formatTime(run.finished_at)}</td>
                      <td className="py-2 px-2 text-zinc-400">{run.triggered_by}</td>
                      <td className="py-2 px-2 text-right text-emerald-400">{run.total_passed}</td>
                      <td className="py-2 px-2 text-right text-red-400">{run.total_failed}</td>
                      <td className="py-2 px-2 text-right text-zinc-200">{run.pass_rate}%</td>
                      <td className="py-2 px-2 text-right text-zinc-400">{formatDuration(run.wall_time_s)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Schedule Info */}
      <div className="text-xs text-zinc-500 font-mono text-center py-2" data-testid="ci-schedule-info">
        Nightly regression scheduled at 02:00 AM IST (20:30 UTC) daily
      </div>
    </div>
  );
}
